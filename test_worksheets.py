# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Worksheet selection, isolation and safe import regression tests."""
import io
import json
import unittest
from openpyxl import Workbook, load_workbook
from app import app
from engine import read_table


def workbook():
    book = Workbook()
    first = book.active
    first.title = 'January'
    for row in [('ID', 'City'), ('001', None), ('002', 'Pune')]:
        first.append(row)
    second = book.create_sheet('फ़रवरी')
    for row in [('ID', 'City'), ('001', None), ('003', 'Delhi'), ('003', 'Delhi')]:
        second.append(row)
    hidden = book.create_sheet('Hidden')
    hidden.sheet_state = 'hidden'
    hidden.append(['Formula'])
    hidden.append(['=1+1'])
    out = io.BytesIO()
    book.save(out)
    book.close()
    return out.getvalue()


class WorksheetTests(unittest.TestCase):
    def setUp(self):
        self.raw = workbook()

    def request(self, **params):
        return app.test_client().post('/process', headers={'X-Local': '1'}, data={
            'file': (io.BytesIO(self.raw), 'workbook.xlsx'),
            'trim': '1', 'dedup': '1', 'mode': 'fill', **params})

    def test_discovery(self):
        result = self.request(kind='sheets')
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json['sheets'], [
            {'name': 'January', 'state': 'visible'},
            {'name': 'फ़रवरी', 'state': 'visible'},
            {'name': 'Hidden', 'state': 'hidden'}])

    def test_default_and_selection(self):
        first = self.request().json
        self.assertEqual(first, self.request(sheet='0').json)
        second = self.request(sheet='1').json
        self.assertEqual(first['before']['rows'], 2)
        self.assertEqual(second['before']['rows'], 3)
        self.assertEqual(second['after']['rows'], 2)
        self.assertEqual(second['cleaned'], [['001', 'Unknown'], ['003', 'Delhi']])

    def test_preview_and_exports(self):
        result = self.request(sheet='1', kind='preview', view='raw')
        self.assertEqual(result.json['rows'][-1], ['003', 'Delhi'])
        result = self.request(sheet='1', kind='xlsx')
        self.assertEqual(result.status_code, 200)
        book = load_workbook(io.BytesIO(result.data), read_only=True)
        try:
            self.assertEqual(book.sheetnames, ['Cleaned'])
            self.assertEqual(list(book.active.values)[-1], ('003', 'Delhi'))
        finally:
            book.close()
        result = self.request(sheet='1', kind='csv')
        self.assertIn(b'003,Delhi', result.data)
        self.assertNotIn(b'002,Pune', result.data)
        self.assertEqual(self.request(sheet='1', kind='pdf').status_code, 200)

    def test_confirmation_isolation(self):
        token = self.request().json['review']['attestations'][0]['1']['token']
        checked = json.dumps([token])
        self.assertEqual(self.request(sheet='0', confirmations=checked).json['review']['verification']['confirmed'], 1)
        self.assertEqual(self.request(sheet='1', confirmations=checked).json['review']['verification']['confirmed'], 0)

    def test_bad_sheet_and_formula(self):
        for sheet in ('', '-1', '3', '1.0', 'a', '9999999'):
            self.assertEqual(self.request(sheet=sheet).status_code, 400, sheet)
        result = self.request(sheet='2')
        self.assertEqual(result.status_code, 400)
        self.assertIn('formulas', result.json['error'])

    def test_discovery_does_not_require_valid_first_sheet(self):
        book = Workbook()
        book.active.append(['=1+1'])
        valid = book.create_sheet('Valid')
        valid.append(['ID'])
        valid.append(['001'])
        out = io.BytesIO()
        book.save(out)
        self.raw = out.getvalue()
        self.assertEqual(self.request(kind='sheets').status_code, 200)
        self.assertEqual(self.request().status_code, 400)
        self.assertEqual(self.request(sheet='1').json['cleaned'], [['001']])

    def test_csv_rejects_sheet(self):
        with self.assertRaises(ValueError):
            read_table(b'ID\n001\n', 'x.csv', 0)
        for params in ({'sheet': '0'}, {'kind': 'sheets'}):
            result = app.test_client().post('/process', headers={'X-Local':'1'},
                data={'file':(io.BytesIO(b'ID\n001\n'), 'x.csv'), **params})
            self.assertEqual(result.status_code, 400)

    def test_numeric_export_roundtrip_with_trailing_blank(self):
        raw = b'ID,City,Amount\n001,Pune,1200\n002,,\n003,Delhi,800\n'
        client = app.test_client()
        headers = {'X-Local': '1'}
        exported = client.post('/process', headers=headers, data={
            'file': (io.BytesIO(raw), 'orders.csv'),
            'kind': 'xlsx', 'mode': 'keep', 'measure': '2'})
        self.assertEqual(exported.status_code, 200)
        imported = client.post('/process', headers=headers, data={
            'file': (io.BytesIO(exported.data), 'cleaned.xlsx'),
            'sheet': '0', 'mode': 'keep'})
        self.assertEqual(imported.status_code, 200, imported.get_json())
        self.assertEqual(imported.json['cleaned'], [
            ['001', 'Pune', '1200'], ['002', '', ''], ['003', 'Delhi', '800']])
        self.assertEqual(imported.json['after']['missing'], 2)
        self.assertEqual(imported.json['after']['duplicates'], 0)

    def test_dimensionless_xlsx_rejects_extra_fields(self):
        book = Workbook(write_only=True)
        sheet = book.create_sheet()
        sheet.append(['ID', 'Amount'])
        sheet.append(['001', 10, 'unexpected'])
        out = io.BytesIO()
        book.save(out)
        with self.assertRaisesRegex(ValueError, 'needs 2 fields'):
            read_table(out.getvalue(), 'extra.xlsx')

    def test_csv_short_rows_remain_invalid(self):
        with self.assertRaisesRegex(ValueError, 'needs 2 fields'):
            read_table(b'ID,Amount\n001\n', 'short.csv')

    def test_metadata_local_guard(self):
        result = app.test_client().post('/process', data={'kind': 'sheets'})
        self.assertEqual(result.status_code, 403)


if __name__ == '__main__':
    unittest.main()
