# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Value-free, current-run audit and quality issue CSV rows."""
from collections import Counter
from analysis_rules import normalized
from validation import checks_for, repeated_keys, composite_groups
from custom_checks import constraint_test

AUDIT_FIELDS = ['Imported record', 'Cleaned record', 'Column number', 'Column (label up to 120 characters)', 'Event']
ISSUE_FIELDS = ['Stage', 'Imported record', 'Stage record', 'Column number', 'Column (label up to 120 characters)', 'Issue']


def audit_rows(header, original, cleaned, source, removed, trim):
    """One event per changed retained cell or removed row; no cell values."""
    retained = {record: (position, row) for position, (record, row) in enumerate(zip(source, cleaned), 1)}
    for record, before in enumerate(original, 1):
        if record in removed:
            yield [str(record), '', '', '', removed[record]]
            continue
        position, after = retained[record]
        for col, (old, new) in enumerate(zip(before, after)):
            if old == new:
                continue
            intermediate = old.strip() if trim else old
            events = []
            if old != intermediate:
                events.append('trimmed')
            if new != intermediate:
                events.append('filled' if not old.strip() and new.strip() else 'normalized')
            yield [str(record), str(position), str(col+1), header[col][:120], ';'.join(events)]


def issue_rows(header, rows, source, stage, candidates, rules, composite_key):
    """All configured validation failures; multi-issue cells use one CSV row."""
    checks = checks_for(header, candidates, rules)
    tests = [constraint_test(rules.get(str(i), {}).get('constraint')) for i in range(len(header))]
    keys = repeated_keys(rows, rules)
    duplicates = Counter(map(tuple, rows))
    composite = composite_groups(rows, composite_key)
    for pos, (row, record) in enumerate(zip(rows, source), 1):
        base = [stage, str(record), str(pos)]
        row_flags = []
        if duplicates[tuple(row)] > 1:
            row_flags.append('duplicate_row_member')
        if composite_key:
            key = tuple(row[i] for i in composite_key)
            if not all(v.strip() for v in key):
                row_flags.append('composite_key_incomplete')
            elif composite[key] > 1:
                row_flags.append('composite_key_repeated')
        if row_flags:
            yield base + ['', '', ';'.join(row_flags)]
        for i, value in enumerate(row):
            flags = []
            if not value.strip():
                flags.append('missing')
            else:
                if checks[i] != 'text' and not normalized(value, checks[i])[1]:
                    flags.append('invalid_format')
                if value in keys.get(i, ()):
                    flags.append('repeated_key')
                if not tests[i](value):
                    flags.append('custom_constraint')
            if flags:
                yield base + [str(i+1), header[i][:120], ';'.join(flags)]
