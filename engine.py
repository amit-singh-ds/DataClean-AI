# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Bounded imports and deterministic, case-sensitive table cleaning."""
import re
import csv
import io
import hashlib
import json
from zipfile import ZipFile

from openpyxl import load_workbook

MAX_TABLE_CHARS = 8 * 1024**2
MAX_HEADER_CHARS = 256
MAX_BATCH_FILES = 5
MAX_INPUT_BYTES = 5 * 1024**2


def check_text_budget(total):
    """Count logical characters, including repeated spreadsheet strings."""
    if total > MAX_TABLE_CHARS:
        raise ValueError("Table text exceeds 8 Mi characters. Split the file or keep long missing values empty.")


def open_workbook(data):
    """Apply the existing expanded-workbook limit to discovery and import."""
    with ZipFile(io.BytesIO(data)) as archive:
        if sum(item.file_size for item in archive.infolist()) > 24 * 1024**2:
            raise ValueError('Workbook expands beyond 24 MiB.')
    return load_workbook(io.BytesIO(data), read_only=True, keep_links=False)


def workbook_sheets(data):
    book = open_workbook(data)
    try:
        return [dict(name=sheet.title, state=sheet.sheet_state) for sheet in book.worksheets]
    finally:
        book.close()


def read_table(data, name, sheet_index=None):
    if name.lower().endswith('.csv'):
        if sheet_index is not None:
            raise ValueError('Worksheet selection is only available for XLSX files.')
        stream = io.StringIO(data.decode('utf-8-sig'), newline='')
        return collect(csv.reader(stream, strict=True))
    if not name.lower().endswith('.xlsx'):
        raise ValueError('Choose a CSV or XLSX file.')
    book = open_workbook(data)
    try:
        index = 0 if sheet_index is None else sheet_index
        if type(index) is not int or not 0 <= index < len(book.worksheets):
            raise ValueError('Choose an existing worksheet.')
        sheet = book.worksheets[index]
        if (sheet.max_column or 0) > 100:
            raise ValueError('Maximum 100 columns.')
        def records():
            for row in sheet.rows:
                if any(c.data_type == 'f' for c in row):
                    raise ValueError('Paste formulas as values before importing.')
                yield ['' if c.value is None else str(c.value) for c in row]
        return collect(records(), pad_xlsx=True)
    finally:
        book.close()


