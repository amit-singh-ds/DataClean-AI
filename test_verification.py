# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
import csv
import io
import json
import unittest
from app import app
from verification import parse_confirmations, verification_summary

class VerificationTests(unittest.TestCase):
    RAW=b'ID,Amount,City\nA,10.10,Pune\nB,,Delhi\nC,20.20,\nD,,\n'
    def request(self, raw=None, **params):
        return app.test_client().post('/process',base_url='http://localhost',
          headers={'X-Local':'1'},data={'file':(io.BytesIO(raw if raw is not None else self.RAW),'test.csv'),
             'trim':'1','dedup':'1','measure':'1','rules':'{"1":{"method":"median"}}',**params})
    def payload(self, **params):
        r=self.request(**params)
        self.assertEqual(r.status_code,200,r.json)
        return r.json

    def token(self):
        return self.payload()['review']['attestations'][1]['1']['token']

    def test_pending_and_totals(self):
        r=self.payload()
        v=r['review']['verification']
        self.assertEqual((v['confirmed'],v['unconfirmed'],v['pending_rows'],v['cleared_rows']),(0,2,3,1))
        self.assertEqual(v['measure'],dict(column=1,total='30.30',observed=2,confirmed=0,unconfirmed=2,missing=0,invalid=0))
        r=self.payload(confirmations=json.dumps([self.token()]))
        v=r['review']['verification']
        self.assertEqual((v['confirmed'],v['pending_rows'],v['cleared_rows']),(1,2,2))
        self.assertEqual(v['measure']['total'],'45.45')
        self.assertEqual(r['after']['score'],self.payload()['after']['score'])

    def test_confirmation_does_not_transfer(self):
        a=json.dumps([self.token()])
        changed=self.payload(raw=self.RAW.replace(b'Delhi',b'Mumbai'),confirmations=a)
        self.assertEqual(changed['review']['verification']['confirmed'],0)
        changed=self.payload(rules='{"1":{"method":"fill"}}',fill='15.15',confirmations=a)
        self.assertEqual(changed['review']['verification']['confirmed'],0)

    def test_filter_and_undo(self):
        p=self.payload(kind='preview',filter='pending',confirmations=json.dumps([self.token()]))
        self.assertEqual(p['row_numbers'],[3,4])
        p=self.payload(kind='preview',filter='filled',confirmations=json.dumps([self.token()]))
        self.assertTrue(p['attestations'][0]['1']['confirmed'])
        self.assertFalse(p['attestations'][1]['1']['confirmed'])
        self.assertEqual(self.payload()['review']['verification']['confirmed'],0)

    def test_all_exports_and_audit(self):
        params=dict(confirmations=json.dumps([self.token()]))
        def csv_rows(kind):
            res=self.request(kind=kind,**params)
            self.assertEqual(res.status_code,200)
            return list(csv.reader(io.StringIO(res.data.decode('utf-8-sig'))))
        self.assertEqual([r[0] for r in csv_rows('cleared')[1:]],['A','B'])
        self.assertEqual(len(csv_rows('csv')),5)
        self.assertEqual([r[4] for r in csv_rows('review')[1:]],['filled_user_confirmed','missing','filled_unverified','missing'])
        pdf=self.request(kind='pdf',**params).data
        for s in ('Included measure total','45.45','Observed values are not independently verified. This total is not certified revenue.'):
            self.assertIn(s.encode().hex().encode(),pdf)

    def test_malformed_and_capacity(self):
        for invalid in ('{}','["abc"]','[1]',json.dumps(['f'*64]*2001)):
            self.assertEqual(self.request(confirmations=invalid).status_code,400)
        self.assertEqual(len(parse_confirmations(json.dumps(['f'*64]*2))),1)

    def test_invalid_checked_value_excluded(self):
        result=verification_summary([['Unknown'],['-0.2'],['.1'],['']],
             [dict(missing=[],filled=[0]),dict(missing=[],filled=[]),dict(missing=[],filled=[]),dict(missing=[0],filled=[])],
             [{'0':{'confirmed':True}},{},{},{}],0)
        self.assertEqual(result['measure'],dict(column=0,total='-0.1',observed=2,confirmed=0,unconfirmed=0,missing=1,invalid=1))

if __name__=='__main__':
    unittest.main()
