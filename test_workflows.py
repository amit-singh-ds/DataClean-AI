# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
import io
import json
import unittest
from unittest.mock import patch

from app import app
from workflows import parse_workflow, MAX_WORKFLOW_BYTES


class WorkflowTests(unittest.TestCase):
    RAW = b'Order,Line,Amount\nA,1,12\nA,2,\nA,2,\n'
    HEADER = ['Order', 'Line', 'Amount']

    def bundle(self):
        s = dict(trim=True,dedup=True,mode='keep',fill='Unknown',measure='',rules={},composite_key=[0,1])
        return dict(version=1,header=self.HEADER,checkpoints=[
            dict(name='Original rules',saved_at='2026-12-28T15:00:00.000Z',settings=s),
            dict(name='Keep repeats',saved_at='2026-12-28T15:01:00.000Z',settings={**s,'dedup':False})])

    def request(self,bundle=None,**opts):
        encoded=json.dumps(self.bundle() if bundle is None else bundle)
        raw=opts.pop('raw',self.RAW)
        return app.test_client().post('/process',headers={'X-Local':'1'},data={
            'file':(io.BytesIO(raw),'orders.csv'),'kind':'workflow','workflow':encoded,**opts})

    def test_valid_bundle_and_no_analysis(self):
        with patch('app.analyze',side_effect=AssertionError('Workflow validation should not clean rows')):
            result=self.request()
        self.assertEqual(result.status_code,200)
        self.assertEqual(result.json,self.bundle())
        self.assertNotIn('raw',result.json)
        self.assertNotIn('confirmations',result.json)

    def test_restore_checkpoint_uses_existing_recipe_validation(self):
        result=self.request().json
        for i,expected in enumerate((2,3)):
            recipe=json.dumps(dict(version=1,header=result['header'],settings=result['checkpoints'][i]['settings']))
            response=self.request(kind='',recipe=recipe)
            self.assertEqual(response.status_code,200,response.data)
            self.assertEqual(response.json['after']['rows'],expected)

    def test_reject_incompatible_schema(self):
        self.assertEqual(self.request(raw=b'Line,Order,Amount\n1,A,12\n').status_code,400)

    def test_reject_invalid_version_and_unknown_fields(self):
        for fields in ({'version':True},{'version':2},{'raw':[['private']]}):
            bundle=self.bundle();bundle.update(fields)
            self.assertEqual(self.request(bundle).status_code,400)

    def test_reject_invalid_names_dates_and_nested_rules(self):
        for fields in ({'name':'original RULES'},{'name':' '},{'name':'x'*81},{'saved_at':'bad'},
                       {'saved_at':'2026-12-28T15:00:00'},{'settings':{}},{'source_attestations':['secret']}):
            bundle=self.bundle();bundle['checkpoints'][1].update(fields)
            with self.subTest(fields=fields):
                self.assertEqual(self.request(bundle).status_code,400)

    def test_reject_empty_oversized_or_malformed_bundle(self):
        for count in (0,11):
            bundle=self.bundle();bundle['checkpoints']=[dict(bundle['checkpoints'][0],name=str(i)) for i in range(count)]
            self.assertEqual(self.request(bundle).status_code,400)
        with self.assertRaisesRegex(ValueError,'256 KiB'):
            parse_workflow(' '* (MAX_WORKFLOW_BYTES+1),self.HEADER,[])
        with self.assertRaisesRegex(ValueError,'Invalid JSON'):
            parse_workflow('{',self.HEADER,[])

    def test_legacy_recipe_without_composite(self):
        bundle=self.bundle();del bundle['checkpoints'][0]['settings']['composite_key']
        self.assertEqual(self.request(bundle).status_code,200)