def collect(records, *, pad_xlsx=False):
    raw_header = next(records, [])
    total = sum(map(len, raw_header))
    check_text_budget(total)
    header = [x.strip() for x in raw_header]
    width = len(header)
    if not 1 <= width <= 100 or not all(header) or len(set(header)) != width:
        raise ValueError('Use 1–100 unique, nonempty column names.')
    if any(len(name) > MAX_HEADER_CHARS for name in header):
        raise ValueError('Column names must contain at most 256 characters.')
    rows = []
    for row in records:
        if not row:
            continue
        # Dimensionless XLSX sheets can omit trailing blank cells. Preserve
        # their positions without relaxing CSV or overwide-row validation.
        if pad_xlsx and len(row) < width:
            row = row + [''] * (width - len(row))
        if len(row) != width:
            raise ValueError(f'Record {len(rows)+2} needs {width} fields.')
        if len(rows) >= min(20000, 200000 // width):
            raise ValueError('Limit exceeded. Split into 20,000 rows or 200,000 cells.')
        total += sum(map(len, row))
        check_text_budget(total)
        rows.append(row)
    if not rows:
        raise ValueError('Include at least one data row.')
    return header, rows



def combine_tables(inputs):
    """Append bounded, schema-compatible sources in order; never guess mappings.

    inputs yields (file bytes, name) one file at a time. XLSX contributes its
    first worksheet. The manifest maps combined imported record numbers back to
    each source, while the digest binds attestations to the exact ordered batch.
    """
    header, combined, manifest, fingerprints = None, [], [], []
    total_bytes = total_chars = 0
    for data, name in inputs:
        number = len(manifest) + 1
        if number > MAX_BATCH_FILES:
            raise ValueError('Import at most 5 files at a time.')
        total_bytes += len(data)
        if total_bytes > MAX_INPUT_BYTES:
            raise ValueError('Choose files totaling no more than 5 MiB.')
        if not isinstance(name, str) or not name or len(name) > 255:
            raise ValueError(f'File {number} needs a valid name of at most 255 characters.')
        try:
            source_header, rows = read_table(data, name)
        except (ValueError, UnicodeError, csv.Error) as exc:
            raise ValueError(f'File {number} ({name}): {exc}') from exc
        except Exception as exc:
            raise ValueError(f'File {number} ({name}): Cannot read the file. Check its format and contents.') from exc
        if header is None:
            header = source_header
            total_chars = sum(map(len, header))
        if len(source_header) != len(header) or set(source_header) != set(header):
            raise ValueError(f'File {number} ({name}) has different columns. Use the same column names in every file.')
        if len(combined) + len(rows) > min(20000, 200000 // len(header)):
            raise ValueError('Combined limit exceeded. Use at most 20,000 rows and 200,000 cells across all files.')
        total_chars += sum(len(value) for row in rows for value in row)
        check_text_budget(total_chars)
        order = [source_header.index(column) for column in header]
        first = len(combined) + 1
        if source_header == header:
            combined.extend(rows)
        else:
            combined.extend([row[index] for index in order] for row in rows)
        manifest.append(dict(file=number, name=name, worksheet='First worksheet' if name.lower().endswith('.xlsx') else '',
                             rows=len(rows), first=first, last=len(combined)))
        fingerprints.append([name, hashlib.sha256(data).hexdigest()])
    if len(manifest) < 2:
        raise ValueError('Select at least two files to consolidate.')
    identity = json.dumps(fingerprints, ensure_ascii=True, separators=(',', ':')).encode('utf-8')
    return header, combined, manifest, identity

def profile(rows, width):
    missing = [sum(not r[i].strip() for r in rows) for i in range(width)]
    duplicates = len(rows) - len(set(map(tuple, rows)))
    score = 100 * (1 - sum(missing)/(width*len(rows))) * (1 - duplicates/len(rows)) if rows else None
    return dict(rows=len(rows), missing=sum(missing), columns=missing,
                duplicates=duplicates, score=round(score, 1) if rows else None)


def clean(rows, trim=True, dedup=True, mode='keep', fill='Unknown', measure=None, return_source=False):
    if mode not in ('keep', 'fill', 'drop') or (mode == 'fill' and not fill.strip()):
        raise ValueError('Choose a valid missing value strategy and replacement.')
    output, seen, source = [], set(), []
    changes = dict(trimmed=0, filled=0, incomplete=0, repeated=0)
    for record, original in enumerate(rows, start=1):
        row = [x.strip() if trim else x for x in original]
        changes['trimmed'] += sum(a != b for a, b in zip(row, original))
        if mode == 'drop' and any(not x.strip() for x in row):
            changes['incomplete'] += 1
            continue
        if mode == 'fill':
            for i, value in enumerate(row):
                if not value.strip() and i != measure:
                    row[i] = fill.strip()
                    changes['filled'] += 1
        if dedup:
            key = tuple(row)
            if key in seen:
                changes['repeated'] += 1
                continue
            seen.add(key)
        output.append(row)
        if return_source:
            source.append(record)
    return (output, changes, source) if return_source else (output, changes)


def measures(header, rows):
    """Conservative candidates for optional numeric Excel export."""
    result = []
    for index, name in enumerate(header):
        if re.search(r'(^|[^a-z])(id|zip|pin|code|phone|mobile|sku|year)($|[^a-z])', name.lower()):
            continue
        values = [r[index].strip() for r in rows if r[index].strip()]
        if values and all(len(v) <= 16 and sum(c.isdigit() for c in v) <= 15
                          and re.fullmatch(r'-?(0|[1-9][0-9]*)(\.[0-9]+)?', v) for v in values):
            result.append(index)
    return result

