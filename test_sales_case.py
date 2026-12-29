# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""End-to-end synthetic sales reconciliation case; no real customer data."""
import copy
import csv
import io
import json
import unittest
from pathlib import Path

from openpyxl import load_workbook
from app import app
from quality_pdf import REPORT_VERSION

SAMPLES = Path(__file__).resolve().parent / 'samples'
RAW = (SAMPLES / 'sales-review.csv').read_bytes()
RECIPE = json.loads((SAMPLES / 'sales-review-recipe.json').read_text(encoding='utf-8'))
with (SAMPLES / 'sales-source-reference.csv').open(encoding='utf-8', newline='') as reference:
    SOURCE = next(csv.DictReader(reference))


class SalesCase(unittest.TestCase):
    def request(self, kind='', recipe=None, confirmations=None):
        response = app.test_client().post('/process', headers={'X-Local': '1'}, data={
            'file': (io.BytesIO(RAW), 'sales-review.csv'),
            'recipe': json.dumps(RECIPE if recipe is None else recipe),
            'confirmations': json.dumps(confirmations or []),
            'kind': kind,
        })
        self.assertEqual(response.status_code, 200, response.data[:500])
        return response

    def csv(self, kind, **opts):
        response = self.request(kind, **opts)
        return list(csv.reader(io.StringIO(response.data.decode('utf-8-sig'))))

    def source_recipe(self):
        settings = copy.deepcopy(RECIPE)
        settings['settings']['fill'] = SOURCE['Verified Amount']
        settings['settings']['rules']['5']['method'] = 'fill'
        return settings

    def test_conservative_dashboard(self):
        data = self.request().json
        self.assertEqual((data['before']['rows'], data['before']['missing'], data['before']['duplicates']), (14, 3, 1))
        self.assertEqual((data['after']['rows'], data['after']['missing'], data['after']['duplicates']), (11, 3, 0))
        self.assertEqual((data['before']['score'], data['after']['score']), (89.5, 95.5))
        self.assertEqual(data['changes']['repeated'], 3)
        self.assertEqual(data['validation']['cleaned'][2]['invalid'], 1)
        self.assertEqual(data['validation']['cleaned'][4]['custom_invalid'], 1)
        self.assertEqual(data['validation']['cleaned'][5]['custom_invalid'], 1)
        key = data['validation']['composite']['cleaned']
        self.assertEqual((key['duplicate_members'], key['duplicate_groups'], key['incomplete']), (2, 1, 1))
        self.assertEqual(data['review']['verification']['measure']['total'], '15500')
        self.assertEqual(data['cleaned'][6][5], '12000')

    def test_audit_and_quality_issues_trace_source(self):
        audit = self.csv('audit')
        self.assertEqual(audit[1:], [
            ['2', '', '', '', 'initial_duplicate'],
            ['4', '3', '3', 'Order Date', 'normalized'],
            ['5', '', '', '', 'final_duplicate'],
            ['14', '', '', '', 'initial_duplicate'],
        ])
        issues = self.csv('issues')
        self.assertIn(['after', '9', '7', '6', 'Amount', 'custom_constraint'], issues)
        self.assertIn(['after', '10', '8', '', '', 'composite_key_repeated'], issues)
        self.assertIn(['after', '11', '9', '', '', 'composite_key_repeated'], issues)
        self.assertIn(['after', '12', '10', '3', 'Order Date', 'invalid_format'], issues)
        self.assertIn(['after', '13', '11', '', '', 'composite_key_incomplete'], issues)
        self.assertFalse(any('ORD-007' in cell or '12000' in cell for row in issues for cell in row))

    def test_estimate_not_counted_as_sales(self):
        recipe = copy.deepcopy(RECIPE)
        recipe['settings']['rules']['5']['method'] = 'median'
        data = self.request(recipe=recipe).json
        self.assertEqual(data['cleaned'][3][5], '400')
        self.assertEqual(data['review']['verification']['measure']['total'], '15500')
        self.assertEqual(data['review']['verification']['unconfirmed'], 1)

    def test_source_checked_replacement_and_exports(self):
        recipe = self.source_recipe()
        data = self.request(recipe=recipe).json
        self.assertEqual(data['cleaned'][3][:2], [SOURCE['Order ID'], SOURCE['Line']])
        self.assertEqual(data['cleaned'][3][5], SOURCE['Verified Amount'])
        self.assertEqual(data['review']['verification']['measure']['total'], '15500')
        token = data['review']['attestations'][3]['5']['token']
        checked = self.request(recipe=recipe, confirmations=[token]).json
        self.assertEqual(checked['review']['verification']['measure']['total'], '15875')
        self.assertEqual(checked['review']['verification']['confirmed'], 1)
        self.assertEqual(len(self.csv('cleared', recipe=recipe, confirmations=[token])), 10)
        audit = self.csv('review', recipe=recipe, confirmations=[token])
        self.assertIn(['4', '6', '6', 'Amount', 'filled_user_confirmed', 'fill', '375'], audit)
        xlsx = self.request('xlsx', recipe=recipe, confirmations=[token])
        book = load_workbook(io.BytesIO(xlsx.data), read_only=True)
        try:
            rows = list(book.active.values)
            self.assertEqual(len(rows), 12)
            self.assertEqual(rows[4][5], 375)
            self.assertEqual(rows[1][0], 'ORD-001')
        finally:
            book.close()
        pdf = self.request('pdf', recipe=recipe, confirmations=[token])
        self.assertTrue(pdf.data.startswith(b'%PDF'))
        self.assertIn(b'15875'.hex().encode(), pdf.data)
        self.assertIn(f'DATACLEAN AI    /    {REPORT_VERSION}'.encode().hex().encode(), pdf.data)
        self.assertIn(b'App does not independently verify sources.'.hex().encode(), pdf.data)

    def test_recipe_round_trip(self):
        exported = json.loads(self.request('recipe').data)
        self.assertEqual(exported, RECIPE)
        self.assertEqual(self.request(recipe=exported).json['after'], self.request().json['after'])
