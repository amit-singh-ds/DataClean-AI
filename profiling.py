# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Bounded, exact column profiling and non-destructive review guidance."""
from collections import Counter
import re


def column_profiles(rows, width, include_frequent=True):
    """Blank = whitespace-only; distinct values use exact, case-sensitive text."""
    result = []
    for i in range(width):
        counts = Counter()
        whitespace = 0
        for row in rows:
            value = row[i]
            if value.strip():
                counts[value] += 1
                whitespace += value != value.strip()
        present = sum(counts.values())
        distinct = len(counts)
        missing = len(rows) - present
        result.append(dict(present=present, missing=missing, distinct=distinct,
                           unique=sum(n == 1 for n in counts.values()),
                           completeness=round(100 * present / len(rows), 1) if rows else None,
                           whitespace=whitespace,
                           frequent=[dict(value=v[:100], truncated=len(v)>100, count=n)
                                     for v,n in counts.most_common(5)] if include_frequent else []))
    return result


def recommendations(after, candidates, header=None, validation=None):
    """Suggest review actions, never apply changes or infer factual accuracy."""
    result = []
    for i, cleaned in enumerate(after):
        if not cleaned['present'] and not cleaned['missing']:
            continue
        if validation is not None:
            checked = validation[i]
            if checked['invalid']:
                result.append(dict(index=i, title='Format check failed',
                                   reason='Review nonblank values against the selected format. No invalid value is automatically deleted.', priority='high'))
            if checked['duplicate_members']:
                result.append(dict(index=i, title='Repeated configured key',
                                   reason='Review all repeated key members, including differing rows. Do not delete valid transactions automatically.', priority='high'))
            elif header is not None and not checked['unique'] and cleaned['present'] > cleaned['unique']:
                words = re.sub(r'([a-z])([A-Z])', r'\1 \2', header[i]).lower()
                if re.search(r'(^|[^a-z0-9])(id|sku|code)($|[^a-z0-9])', words):
                    result.append(dict(index=i, title='Repeated identifier-like values',
                                       reason='If this column must uniquely identify each row, enable its unique-key check. Repeated customer or product IDs may be valid for transaction tables.', priority='review'))
        if cleaned['missing']:
            if not cleaned['present']:
                title = 'All values missing'
                reason = 'Check the source or whether this column is needed. Do not invent values.'
                priority = 'high'
            elif cleaned['completeness'] < 80:
                title = 'High missingness'
                reason = 'More than 20% is blank. Review coverage with the data owner before filling or dropping.'
                priority = 'high'
            elif i in candidates and cleaned['present'] >= 5:
                title = 'Review numeric gaps'
                reason = 'Verify missing values against the source. Consider median only for appropriate measures, not actual revenue or IDs.'
                priority = 'review'
            else:
                title = 'Review missing values'
                reason = 'Confirm the correct value or keep it blank. Do not assume the most common value is correct.'
                priority = 'review'
            result.append(dict(index=i, title=title, reason=reason, priority=priority))
        if cleaned['whitespace']:
            result.append(dict(index=i, title='Leading or trailing whitespace',
                               reason='Review whether whitespace is meaningful before enabling trimming.', priority='review'))
        if cleaned['distinct'] == 1 and cleaned['present'] >= 2:
            result.append(dict(index=i, title='Constant observed values',
                               reason='This may be a valid constant field. Check its purpose before removing it.', priority='info'))
        if cleaned['present'] >= 5 and cleaned['unique'] == cleaned['present']:
            result.append(dict(index=i, title='All observed values unique',
                               reason='This could be an identifier or a continuous measure. Verify its meaning before aggregating.', priority='info'))
    order = {'high': 0, 'review': 1, 'info': 2}
    return sorted(result, key=lambda r: order[r['priority']])
