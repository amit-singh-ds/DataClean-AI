# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Offline, row-by-row basic CSV cleaning with optional on-disk exact deduplication."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
from contextlib import closing

from spreadsheet_safety import csv_literal

MAX_INPUT_BYTES = 100 * 1024**2
MAX_OUTPUT_BYTES = 256 * 1024**2
MAX_DB_BYTES = 512 * 1024**2
MAX_ROWS = 250_000
MAX_CELLS = 5_000_000
MAX_COLUMNS = 100
MAX_FIELD_CHARS = 65_536
MAX_RECORD_CHARS = 1_048_576


class BoundedLines:
    """Limit physical and multiline logical records before csv.reader allocates them."""
    def __init__(self, stream):
        self.stream = stream
        self.count = 0

    def __iter__(self):
        return self

    def __next__(self):
        remaining = MAX_RECORD_CHARS - self.count
        line = self.stream.readline(remaining + 1)
        if not line:
            raise StopIteration
        self.count += len(line)
        if self.count > MAX_RECORD_CHARS:
            raise ValueError('CSV record exceeds the 1 Mi-character record limit.')
        return line

    def records(self):
        reader = csv.reader(self, strict=True)
        while True:
            self.count = 0
            try:
                record = next(reader)
            except StopIteration:
                return
            yield record


def write_csv_record(stream, record, stats):
    guarded = [csv_literal(value) for value in record]
    buf = io.StringIO(newline='')
    csv.writer(buf).writerow(guarded)
    raw = buf.getvalue().encode('utf-8')
    if stats['output_bytes'] + len(raw) > MAX_OUTPUT_BYTES:
        raise ValueError('CSV output exceeds 256 MiB. Use smaller inputs or shorter replacements.')
    stream.write(raw)
    stats['output_bytes'] += len(raw)
    stats['formula_guarded_cells'] += sum(a != b for a, b in zip(record, guarded))


def make_index(path):
    connection = sqlite3.connect(path)
    try:
        # This temporary exact-row index is disposable. Bound cache and disk usage.
        connection.execute('PRAGMA journal_mode=OFF')
        connection.execute('PRAGMA synchronous=OFF')
        connection.execute('PRAGMA cache_size=-4096')
        connection.execute('PRAGMA temp_store=FILE')
        page_size = connection.execute('PRAGMA page_size').fetchone()[0]
        connection.execute(f'PRAGMA max_page_count={MAX_DB_BYTES // page_size}')
        connection.execute('CREATE TABLE seen (row BLOB PRIMARY KEY) WITHOUT ROWID')
        return connection
    except BaseException:
        connection.close()
        raise


