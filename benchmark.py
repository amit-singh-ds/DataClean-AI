# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Repeatable synthetic benchmark for the supported 20,000-row / 200,000-cell limit."""
import argparse
import csv
import io
import json
import platform
import time
import tracemalloc
from app import app
from process_memory import process_memory_report


def synthetic(rows):
    stream=io.StringIO(newline='')
    writer=csv.writer(stream)
    writer.writerow(['ID','City','Amount','Units','Category','Channel','Region','Date','Rating','Status'])
    for i in range(rows):
        writer.writerow([f'{i:06}', ['Pune',' Mumbai ','Delhi'][i%3],
                         '' if i%13==0 else str(100+i%1500), str(i%12+1),
                         ['A','B','C'][i%3], 'Online', 'West', '2026-12-01', str(i%5+1), 'Open'])
    return stream.getvalue().encode()


def run(rows, memory=False):
    source=synthetic(rows)
    if memory:
        tracemalloc.start()
    started=time.perf_counter()
    with app.test_client() as client:
        response=client.post('/process',base_url='http://localhost',headers={'X-Local':'1'},
                             data={'file':(io.BytesIO(source),'benchmark.csv'),'trim':'1','dedup':'1','mode':'keep','focus':'2'})
        assert response.status_code == 200, response.json
        assert response.json['after']['rows']==rows
        assert len(response.json['profiling']['cleaned'])==10
        assert response.json['insights']['count'] == rows-(rows+12)//13
    elapsed=time.perf_counter()-started
    peak=None
    if memory:
        _,peak=tracemalloc.get_traced_memory()
        tracemalloc.stop()
    return dict(rows=rows,cells=rows*10,input_bytes=len(source),response_bytes=len(response.data),
                seconds=round(elapsed,3),python_traced_peak_mib=round(peak/1024**2,2) if peak else None)


def run_exports(rows):
    """Measure data downloads separately from analysis and PDF reporting."""
    source = synthetic(rows)
    result = {}
    for kind in ('csv', 'xlsx'):
        started = time.perf_counter()
        with app.test_client() as client:
            response = client.post('/process', base_url='http://localhost', headers={'X-Local':'1'},
                data={'file': (io.BytesIO(source), 'benchmark.csv'), 'trim':'1',
                      'dedup':'1', 'mode':'keep', 'measure':'2', 'kind':kind})
            elapsed = time.perf_counter() - started
            assert response.status_code == 200, response.data[:300]
            assert response.data.startswith(b'\xef\xbb\xbf' if kind == 'csv' else b'PK')
            result[kind] = dict(seconds=round(elapsed,3), output_bytes=len(response.data))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rows',type=int,default=20000,choices=range(1,20001),metavar='1..20000')
    parser.add_argument('--memory',action='store_true',help='Trace Python allocations (adds timing overhead).')
    parser.add_argument('--exports',action='store_true',help='Also measure CSV and XLSX downloads without tracing.')
    args=parser.parse_args()
    report = dict(platform=platform.system(),python=platform.python_version(),result=run(args.rows,args.memory))
    if args.exports:
        report['exports'] = run_exports(args.rows)
    report['process_memory'] = process_memory_report()
    print(json.dumps(report,indent=2))
