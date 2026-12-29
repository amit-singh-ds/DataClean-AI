# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Generate and clean a synthetic large CSV without retaining the input in RAM."""
import argparse
import csv
import json
from pathlib import Path
import platform
import tempfile
import time

from large_csv import clean_csv
from process_memory import process_memory_report


def run(rows):
    with tempfile.TemporaryDirectory(prefix='dataclean-large-benchmark-') as directory:
        source, destination = Path(directory) / 'raw.csv', Path(directory) / 'cleaned.csv'
        with source.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['ID','City','Amount','Units','Category','Channel','Region','Date','Rating','Status'])
            for i in range(rows):
                j = i-1 if i and i % 1000 == 0 else i
                writer.writerow([f'{j:06}', ['Pune',' Mumbai ','Delhi'][j%3],
                                 '' if j%13==0 else str(100+j%1500), str(j%12+1),
                                 ['A','B','C'][j%3], 'Online', 'West', '2026-12-01', str(j%5+1), 'Open'])
        input_bytes = source.stat().st_size
        started = time.perf_counter()
        stats = clean_csv(source, destination)
        elapsed = time.perf_counter() - started
        expected_duplicates = (rows-1)//1000
        assert stats['input_rows'] == rows
        assert stats['duplicates_removed'] == expected_duplicates
        assert stats['output_rows'] == rows-expected_duplicates
        return dict(input_rows=rows, input_cells=rows*10, input_bytes=input_bytes,
                    output_rows=stats['output_rows'], duplicates_removed=stats['duplicates_removed'],
                    output_bytes=stats['output_bytes'], seconds=round(elapsed,3))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rows', type=int, default=250000, choices=range(1,250001),
                        metavar='1..250000')
    args = parser.parse_args()
    result = run(args.rows)
    print(json.dumps(dict(platform=platform.system(), python=platform.python_version(),
                          result=result, process_memory=process_memory_report()), indent=2))