def process_rows(source, destination, index, trim, dedup, mode, fill):
    stats = dict(input_rows=0, output_rows=0, columns=0, input_missing_cells=0,
                 output_missing_cells=0, trim_operations=0, fill_operations=0,
                 incomplete_rows_removed=0, duplicates_removed=0,
                 formula_guarded_cells=0, output_bytes=3)
    previous_limit = csv.field_size_limit(MAX_FIELD_CHARS)
    try:
        with source.open('r', encoding='utf-8-sig', newline='') as incoming, destination.open('wb') as outgoing:
            # Check the opened file, not only its path.
            original_size = os.fstat(incoming.fileno()).st_size
            if original_size > MAX_INPUT_BYTES:
                raise ValueError('Choose a CSV up to 100 MiB.')
            records = BoundedLines(incoming).records()
            raw_header = next(records, [])
            header = [value.strip() for value in raw_header]
            width = len(header)
            if not 1 <= width <= MAX_COLUMNS or not all(header) or len(set(header)) != width:
                raise ValueError('Use 1–100 unique, nonempty column names.')
            if any(len(value) > 256 for value in header):
                raise ValueError('Column names must contain at most 256 characters.')
            stats['columns'] = width
            outgoing.write(b'\xef\xbb\xbf')
            write_csv_record(outgoing, header, stats)
            for raw in records:
                if not raw:
                    continue
                stats['input_rows'] += 1
                number = stats['input_rows']
                if number > MAX_ROWS or number * width > MAX_CELLS:
                    raise ValueError('Large CSV limit: 250,000 rows and 5,000,000 cells.')
                if len(raw) != width:
                    raise ValueError(f'Imported record {number} needs {width} fields.')
                blanks = [not value.strip() for value in raw]
                stats['input_missing_cells'] += sum(blanks)
                row = [value.strip() for value in raw] if trim else raw
                stats['trim_operations'] += sum(a != b for a, b in zip(raw, row))
                if mode == 'drop' and any(blanks):
                    stats['incomplete_rows_removed'] += 1
                    continue
                if mode == 'fill':
                    for i, blank in enumerate(blanks):
                        if blank:
                            row[i] = fill
                            stats['fill_operations'] += 1
                if dedup:
                    # Encode the complete row without a hash or delimiter ambiguity.
                    key = json.dumps(row, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
                    inserted = index.execute('INSERT OR IGNORE INTO seen(row) VALUES (?)', (key,)).rowcount
                    if not inserted:
                        stats['duplicates_removed'] += 1
                        continue
                write_csv_record(outgoing, row, stats)
                stats['output_rows'] += 1
                stats['output_missing_cells'] += sum(not value.strip() for value in row)
                if dedup and number % 1000 == 0:
                    index.commit()
            if not stats['input_rows']:
                raise ValueError('Include at least one data row.')
            if os.fstat(incoming.fileno()).st_size != original_size:
                raise ValueError('Input size changed while cleaning. Close the source file and try again.')
            if dedup:
                index.commit()
    finally:
        csv.field_size_limit(previous_limit)
    return stats


def publish_file(temp, target):
    """Do not overwrite existing files; use an atomic hard link where supported."""
    try:
        os.link(temp, target)
        return
    except FileExistsError:
        raise
    except OSError:
        # Filesystems without hard links: exclusively create and copy in chunks.
        created = False
        try:
            with target.open('xb') as result:
                created = True
                with temp.open('rb') as source:
                    shutil.copyfileobj(source, result, length=1024 * 1024)
        except BaseException:
            if created:
                target.unlink(missing_ok=True)
            raise


def clean_csv(source, output, *, trim=True, dedup=True, mode='keep', fill='Unknown'):
    source, output = Path(source), Path(output)
    report = output.with_suffix('.report.json')
    if source.suffix.lower() != '.csv' or output.suffix.lower() != '.csv':
        raise ValueError('Large-file mode accepts and exports CSV only.')
    if not source.is_file():
        raise ValueError('Input CSV does not exist.')
    if source.stat().st_size > MAX_INPUT_BYTES:
        raise ValueError('Choose a CSV up to 100 MiB.')
    if not output.parent.is_dir():
        raise ValueError('Output folder does not exist.')
    if os.path.lexists(output) or os.path.lexists(report):
        raise ValueError('Output CSV or report already exists. Choose a different output filename.')
    if mode not in ('keep', 'drop', 'fill') or (mode == 'fill' and (not fill.strip() or len(fill.strip()) > 100)):
        raise ValueError('Choose keep, drop or fill with a nonempty replacement of up to 100 characters.')
    fill = fill.strip()
    published = []
    with tempfile.TemporaryDirectory(prefix='.dataclean-', dir=output.parent) as directory:
        temp = Path(directory)
        csv_path = temp / 'cleaned.csv'
        try:
            if dedup:
                with closing(make_index(temp / 'rows.sqlite3')) as index:
                    stats = process_rows(source, csv_path, index, trim, dedup, mode, fill)
            else:
                stats = process_rows(source, csv_path, None, trim, dedup, mode, fill)
        except (UnicodeError, csv.Error) as exc:
            raise ValueError('Use a valid UTF-8 comma-separated CSV with bounded fields.') from exc
        except sqlite3.Error as exc:
            raise ValueError('Temporary deduplication index failed or exceeded its disk limit. Free disk space or split the input.') from exc
        stats['rules'] = dict(trim=trim, deduplicate=dedup, missing=mode)
        stats['note'] = ('Basic streaming cleaning only. Trim/fill counts include operations on rows later removed. '
                         'Duplicates are counted after selected cleaning rules. Replacements are not source-verified. '
                         'Formula-like output cells, including headers, have an apostrophe guard.')
        report_path = temp / 'summary.json'
        report_path.write_text(json.dumps(stats, indent=2) + '\n', encoding='utf-8')
        try:
            for item, destination in [(csv_path, output), (report_path, report)]:
                publish_file(item, destination)
                published.append(destination)
        except BaseException:
            for destination in published:
                destination.unlink(missing_ok=True)
            raise
    return stats


def interactive():
    print('DataClean AI | Large CSV mode (offline, up to 100 MiB)')
    print('Basic cleaning only: trim, exact duplicate removal, missing values. No dashboard or Excel/PDF output.')
    source = Path(input('Drag your CSV here or enter its full path: ').strip().strip('"'))
    default = source.with_name(source.stem + '-cleaned.csv')
    output = input(f'Output CSV [{default}]: ').strip().strip('"')
    mode = input('Missing values [keep / drop / fill] (keep): ').strip().lower() or 'keep'
    fill = input('Replacement value: ') if mode == 'fill' else 'Unknown'
    result = clean_csv(source, Path(output) if output else default, mode=mode, fill=fill)
    print(json.dumps(result, indent=2))
    print('Saved CSV and .report.json next to the selected output path.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', nargs='?', help='Input UTF-8 CSV path')
    parser.add_argument('output', nargs='?', help='New output CSV path (never overwritten)')
    parser.add_argument('--interactive', action='store_true', help='Prompt for paths and missing-value strategy')
    parser.add_argument('--keep-whitespace', action='store_true')
    parser.add_argument('--keep-duplicates', action='store_true')
    parser.add_argument('--missing', choices=['keep', 'drop', 'fill'], default='keep')
    parser.add_argument('--fill', default='Unknown')
    args = parser.parse_args(argv)
    try:
        if args.interactive:
            interactive()
        else:
            if not args.input or not args.output:
                parser.error('input and output are required unless --interactive is used')
            result = clean_csv(args.input, args.output, trim=not args.keep_whitespace,
                               dedup=not args.keep_duplicates, mode=args.missing, fill=args.fill)
            print(json.dumps(result, indent=2))
        return 0
    except (ValueError, OSError, EOFError, KeyboardInterrupt) as exc:
        print(f'Cleaning failed: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
