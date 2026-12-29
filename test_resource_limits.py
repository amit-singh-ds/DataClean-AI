# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Resource limits reject oversized data instead of silently truncating it."""
import io
import unittest
from unittest.mock import patch

from app import app, export
from engine import read_table
from analysis_rules import analyze
from openpyxl import Workbook


class ResourceLimits(unittest.TestCase):
    def test_logical_text_budget_exact_boundary(self):
        with patch('engine.MAX_TABLE_CHARS', 5):
            self.assertEqual(read_table(b'a\n1234\n', 'a.csv'), (['a'], [['1234']]))
            with self.assertRaisesRegex(ValueError, 'Table text'):
                read_table(b'a\n12345\n', 'a.csv')

    def test_xlsx_repeated_text_counts_every_occurrence(self):
        book = Workbook()
        sheet = book.active
        sheet.append(['a'])
        for _ in range(3):
            sheet.append(['x' * 10])
        out = io.BytesIO()
        book.save(out)
        with patch('engine.MAX_TABLE_CHARS', 30):
            with self.assertRaisesRegex(ValueError, 'Table text'):
                read_table(out.getvalue(), 'a.xlsx')

    def test_header_limit(self):
        with self.assertRaisesRegex(ValueError, '256 characters'):
            read_table(b'a' * 257 + b'\nx\n', 'a.csv')

    def test_mode_fill_resource_amplification(self):
        header = ['id', 'notes']
        rows = [['1', 'long text'], ['2', ''], ['3', '']]
        with patch('engine.MAX_TABLE_CHARS', 25):
            with self.assertRaisesRegex(ValueError, 'Table text'):
                analyze(header, rows, [], False, False, 'keep', 'Unknown', None,
                        '{"1":{"method":"mode"}}', include_insights=False)
        self.assertEqual(rows[1][1], '')

    def test_api_reports_budget_error(self):
        with patch('engine.MAX_TABLE_CHARS', 12):
            response = app.test_client().post('/process', headers={'X-Local':'1'},
                data={'file': (io.BytesIO(b'a\n123456789012\n'), 'a.csv')})
        self.assertEqual(response.status_code, 400)
        self.assertIn('Table text', response.json['error'])

    def test_csv_buffer_limit_includes_bom_and_flush(self):
        with patch('app.MAX_CSV_EXPORT_BYTES', 9):
            self.assertEqual(export(['a'], [['b']], 'csv').getvalue(), b'\xef\xbb\xbfa\r\nb\r\n')
            with self.assertRaisesRegex(ValueError, 'CSV export'):
                export(['a'], [['bc']], 'csv')

    def test_api_export_limit_returns_json_not_partial_download(self):
        with patch('app.MAX_CSV_EXPORT_BYTES', 10):
            response = app.test_client().post('/process', headers={'X-Local':'1'},
                data={'kind': 'csv'})
        self.assertEqual(response.status_code, 400)
        self.assertIn('CSV export', response.json['error'])
        self.assertNotIn('Content-Disposition', response.headers)

    def test_multipart_part_limit(self):
        response = app.test_client().post('/process', headers={'X-Local':'1'},
            data={**{str(i): 'x' for i in range(33)},
                  'file': (io.BytesIO(b'a\nx\n'), 'a.csv')})
        self.assertEqual(response.status_code, 413)
        self.assertIn('limits', response.json['error'])

    def test_protective_headers(self):
        response = app.test_client().get('/')
        self.assertEqual(response.headers['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(response.headers['Referrer-Policy'], 'no-referrer')
        response.close()
