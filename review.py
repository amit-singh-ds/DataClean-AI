# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Trace retained records to imported records; no automated source verification."""


def record_review(original, cleaned, source):
    """Compare retained cells to their original data records (1-based)."""
    return [
        dict(source_record=record,
             filled=[i for i,(old,new) in enumerate(zip(original[record-1],row))
                     if not old.strip() and new.strip()],
             missing=[i for i,v in enumerate(row) if not v.strip()])
        for row, record in zip(cleaned, source)
    ]


def summarize_review(records, width, fill_operations):
    filled_cells = sum(len(r['filled']) for r in records)
    columns = [0] * width
    for record in records:
        for col in record['filled']:
            columns[col] += 1
    return dict(filled_cells=filled_cells,
                filled_rows=sum(bool(r['filled']) for r in records),
                missing_cells=sum(len(r['missing']) for r in records),
                missing_rows=sum(bool(r['missing']) for r in records),
                review_rows=sum(bool(r['filled'] or r['missing']) for r in records),
                excluded_fills=fill_operations-filled_cells,
                filled_by_column=columns)


def review_rows(header, cleaned, details, records, attestations=None):
    """Yield one audit row per retained replacement or remaining blank."""
    for position, (row, record) in enumerate(zip(cleaned, records), start=1):
        for col in sorted(record['filled'] + record['missing']):
            filled = col in record['filled']
            checked = attestations is not None and attestations[position-1].get(str(col), {}).get('confirmed', False)
            yield [str(position), str(record['source_record']), str(col+1), header[col],
                   ('filled_user_confirmed' if checked else 'filled_unverified') if filled else 'missing',
                   details[col]['method'], row[col] if filled else '']
