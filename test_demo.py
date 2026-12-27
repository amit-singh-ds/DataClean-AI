# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Parity between the public synthetic-data demo and the offline Python engine."""
import itertools
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from analysis_rules import analyze
from engine import measures, profile, read_table


@unittest.skipUnless(shutil.which('node'), 'Optional browser demo parity test requires Node.js.')
class DemoParity(unittest.TestCase):
    def test_sample_workflows(self):
        fixtures = {}
        for name in ('orders', 'insights'):
            header, rows = read_table(Path(f'samples/{name}.csv').read_bytes(), name+'.csv')
            fixtures[name] = dict(header=header, rows=rows)
        scenarios = []
        expected = []
        for name, trim, dedup, mode, amount in itertools.product(
                fixtures, (False, True), (False, True), ('keep','fill','drop'), ('default','keep','median')):
            fixture = fixtures[name]
            header, rows = fixture['header'], fixture['rows']
            rules = {} if amount == 'default' else {str(header.index('Amount')): {'method':amount}}
            cleaned, changes, _, _ = analyze(header, rows, measures(header, rows), trim, dedup,
                                             mode, 'Unknown', None, json.dumps(rules), include_insights=False)
            scenarios.append(dict(name=name, trim=trim, dedup=dedup, mode=mode, amountMethod=amount))
            expected.append(dict(rows=cleaned,changes=changes,profile=profile(cleaned,len(header))))
        script = """
const fs=require('node:fs');
const vm=require('node:vm');
const {cleanSample,profileSample}=require('./docs/demo/engine.js');
const source=fs.readFileSync('docs/demo/samples.js','utf8');
const fixtures=vm.runInNewContext(source+'\\nSAMPLES;');
const scenarios=JSON.parse(fs.readFileSync(0,'utf8'));
const result=scenarios.map(s=>{
  const {header,rows}=fixtures[s.name], r=cleanSample(header,rows,s);
  return {rows:r.rows,changes:r.changes,profile:profileSample(header,r.rows)};
});
process.stdout.write(JSON.stringify(result));
"""
        output = subprocess.run(['node','-e',script],input=json.dumps(scenarios),text=True,
                                check=True,capture_output=True)
        actual = json.loads(output.stdout)
        for s, a, e in zip(scenarios,actual,expected):
            with self.subTest(scenario=s):
                self.assertEqual(a,e)

    def test_csv_escaping(self):
        script = """
const {sampleCSV}=require('./docs/demo/engine.js');
process.stdout.write(sampleCSV(['Header'],[['a,b'],['"quoted"'],['line\\nbreak']]));
"""
        result=subprocess.run(['node','-e',script],check=True,capture_output=True).stdout
        header,rows=read_table(result,'test.csv')
        self.assertEqual(header,['Header'])
        self.assertEqual(rows,[['a,b'],['"quoted"'],['line\nbreak']])
