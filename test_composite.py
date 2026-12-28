# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Composite key API, tuple semantics, recipes, and PDF coverage."""
import io
import json
import unittest
from unittest.mock import patch

from app import app
from validation import composite_summary


class CompositeTests(unittest.TestCase):
    RAW = b'Order,Line,Amount\nA,1,12\nA,2,20\nA,1,15\n A ,1,5\nB,,10\nB,,9\nC,1,2\n'

    def request(self, **opts):
        raw = opts.pop('raw', self.RAW)
        return app.test_client().post('/process', headers={'X-Local':'1'}, data={
            'file':(io.BytesIO(raw),'orders.csv'), 'trim':'1','dedup':'1',
            'composite_key':'[0,1]', **opts})

    def result(self, **opts):
        response = self.request(**opts)
        self.assertEqual(response.status_code,200,response.data)
        return response.json

    def test_exact_tuple_before_after(self):
        data = self.result()
        key = data['validation']['composite']
        self.assertEqual(key['columns'],[0,1])
        self.assertEqual(key['raw'],dict(complete=5,incomplete=2,duplicate_members=2,duplicate_groups=1,passing=3,score=42.9))
        self.assertEqual(key['cleaned'],dict(complete=5,incomplete=2,duplicate_members=3,duplicate_groups=1,passing=2,score=28.6))
        self.assertEqual(data['after']['rows'],7)
        self.assertEqual(data['after']['score'],self.result(composite_key='[]')['after']['score'])

    def test_filter_highlights_all_key_columns_and_never_blanks(self):
        before = self.result(kind='preview',filter='composite',view='raw')
        after = self.result(kind='preview',filter='composite')
        self.assertEqual(before['row_numbers'],[1,3])
        self.assertEqual(after['row_numbers'],[1,3,4])
        self.assertEqual(after['key_flags'],[[0,1]]*3)
        self.assertEqual(self.result(kind='preview',filter='composite',query='15',column='2')['row_numbers'],[3])
        self.assertEqual(self.result(kind='preview',filter='composite',composite_key='[]')['total'],0)

    def test_collision_safe_and_empty(self):
        self.assertEqual(composite_summary([['a,b','c'],['a','b,c']], [0,1])['duplicate_members'],0)
        self.assertEqual(composite_summary([['A','1'],['a','1']], [0,1])['duplicate_members'],0)
        self.assertIsNone(composite_summary([], [0,1])['score'])
        self.assertIsNone(composite_summary([], []))

    def test_strict_key_validation(self):
        for value in ('[0]','[0,0]','[0,99]','[true,1]','["0",1]','null','{}','[[0],1]'):
            with self.subTest(value=value):
                self.assertEqual(self.request(composite_key=value).status_code,400)

    def test_recipe_round_trip(self):
        saved = self.request(kind='recipe')
        self.assertEqual(saved.status_code,200)
        payload = json.loads(saved.data)
        self.assertEqual(payload['settings']['composite_key'],[0,1])
        self.assertEqual(self.result(composite_key='[]',recipe=json.dumps(payload))['validation']['composite']['cleaned']['duplicate_members'],3)
        del payload['settings']['composite_key']
        self.assertIsNone(self.result(recipe=json.dumps(payload))['validation']['composite']['raw'])

    def test_pdf_and_exports(self):
        pdf = self.request(kind='pdf')
        self.assertEqual(pdf.status_code,200)
        for phrase in ('Composite key validation','Repeated key members','Incomplete key rows'):
            self.assertIn(phrase.encode().hex().encode(),pdf.data)
        with patch('app.composite_summary',side_effect=AssertionError('unused composite computation')):
            for kind in ('csv','xlsx','recipe','review','cleared'):
                self.assertEqual(self.request(kind=kind).status_code,200)
