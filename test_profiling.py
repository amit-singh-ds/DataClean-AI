# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
import io
import unittest
from unittest.mock import patch
from app import app
from profiling import column_profiles, recommendations


class ProfileTests(unittest.TestCase):
    def test_exact_counts_and_whitespace(self):
        values = [['Pune'], ['Pune'], [' pune '], ['pune'], ['  '], ['']]
        p = column_profiles(values, 1)[0]
        self.assertEqual((p['present'], p['missing'], p['distinct'], p['unique']), (4, 2, 3, 2))
        self.assertEqual(p['whitespace'], 1)
        self.assertEqual(p['completeness'], 66.7)
        self.assertEqual(p['frequent'][0], {'value':'Pune','truncated':False,'count':2})

    def test_empty_and_bounded_values(self):
        self.assertIsNone(column_profiles([], 1)[0]['completeness'])
        p = column_profiles([['x'*1000], *[[str(i)] for i in range(10)]], 1)[0]
        self.assertEqual(len(p['frequent']), 5)
        self.assertTrue(p['frequent'][0]['truncated'])
        self.assertEqual(len(p['frequent'][0]['value']), 100)

    def test_recommendation_priorities(self):
        rows = [['', 'Pune', str(i)] for i in range(10)]
        p = column_profiles(rows, 3)
        r = recommendations(p, [2])
        self.assertEqual([(x['index'],x['title']) for x in r],
                         [(0,'All values missing'),(1,'Constant observed values'),(2,'All observed values unique')])

    def test_api_before_and_after(self):
        with app.test_client() as c:
            r = c.post('/process', data={'trim':'1','dedup':'1','mode':'keep'},
                       headers={'X-Local':'1'}, base_url='http://localhost')
            self.assertEqual(r.status_code,200)
            p=r.json['profiling']
            self.assertEqual(p['raw'][0]['present'],12)
            self.assertEqual(p['cleaned'][0]['present'],10)
            self.assertEqual(p['cleaned'][2]['missing'],2)
            self.assertEqual(r.json['after']['score'],92)

    def test_zero_rows(self):
        with app.test_client() as c:
            r=c.post('/process',data={'file':(io.BytesIO(b'ID,City\n1,\n2,\n'),'data.csv'),'mode':'drop'},
                     headers={'X-Local':'1'},base_url='http://localhost')
            self.assertEqual(r.status_code,200)
            self.assertIsNone(r.json['profiling']['cleaned'][0]['completeness'])
            self.assertEqual(r.json['profiling']['recommendations'],[])

    def test_exports_skip_ml_and_profiling(self):
        with app.test_client() as c, patch('analysis_rules.inspect_columns', side_effect=AssertionError('ML should not run')), patch('app.column_profiles', side_effect=AssertionError('Profiling should not run')):
            for kind in ('csv','xlsx','recipe','preview'):
                r=c.post('/process',data={'kind':kind,'trim':'1','dedup':'1'},headers={'X-Local':'1'},base_url='http://localhost')
                self.assertEqual(r.status_code,200,kind)
                r.close()


if __name__ == '__main__':
    unittest.main()
