# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
import io
import json
import unittest

from app import app


class PreviewTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.raw = ('ID,City,Amount\n' + ''.join(
            f'{i:03},Pune,{i}\n' for i in range(1, 131)) +
            '131,Mumbai,\n132,पुणे,900\n133,Straße,100\n').encode()

    def preview(self, raw=None, **opts):
        return self.client.post('/process', headers={'X-Local':'1'}, data={
            'file':(io.BytesIO(self.raw if raw is None else raw),'test.csv'),
            'kind':'preview', 'trim':'1','dedup':'1', **opts})

    def test_pages_full_dataset(self):
        r = self.preview(page='3').json
        self.assertEqual((r['total'], r['pages'], r['page_size']), (133, 3, 50))
        self.assertEqual(r['rows'][0][0], '101')
        self.assertEqual(r['row_numbers'], list(range(101,134)))
        self.assertEqual(self.preview(page='4').json['page'],3)

    def test_search_beyond_first_page(self):
        r = self.preview(query='mumbai', column='1').json
        self.assertEqual(r['rows'], [['131','Mumbai','']])
        self.assertEqual(r['row_numbers'], [131])
        self.assertEqual(self.preview(query='mumbai', column='0').json['total'],0)

    def test_unicode_casefold(self):
        self.assertEqual(self.preview(query='STRASSE').json['row_numbers'],[133])
        self.assertEqual(self.preview(query='पुणे').json['row_numbers'],[132])

    def test_missing_and_before_after(self):
        self.assertEqual(self.preview(filter='missing', view='raw').json['row_numbers'],[131])
        self.assertEqual(self.preview(filter='missing', mode='fill').json['total'],0)
        self.assertEqual(self.preview(filter='missing',mode='fill',view='raw').json['total'],1)

    def test_duplicate_members(self):
        raw=b'Name,City\nA,Pune\nB,Mumbai\nA,Pune\n'
        r=self.preview(raw, filter='duplicate', view='raw').json
        self.assertEqual(r['row_numbers'],[1,3])
        self.assertEqual(self.preview(raw, filter='duplicate').json['total'],0)
        self.assertEqual(self.preview(raw, filter='duplicate',dedup='0').json['total'],2)

    def test_invalid_formats(self):
        raw=b'Email,Amount,Date\na@b.com,10,2026-12-01\nbad,unknown,2026-02-30\n,12,\n'
        rules=json.dumps({'1':{'check':'number'}})
        r=self.preview(raw,filter='invalid',rules=rules).json
        self.assertEqual(r['row_numbers'],[2])
        self.assertEqual(self.preview(raw,filter='invalid',rules=rules,view='raw').json['row_numbers'],[2])
        analysis=self.preview(raw,kind='',rules=rules).json
        self.assertEqual(analysis['details'][1]['invalid'],1)

    def test_empty_and_invalid_requests(self):
        empty=self.preview(b'x\n""\n',mode='drop').json
        self.assertEqual((empty['page'],empty['pages'],empty['total']), (1,1,0))
        for opt in ({'page':'0'},{'page':'999999'},{'page':'a'},{'view':'unknown'},
                    {'filter':'anything'},{'column':'99'},{'query':'x'*201}):
            with self.subTest(opt=opt):
                self.assertEqual(self.preview(**opt).status_code,400)

    def test_filter_does_not_change_exports(self):
        result=self.preview(kind='csv',query='Mumbai',filter='missing')
        self.assertEqual(result.status_code,200)
        self.assertEqual(len(result.data.decode('utf-8-sig').splitlines()),134)

    def test_preview_has_no_full_dataset_payload(self):
        result=self.preview().json
        self.assertEqual(len(result['rows']),50)
        self.assertNotIn('cleaned',result)
        self.assertNotIn('insights',result)
