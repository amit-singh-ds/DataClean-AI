# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Regression coverage for spreadsheet exports and bounded export work."""
import csv
import io
import json
import unittest
from unittest.mock import patch

from openpyxl import load_workbook

from app import app, export


class ExportIntegrity(unittest.TestCase):
    def test_csv_guard_and_roundtrip(self):
        guarded = ['=1+1', ' +SUM(1,2)', '-bad', '@some', '\t123',
                   '\rtext', '\ntext', '\ufeff =2', '＝1+1', ' -Infinity',
                   ' -1e309', '+1_2']
        unchanged = ['-12', '+2.50', '-.5', '  -12  ', '0007', 'NaN',
                     'पुणे', 'a,b', '"quoted"', 'line\nbreak', '']
        values = guarded + unchanged
        raw = export(['=header'], ([v] for v in values), 'csv').read()
        self.assertTrue(raw.startswith(b'\xef\xbb\xbf'))
        parsed = list(csv.reader(io.StringIO(raw.decode('utf-8-sig'), newline='')))
        self.assertEqual(parsed, [["'=header"]] + [["'" + v] for v in guarded]
                         + [[v] for v in unchanged])

    def test_selected_excel_measure_keeps_unsafe_values_as_text(self):
        literal = ['NaN', 'Infinity', '-Infinity', '1e309', '1e3', '1_000',
                   '1234567890123456', '0.0000000000000001', '00123', '=1+1']
        data = ['12.50', '-2.5', '+0', ' .5 ', '   '] + literal
        book = load_workbook(export(['Amount'], ([v] for v in data), 'xlsx', 0))
        try:
            cells = list(book.active['A'])[1:]
            self.assertEqual([c.value for c in cells[:5]], [12.5, -2.5, 0, .5, None])
            self.assertTrue(all(c.data_type == 'n' for c in cells[:4]))
            self.assertEqual([c.value for c in cells[5:]], literal)
            self.assertTrue(all(c.data_type == 's' for c in cells[5:]))
        finally:
            book.close()

    def test_unselected_columns_remain_literal(self):
        book = load_workbook(export(['ID', 'Amount'], [['0001', '=1+1']], 'xlsx'))
        try:
            self.assertEqual(book.active['A2'].value, '0001')
            self.assertEqual(book.active['B2'].value, '=1+1')
            self.assertEqual(book.active['B2'].data_type, 's')
        finally:
            book.close()

    def test_api_custom_numeric_replacement_is_not_lost(self):
        for replacement in ('NaN', '1e309', '1234567890123456', '00123', '=1+1'):
            with self.subTest(replacement=replacement):
                res = app.test_client().post('/process', headers={'X-Local': '1'}, data={
                    'file': (io.BytesIO(b'ID,Amount\n001,10\n002,\n'), 'orders.csv'),
                    'measure': '1', 'fill': replacement, 'kind': 'xlsx',
                    'rules': json.dumps({'1': {'method': 'fill'}})})
                self.assertEqual(res.status_code, 200, res.data)
                book = load_workbook(io.BytesIO(res.data))
                try:
                    self.assertEqual(book.active['B2'].value, 10)
                    self.assertEqual(book.active['B3'].value, replacement)
                    self.assertEqual(book.active['B3'].data_type, 's')
                finally:
                    book.close()

    def test_api_valid_numeric_replacement_stays_numeric(self):
        res = app.test_client().post('/process', headers={'X-Local': '1'}, data={
            'file': (io.BytesIO(b'ID,Amount\n001,10\n002,\n'), 'orders.csv'),
            'measure': '1', 'fill': '12.25', 'kind': 'xlsx',
            'rules': json.dumps({'1': {'method': 'fill'}})})
        self.assertEqual(res.status_code, 200)
        book = load_workbook(io.BytesIO(res.data))
        try:
            self.assertEqual(book.active['B3'].value, 12.25)
            self.assertEqual(book.active['B3'].data_type, 'n')
        finally:
            book.close()

    def test_data_and_recipe_exports_skip_unused_quality_profile(self):
        with patch('app.profile', side_effect=AssertionError('Unneeded quality profile')):
            for kind in ('csv', 'xlsx', 'recipe'):
                with self.subTest(kind=kind):
                    res = app.test_client().post('/process', headers={'X-Local': '1'},
                                                 data={'kind': kind})
                    self.assertEqual(res.status_code, 200, res.data)
