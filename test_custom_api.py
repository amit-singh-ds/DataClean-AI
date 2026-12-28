# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
import io
import json
import unittest
from app import app

class CustomApiTests(unittest.TestCase):
    RAW=b'ID,Status,Amount\n1,Open,10\n2,closed,101\n3,Closed,0\n4,,\n5,Open,-1\n'
    RULES={'1':{'constraint':{'type':'allowed','values':['Open','Closed']}},'2':{'constraint':{'type':'range','min':'0','max':'100'}}}

    def request(self, **opts):
        return app.test_client().post('/process',headers={'X-Local':'1'},data={
            'file':(io.BytesIO(self.RAW),'orders.csv'), 'trim':'1','dedup':'1','rules':json.dumps(self.RULES),**opts})

    def result(self,**opts):
        r=self.request(**opts)
        self.assertEqual(r.status_code,200,r.data)
        return r.json

    def test_counts_and_no_mutation(self):
        actual=self.result(); base=self.result(rules='{}')
        self.assertEqual(actual['cleaned'],base['cleaned'])
        self.assertEqual(actual['after'],base['after'])
        status,amount=actual['validation']['cleaned'][1:]
        self.assertEqual((status['custom_invalid'],status['missing'],status['score']),(1,1,60))
        self.assertEqual((amount['custom_invalid'],amount['missing'],amount['score']),(2,1,40))

    def test_filtered_preview(self):
        result=self.result(kind='preview',filter='custom',view='raw',column='2')
        self.assertEqual(result['row_numbers'],[2,5])
        self.assertEqual(result['key_flags'],[[2],[2]])
        all_columns=self.result(kind='preview',filter='custom')
        self.assertEqual(all_columns['key_flags'],[[1,2],[2]])

    def test_recipe_workflow_and_pdf(self):
        recipe=json.loads(self.request(kind='recipe').data)
        self.assertEqual(recipe['settings']['rules'], self.RULES)
        workflow=dict(version=1,header=recipe['header'],checkpoints=[dict(name='Business',saved_at='2026-12-28T00:00:00Z',settings=recipe['settings'])])
        self.assertEqual(self.result(kind='workflow',workflow=json.dumps(workflow)),workflow)
        restored=self.result(recipe=json.dumps(recipe))
        self.assertEqual(restored['validation']['cleaned'][2]['custom_invalid'],2)
        response=self.request(kind='pdf')
        self.assertEqual(response.status_code,200)
        self.assertIn(b'Custom failures:'.hex().encode(),response.data)

    def test_invalid_request(self):
        self.assertEqual(self.request(rules=json.dumps({'1':{'constraint':{'type':'allowed','values':[]}}})).status_code,400)
