# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
import csv
import io
import unittest
from pathlib import Path

from app import app, export
from engine import clean, profile, read_table


class TestCleaning(unittest.TestCase):
    def test_order(self):
        rows = [[' 001 ', ' '], ['001', 'Unknown']]
        self.assertEqual(clean(rows, mode='fill')[0], [['001','Unknown']])
        self.assertEqual(rows[0][0], ' 001 ')

    def test_no_rules(self):
        rows = [[' A '], [' A ']]
        self.assertEqual(clean(rows, False, False)[0], rows)

    def test_empty(self):
        out, _ = clean([['']], mode='drop')
        self.assertIsNone(profile(out,1)['score'])

    def test_invalid(self):
        for raw in [b'',b'a,a\n1,2',b'a,b\n1',b'a\n',b'a\n"open']:
            with self.assertRaises(ValueError if raw != b'a\n"open' else csv.Error):
                read_table(raw,'x.csv')

    def test_unicode(self):
        rows = [['001','पुणे'],['002','=1+2']]
        stream = export(['id','city'], rows, 'xlsx')
        self.assertEqual(read_table(stream.read(),'x.xlsx')[1],rows)

    def test_csv_guard(self):
        raw = export(['a'],[['=1+1'],['-12']], 'csv').read()
        self.assertEqual(read_table(raw,'a.csv')[1],[["'=1+1"],['-12']])

    def test_sample(self):
        for ext in ['csv','xlsx']:
            path = Path('samples/orders.'+ext)
            response = app.test_client().post('/process',headers={'X-Local':'1'},
                data={'file':(io.BytesIO(path.read_bytes()),path.name),'trim':'1','dedup':'1'})
            self.assertEqual(response.json['after']['score'],92)
            self.assertEqual(response.json['before']['duplicates'],2)

    def test_pdf(self):
        response = app.test_client().post('/process',headers={'X-Local':'1'},data={'kind':'pdf'})
        self.assertTrue(response.data.startswith(b'%PDF'))

    def test_limits(self):
        with self.assertRaises(ValueError):
            read_table(b'a\n'+b'x\n'*20001,'a.csv')

    def test_local_header(self):
        self.assertEqual(app.test_client().post('/process').status_code,403)

    def test_without_image_packages(self):
        import subprocess
        import sys
        subprocess.run([sys.executable, '-c', """
import sys
sys.modules['PIL'] = sys.modules['reportlab'] = None
from app import app
client = app.test_client()
assert client.get('/').status_code == 200
for kind in ('pdf','xlsx','csv'):
    res = client.post('/process', headers={'X-Local':'1'}, data={'kind':kind})
    assert res.status_code == 200, res.data
"""], check=True)

    def test_measure_export(self):
        from openpyxl import load_workbook
        opts = dict(trim='1', dedup='1', mode='fill', measure='4')
        client = app.test_client()
        headers = {'X-Local':'1'}
        stats = client.post('/process', headers=headers, data=opts).json
        self.assertEqual(stats['candidates'], [4])
        self.assertEqual(stats['after']['score'],98)
        response = client.post('/process',headers=headers,data=dict(opts,kind='xlsx'))
        sheet = load_workbook(io.BytesIO(response.data)).active
        self.assertEqual(sheet['A2'].value, '001')
        self.assertIsNone(sheet['E5'].value)
        self.assertEqual(sum(c.value or 0 for c in sheet['E'][1:]),9560)
        self.assertEqual(client.post('/process',headers=headers,data=dict(opts,measure='0')).status_code,400)

class TestStudio(unittest.TestCase):
    def request_data(self, raw, rules, kind=''):
        import json
        return app.test_client().post('/process', headers={'X-Local':'1'},data={
            'file':(io.BytesIO(raw),'sample.csv'),'trim':'1','dedup':'1',
            'rules':json.dumps(rules),'kind':kind})

    def test_median(self):
        result=self.request_data(Path('samples/audit.csv').read_bytes(),
            {2:{'method':'median'},1:{'method':'mode'},5:{'check':'dmy'}}).json
        self.assertEqual(result['cleaned'][3][2],'130')
        self.assertEqual(result['cleaned'][2][1],'Pune')
        self.assertEqual(result['cleaned'][2][5],'2026-01-15')
        self.assertEqual(result['cleaned'][6][5],'2026-02-30')
        self.assertEqual(result['details'][2]['outliers'],1)
        self.assertEqual(result['details'][2]['examples'],[6])
        self.assertEqual([d['invalid'] for d in result['details']],[0,0,0,1,1,1])

    def test_mean_excludes_duplicates(self):
        result=self.request_data(b'id,x\nA,10\nA,10\nB,30\nC,\n',{1:{'method':'mean'}})
        self.assertEqual(result.json['cleaned'][-1][1],'20')

    def test_tie(self):
        result=self.request_data(b'id,x\nA,D\nB,C\nC,\n',{1:{'method':'mode'}})
        self.assertEqual(result.json['cleaned'][-1][1],'')
        self.assertIn('No unique',result.json['details'][1]['note'])

    def test_format(self):
        raw=b'Date\n01/02/2025\n'
        self.assertEqual(self.request_data(raw,{}).json['cleaned'][0][0],'01/02/2025')
        self.assertEqual(self.request_data(raw,{0:{'check':'mdy'}}).json['cleaned'][0][0],'2025-01-02')

    def test_multipage(self):
        raw=(','.join('c'+str(i) for i in range(18))+'\n'+','.join(['x']*18)).encode()
        self.assertIn(b'/Count 8', self.request_data(raw,{},'pdf').data)

    def test_drop(self):
        self.assertEqual(self.request_data(b'id,x\nA,\nB,2\n',{1:{'method':'drop'}}).json['cleaned'],[['B','2']])

class TestInsights(unittest.TestCase):
    def test_forest(self):
        from insights import isolation
        data = list(range(50))+[10000]
        scores = isolation(data)
        self.assertEqual(scores, isolation(data))
        self.assertEqual(max(scores), scores[-1])
        self.assertGreater(scores[-1], 0.65)

    def test_small_and_constant(self):
        from insights import isolation
        self.assertFalse(isolation(list(range(7))))
        self.assertFalse(isolation([1]*30))

    def test_complete_pairs(self):
        from insights import inspect_columns
        info = inspect_columns([['1','6'],['2','4'],['3','2'],['4','']], [0,1],0)
        self.assertEqual(info['pairs'][0],dict(index=1,n=3,r=-1))
        self.assertEqual(sum(info['counts']),4)

    def test_constant_comparison(self):
        from insights import inspect_columns
        info = inspect_columns([['1','2']]*10,[0,1],0)
        self.assertIsNone(info['pairs'][0]['r'])
        self.assertEqual(info['counts'],[10])

    def test_demo_fill(self):
        c=app.test_client()
        opts=dict(sample='insights',focus='2',rules='{"2":{"method":"median"}}')
        result=c.post('/process',headers={'X-Local':'1'},data=opts).json
        self.assertEqual(result['insights']['count'],39)
        self.assertEqual(result['insights']['examples'][0]['row'],32)
        self.assertEqual(result['cleaned'][11][2],result['details'][2]['stats']['median'])
        self.assertEqual(result['after']['missing'],0)
        self.assertEqual(result['cleaned'][31][2],'8400')
