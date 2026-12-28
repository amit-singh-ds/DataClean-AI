# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Search and inspect bounded pages without retaining dataset state on the server."""
from collections import Counter

from analysis_rules import normalized
from validation import checks_for, repeated_keys, composite_groups
from verification import pending
from custom_checks import constraint_test

PAGE_SIZE = 50
FILTERS = {'all', 'missing', 'duplicate', 'invalid', 'review', 'filled', 'pending', 'key', 'composite', 'custom'}


def preview_page(header, rows, candidates, rules, opts, review=None, attestations=None, composite_key=()):
    """Row numbers are one-based positions in the selected before/after table."""
    query = opts.get('query', '')
    column = opts.get('column', '')
    row_filter = opts.get('filter', 'all')
    if len(query) > 200:
        raise ValueError('Search text must contain at most 200 characters.')
    if column and column not in {str(i) for i in range(len(header))}:
        raise ValueError('Choose a valid search column.')
    if row_filter not in FILTERS:
        raise ValueError('Choose a valid row filter.')
    try:
        page = int(opts.get('page', '1'))
    except ValueError:
        raise ValueError('Choose a valid page number.') from None
    if not 1 <= page <= 400:
        raise ValueError('Page must be between 1 and 400.')

    query = query.casefold()
    cols = (int(column),) if column else range(len(header))
    counts = Counter(map(tuple, rows)) if row_filter == 'duplicate' else None
    checks = checks_for(header, candidates, rules) if row_filter == 'invalid' else []
    keys = repeated_keys(rows, rules, column) if row_filter == 'key' else {}
    composite = {k for k,n in composite_groups(rows, composite_key).items() if n>1} if row_filter == 'composite' else set()
    constraints = {j: constraint_test(rules[str(j)]['constraint']) for j in cols
                   if 'constraint' in rules.get(str(j), {})} if row_filter == 'custom' else {}
    total = 0
    matches = []
    # Keep at most one page while scanning, plus a bounded final page for clamping.
    tail = []
    for i, row in enumerate(rows, start=1):
        status = review[i-1] if review is not None else dict(
            source_record=i, filled=[], missing=[j for j,v in enumerate(row) if not v.strip()])
        cells = attestations[i-1] if attestations is not None else {}
        if row_filter == 'pending' and not pending(status, cells):
            continue
        if row_filter == 'review' and not (status['filled'] or status['missing']):
            continue
        if row_filter == 'filled' and not status['filled']:
            continue
        if row_filter == 'missing' and all(v.strip() for v in row):
            continue
        if row_filter == 'duplicate' and counts[tuple(row)] < 2:
            continue
        if row_filter == 'invalid' and all(normalized(v, check)[1] for v, check in zip(row, checks)):
            continue
        key_flags = [j for j, repeated in keys.items() if row[j] in repeated]
        if row_filter == 'custom':
            key_flags = [j for j, passes in constraints.items() if not passes(row[j])]
            if not key_flags:
                continue
        if row_filter == 'key' and not key_flags:
            continue
        if row_filter == 'composite':
            if tuple(row[j] for j in composite_key) not in composite:
                continue
            key_flags = list(composite_key)
        if query and not any(query in row[j].casefold() for j in cols):
            continue
        entry = (i, row, status, cells, key_flags)
        if total % PAGE_SIZE == 0:
            tail = []
        tail.append(entry)
        if (page-1)*PAGE_SIZE <= total < page*PAGE_SIZE:
            matches.append(entry)
        total += 1
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    subset = tail if page > pages else matches
    page = min(page, pages)
    return dict(rows=[row for _, row, _, _, _ in subset], row_numbers=[i for i, _, _, _, _ in subset],
                review=[status for _, _, status, _, _ in subset], attestations=[cells for _, _, _, cells, _ in subset],
                key_flags=[flags for _, _, _, _, flags in subset],
                total=total, source_rows=len(rows), page=page, pages=pages, page_size=PAGE_SIZE)

