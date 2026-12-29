# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Consolidation, provenance, whole-batch limits and attestation isolation."""
import csv
import io
import json
import unittest
from unittest.mock import patch
from openpyxl import Workbook, load_workbook
from app import app
from engine import combine_tables

JAN = b'ID,City\n001,Pune\n002,\n'
FEB = b'City,ID\nPune,001\nDelhi,003\n'


def xlsx():
    book = Workbook()
    book.active.append(['City', 'ID'])
    book.active.append(['Pune', '001'])
    book.active.append(['Delhi', '003'])
    extra = book.create_sheet('Ignored')
    extra.append(['City', 'ID'])
    extra.append(['Mumbai', '999'])
    out = io.BytesIO()
    book.save(out)
    book.close()
    return out.getvalue()


class ConsolidationTests(unittest.TestCase):
    def request(self, sources=None, **params):
        sources = sources if sources is not None else [(JAN, 'jan.csv'), (FEB, 'feb.csv')]
        return app.test_client().post('/process', headers={'X-Local': '1'}, data={
            'file': [(io.BytesIO(raw), name) for raw, name in sources],
            'trim': '1', 'dedup': '1', 'mode': 'fill', **params})

    def test_align_columns_and_cross_file_duplicate(self):
        result = self.request()
        self.assertEqual(result.status_code, 200, result.json)
        stats = result.json
        self.assertEqual(stats['header'], ['ID', 'City'])
        self.assertEqual(stats['before']['rows'], 4)
        self.assertEqual(stats['after']['rows'], 3)
        self.assertEqual(stats['changes']['repeated'], 1)
        self.assertEqual(stats['cleaned'], [['001', 'Pune'], ['002', 'Unknown'], ['003', 'Delhi']])
        self.assertEqual(stats['sources'][1], dict(file=2, name='feb.csv', worksheet='', rows=2, first=3, last=4))
        self.assertEqual([x['source_record'] for x in stats['review']['cleaned']], [1, 2, 4])

    def test_mixed_xlsx_and_csv(self):
        sources = [(JAN, 'jan.csv'), (xlsx(), 'feb.xlsx')]
        result = self.request(sources)
        self.assertEqual(result.json['after']['rows'], 3)
        self.assertEqual(result.json['sources'][1]['worksheet'], 'First worksheet')
        self.assertNotIn(['999', 'Mumbai'], result.json['raw'])

    def test_manifest_and_audit(self):
        def rows(kind):
            response = self.request(kind=kind)
            self.assertEqual(response.status_code, 200)
            return list(csv.reader(io.StringIO(response.data.decode('utf-8-sig'))))
        self.assertEqual(rows('sources')[1:], [
            ['1', 'jan.csv', '', '2', '1', '2'], ['2', 'feb.csv', '', '2', '3', '4']])
        audit = rows('audit')
        self.assertTrue(any(row[0] == '3' and 'duplicate' in row[4] for row in audit[1:]), audit)
        self.assertEqual(rows('csv')[-1], ['003', 'Delhi'])

    def test_xlsx_pdf_and_preview(self):
        result = self.request(kind='xlsx')
        self.assertEqual(result.status_code, 200)
        book = load_workbook(io.BytesIO(result.data), read_only=True)
        try:
            self.assertEqual(list(book.active.values)[-1], ('003', 'Delhi'))
        finally:
            book.close()
        self.assertEqual(self.request(kind='pdf').status_code, 200)
        self.assertEqual(self.request(kind='preview', view='raw').json['rows'][2], ['001', 'Pune'])

    def test_mismatched_columns_fail_all_or_nothing(self):
        for raw in (b'ID,Town\n003,Delhi\n', b'ID,City,Extra\n003,Delhi,X\n',
                    b'id,City\n003,Delhi\n', b'ID,ID\n003,Delhi\n'):
            result = self.request([(JAN, 'jan.csv'), (raw, 'bad.csv')])
            self.assertEqual(result.status_code, 400)
            self.assertIn('File 2 (bad.csv)', result.json['error'])
            self.assertNotIn('Content-Disposition', result.headers)

    def test_attestation_bound_to_ordered_batch(self):
        token = self.request().json['review']['attestations'][1]['1']['token']
        opts = dict(confirmations=json.dumps([token]))
        self.assertEqual(self.request(**opts).json['review']['verification']['confirmed'], 1)
        changed = [(JAN, 'jan.csv'), (FEB.replace(b'Delhi', b'Mumbai'), 'feb.csv')]
        self.assertEqual(self.request(changed, **opts).json['review']['verification']['confirmed'], 0)
        reversed_sources = [(FEB, 'feb.csv'), (JAN, 'jan.csv')]
        self.assertEqual(self.request(reversed_sources, **opts).json['review']['verification']['confirmed'], 0)
        self.assertEqual(self.request([(JAN, 'jan.csv')], **opts).json['review']['verification']['confirmed'], 0)

    def test_count_and_byte_limit(self):
        self.assertEqual(self.request([(JAN, str(i)+'.csv') for i in range(6)]).status_code, 400)
        with patch('engine.MAX_INPUT_BYTES', len(JAN)+len(FEB)-1):
            with self.assertRaisesRegex(ValueError, 'totaling'):
                combine_tables([(JAN, 'jan.csv'), (FEB, 'feb.csv')])

    def test_aggregate_rows_cells_and_text(self):
        raw = b'ID\n' + b'x\n'*10001
        with self.assertRaisesRegex(ValueError, 'Combined limit'):
            combine_tables([(raw, 'a.csv'), (raw, 'b.csv')])
        header = ','.join('C'+str(i) for i in range(100)).encode()
        wide = header+b'\n'+(b'x,'*99+b'x\n')*1001
        with self.assertRaisesRegex(ValueError, 'Combined limit'):
            combine_tables([(wide, 'a.csv'), (wide, 'b.csv')])
        with patch('engine.MAX_TABLE_CHARS', 6):
            with self.assertRaisesRegex(ValueError, 'Table text'):
                combine_tables([(b'a\n123\n', 'a.csv'), (b'a\n456\n', 'b.csv')])

    def test_single_file_compatibility_and_batch_selection_rejected(self):
        result = self.request([(JAN, 'jan.csv')])
        self.assertEqual(result.json['sources'], [])
        self.assertEqual(self.request([(JAN, 'jan.csv')], kind='sources').status_code, 400)
        self.assertEqual(self.request(sheet='0').status_code, 400)
        self.assertEqual(self.request(kind='sheets').status_code, 400)

    def test_filename_formula_guard(self):
        result = self.request([(JAN, '=formula.csv'), (FEB, 'feb.csv')], kind='sources')
        self.assertIn(b"'=formula.csv", result.data)


if __name__ == '__main__':
    unittest.main()
