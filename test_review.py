# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
import csv
import io
import json
import unittest
from app import app
from engine import clean


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.raw = (b'ID,City,Amount,Flag\nA,Pune,10,ok\n A ,Pune,10,ok\n'
                    b'B,Delhi,,ok\nB,Delhi,10,ok\nC,,,\nD,Mumbai,,ok\nE,,20,ok\n')
        self.rules = json.dumps({'2': {'method':'median'}, '3': {'method':'drop'}})

    def request(self, raw=None, **kwargs):
        return self.client.post('/process', base_url='http://localhost', headers={'X-Local':'1'}, data={
            'file':(io.BytesIO(self.raw if raw is None else raw),'sample.csv'),
            'trim':'1','dedup':'1','rules':self.rules,**kwargs})

    def test_source_identity_and_retained_review(self):
        r=self.request().json
        self.assertEqual([row[0] for row in r['cleaned']], ['A','B','D','E'])
        self.assertEqual([p['source_record'] for p in r['review']['cleaned']],[1,3,6,7])
        self.assertEqual(r['review']['cleaned'][1],dict(source_record=3,filled=[2],missing=[]))
        self.assertEqual(r['review']['cleaned'][-1],dict(source_record=7,filled=[],missing=[1]))
        self.assertEqual(r['review']['summary'],dict(filled_cells=2,filled_rows=2,missing_cells=1,
                            missing_rows=1,review_rows=3,excluded_fills=1,filled_by_column=[0,0,2,0]))
        self.assertEqual(r['changes']['filled'],3)
        self.assertEqual(r['raw'][2][2],'')

    def test_observed_first_duplicate_excludes_fill(self):
        raw=b'ID,Amount\nA,10\nA,\nB,10\n'
        r=self.request(raw,rules=json.dumps({'1':{'method':'median'}})).json
        self.assertEqual(r['review']['summary']['filled_cells'],0)
        self.assertEqual(r['review']['summary']['excluded_fills'],1)
        self.assertEqual([p['source_record'] for p in r['review']['cleaned']],[1,3])

    def test_review_filters_and_source_alignment(self):
        r=self.request(kind='preview',filter='review').json
        self.assertEqual(r['row_numbers'],[2,3,4])
        self.assertEqual([p['source_record'] for p in r['review']],[3,6,7])
        r=self.request(kind='preview',filter='filled',query='mumbai').json
        self.assertEqual(r['row_numbers'],[3])
        self.assertEqual(r['review'][0]['source_record'],6)
        raw=self.request(kind='preview',view='raw',filter='review').json
        self.assertEqual(raw['row_numbers'],[3,5,6,7])
        self.assertEqual(self.request(kind='preview',view='raw',filter='filled').json['total'],0)

    def test_audit_csv_full_dataset_not_preview(self):
        result=self.request(kind='review',query='not found',filter='missing')
        rows=list(csv.reader(io.StringIO(result.data.decode('utf-8-sig'))))
        self.assertEqual(rows[1:],[
            ['2','3','3','Amount','filled_unverified','median','10'],
            ['3','6','3','Amount','filled_unverified','median','10'],
            ['4','7','2','City','missing','keep','']])
        self.assertIn('review-audit.csv', result.headers['Content-Disposition'])
        result.close()

    def test_zero_rows_and_formula_guard(self):
        empty=self.request(b'A,B\n1,\n',rules='{}',mode='drop').json
        self.assertEqual(empty['review']['summary']['review_rows'],0)
        self.assertEqual(empty['review']['cleaned'],[])
        r=self.request(b'ID,Value\n1,\n',rules='{}',kind='review',mode='fill',fill='=1+1')
        rows=list(csv.reader(io.StringIO(r.data.decode('utf-8-sig'))))
        self.assertEqual(rows[1][-1],"'=1+1")

    def test_pdf_summary(self):
        r=self.request(kind='pdf')
        self.assertEqual(r.status_code,200)
        for line in ('Retained cells: 2 filled, 1 blank | 3 rows with fills or blanks',
                     'Fill operations on removed rows: 1. App does not independently verify sources.'):
            self.assertIn(line.encode('ascii').hex().encode('ascii'),r.data)

    def test_pagination_bounded_metadata(self):
        raw=('ID,Amount\n'+''.join(f'{i},\n' for i in range(1,81))).encode()
        r=self.request(raw,rules='{}',kind='preview',filter='review',page='2').json
        self.assertEqual(len(r['rows']),30)
        self.assertEqual(r['review'][0]['source_record'],51)
        self.assertEqual(r['review'][-1]['source_record'],80)

    def test_engine_optional_source_mapping(self):
        rows=[[' A '],['A'],['B']]
        out,changes,source=clean(rows,return_source=True)
        self.assertEqual((out,source),([['A'],['B']],[1,3]))
        self.assertEqual(rows[0],[' A '])


if __name__ == '__main__':
    unittest.main()
