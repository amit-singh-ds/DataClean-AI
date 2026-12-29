# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
import csv
import io
import json
import unittest
from app import app
from unittest.mock import patch

class AuditReportTests(unittest.TestCase):
    # Initial duplicate, date normalization collision, and a missing-value removal.
    RAW=b'ID,Date,Status,Amount\nA,2026-01-01,Open,10\n A ,2026-01-01,Open,10\nA,2026/01/01,Open,10\nB,2026-01-01,,20\n C ,2026/01/02,Closed,30\n'

    def request(self, kind, raw=None, **opts):
        return app.test_client().post('/process', headers={'X-Local':'1'}, data={
            'file':(io.BytesIO(self.RAW if raw is None else raw),'audit.csv'),
            'trim':'1','dedup':'1','mode':'keep','kind':kind,**opts})

    def csv_rows(self,kind,**opts):
        r=self.request(kind,**opts)
        self.assertEqual(r.status_code,200,r.data)
        return list(csv.reader(io.StringIO(r.data.decode('utf-8-sig'))))

    def test_removals_and_retained_changes(self):
        audit=self.csv_rows('audit',rules=json.dumps({'2':{'method':'drop'}}))
        self.assertEqual(audit[1:],[
            ['2','','','','initial_duplicate'],
            ['3','','','','final_duplicate'],
            ['4','','','','missing_value_rule'],
            ['5','2','1','ID','trimmed'],
            ['5','2','2','Date','normalized']])

    def test_fill_and_formula_safe_header(self):
        audit=self.csv_rows('audit',raw=b'ID,=NAME\nA,  \n', mode='fill',fill='secret-value')
        self.assertEqual(audit[1],['1','1','2',"'=NAME",'trimmed;filled'])
        self.assertNotIn('secret-value',str(audit))

    def test_quality_before_after(self):
        raw=b'ID,Status,Amount\nA,Pending,4\nA,Other,101\nA,Other,101\nB,,\n'
        rules={'0':{'unique':True},'1':{'constraint':{'type':'allowed','values':['Pending']}},'2':{'constraint':{'type':'range','min':'0','max':'100'}}}
        issues=self.csv_rows('issues',raw=raw,rules=json.dumps(rules),composite_key='[0,1]')
        self.assertIn(['before','2','2','','','duplicate_row_member;composite_key_repeated'],issues)
        self.assertIn(['before','3','3','1','ID','repeated_key'],issues)
        self.assertIn(['after','2','2','2','Status','custom_constraint'],issues)
        self.assertIn(['after','4','3','','','composite_key_incomplete'],issues)
        self.assertIn(['after','4','3','3','Amount','missing'],issues)
        self.assertFalse(any(r[0]=='after' and r[1]=='3' for r in issues))
        self.assertNotIn('101',str(issues))

    def test_empty_and_all_removed(self):
        raw=b'ID,Status\nA,Open\n'
        self.assertEqual(len(self.csv_rows('audit',raw=raw)),1)
        self.assertEqual(len(self.csv_rows('issues',raw=raw)),1)
        raw=b'ID,Status\nA,\n'
        self.assertEqual(self.csv_rows('audit',raw=raw,mode='drop')[1][-1],'missing_value_rule')
        self.assertEqual(len(self.csv_rows('issues',raw=raw,mode='drop')),2)

    def test_invalid_format_and_multiple_flags(self):
        raw=b'ID,Email\n1,invalid\n2,invalid\n'
        rules={'1':{'unique':True,'constraint':{'type':'allowed','values':['ok@example.org']}}}
        issues=self.csv_rows('issues',raw=raw,rules=json.dumps(rules))
        self.assertIn(['after','1','1','2','Email','invalid_format;repeated_key;custom_constraint'],issues)

    def test_export_skips_unused_dashboard_metrics(self):
        with patch('app.validation_columns',side_effect=AssertionError('unused')), patch('app.column_profiles',side_effect=AssertionError('unused')):
            for kind in ('audit','issues'):
                self.assertEqual(self.request(kind).status_code,200)
