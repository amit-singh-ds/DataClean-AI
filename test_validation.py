# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Non-destructive validation, key filtering and report regression coverage."""
import csv
import io
import json
import unittest
from unittest.mock import patch
from pathlib import Path

from app import app
from validation import validation_columns


class ValidationTests(unittest.TestCase):
    RAW = b'Customer ID,Qty,Active\nA,1,yes\nA,-2,no\nB,2.5,true\nb,3,other\n,4,1\n A ,5,0\n'
    RULES = {'0': {'unique': True}, '1': {'check': 'integer'}, '2': {'check': 'boolean'}}

    def request(self, raw=None, **opts):
        return app.test_client().post('/process', headers={'X-Local':'1'}, data={
            'file':(io.BytesIO(self.RAW if raw is None else raw),'data.csv'),
            'trim':'1','dedup':'1','rules':json.dumps(self.RULES),**opts})

    def result(self, **opts):
        response = self.request(**opts)
        self.assertEqual(response.status_code, 200, response.data)
        return response.json

    def test_unique_key_counts_and_no_automatic_deletion(self):
        result = self.result()
        a, b = result['validation']['raw'][0], result['validation']['cleaned'][0]
        self.assertEqual((a['duplicate_members'], a['duplicate_groups'], a['score']), (2,1,50.0))
        self.assertEqual((b['duplicate_members'], b['duplicate_groups'], b['score']), (3,1,33.3))
        self.assertEqual(result['after']['rows'], 6)
        self.assertEqual(result['cleaned'][1], ['A','-2','no'])
        self.assertIn('Repeated configured key', [x['title'] for x in result['profiling']['recommendations']])

    def test_new_format_checks(self):
        result = self.result()
        self.assertEqual(result['validation']['cleaned'][1]['invalid'], 1)
        self.assertEqual(result['validation']['cleaned'][2]['invalid'], 1)
        raw = b'Qty\n-1\n0\n+2.5\nbad\n" "\n'
        result = self.result(raw=raw,rules='{"0":{"check":"nonnegative"}}')
        self.assertEqual(result['validation']['cleaned'][0]['invalid'],2)
        self.assertEqual(result['validation']['cleaned'][0]['score'],40.0)

    def test_overlap_counted_once(self):
        result = validation_columns(['Code'], [['bad'],['bad'],['1'],['']], [], {'0':{'check':'integer','unique':True}})[0]
        self.assertEqual((result['invalid'],result['duplicate_members'],result['flagged'],result['score']),(2,2,2,25.0))
        self.assertIsNone(validation_columns(['Code'], [], [], {})[0]['score'])

    def test_key_filter_before_after_and_highlights(self):
        raw = self.result(kind='preview', filter='key', view='raw', column='0')
        after = self.result(kind='preview', filter='key', column='0')
        self.assertEqual(raw['row_numbers'],[1,2])
        self.assertEqual(after['row_numbers'],[1,2,6])
        self.assertEqual(after['key_flags'],[[0],[0],[0]])
        self.assertEqual(self.result(kind='preview',filter='key',column='1')['total'],0)
        self.assertEqual(self.result(kind='preview',filter='key',rules='{}')['total'],0)
        self.assertEqual(self.result(kind='preview',filter='key',query='A')['total'],3)

    def test_unique_counts_after_duplicate_removal(self):
        result = self.result(raw=b'ID,Value\n001,A\n001,A\n002,B\n',rules='{"0":{"unique":true}}')
        self.assertEqual(result['validation']['raw'][0]['duplicate_members'],2)
        self.assertEqual(result['validation']['cleaned'][0]['duplicate_members'],0)

    def test_filtered_exports_and_score_unchanged(self):
        left = self.result()
        right = self.result(rules='{}')
        self.assertEqual(left['after']['score'],right['after']['score'])
        response = self.request(kind='csv',filter='key',column='0')
        self.assertEqual(response.status_code,200)
        self.assertEqual(len(list(csv.reader(io.StringIO(response.data.decode('utf-8-sig'))))),7)

    def test_recipes_and_validation_flags(self):
        response = self.request(kind='recipe')
        recipe = json.loads(response.data)
        self.assertTrue(recipe['settings']['rules']['0']['unique'])
        self.assertEqual(self.result(recipe=json.dumps(recipe))['validation']['cleaned'][0]['duplicate_members'],3)
        for rules in ('{"0":{"unique":"true"}}','{"0":{"unique":1}}','{"0":{"check":"weird"}}'):
            self.assertEqual(self.request(rules=rules).status_code,400)
        self.assertEqual(self.request(raw=b'Amount\n1\n2\n', rules='{"0":{"method":"median","check":"integer"}}').status_code,400)

    def test_pdf_includes_profile_summary(self):
        response = self.request(kind='pdf')
        self.assertEqual(response.status_code,200)
        for phrase in ('Column quality and key checks','Rule score: 50.0 to 33.3','Format: text     Repeated key members: 2 to 3'):
            self.assertIn(phrase.encode().hex().encode(),response.data)

    def test_case_study_keeps_legitimate_customer_repeats(self):
        raw = (Path(__file__).parent / 'samples' / 'quality-keys.csv').read_bytes()
        result = self.result(raw=raw,rules='{"0":{"unique":true},"1":{"unique":false},"2":{"check":"integer"},"4":{"check":"boolean"}}')
        columns = result['validation']['cleaned']
        self.assertEqual(result['after']['rows'],6)
        self.assertEqual(columns[0]['duplicate_members'],2)
        self.assertEqual(columns[1]['duplicate_members'],0)
        self.assertEqual(columns[2]['invalid'],1)
        self.assertEqual(columns[4]['invalid'],1)

    def test_validation_skipped_for_ordinary_exports(self):
        with patch('app.validation_columns',side_effect=AssertionError('Unused validation work')):
            for kind in ('csv','xlsx','recipe','preview'):
                self.assertEqual(self.request(kind=kind).status_code,200)


if __name__ == '__main__':
    unittest.main()
