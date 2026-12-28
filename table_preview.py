# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Search and inspect bounded pages without retaining dataset state on the server."""
from collections import Counter

from analysis_rules import category, normalized
from verification import pending

PAGE_SIZE = 50
FILTERS = {'all', 'missing', 'duplicate', 'invalid', 'review', 'filled', 'pending'}


def preview_page(header, rows, candidates, rules, opts, review=None, attestations=None):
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
    checks = []
    if row_filter == 'invalid':
        for i, name in enumerate(header):
            check = rules.get(str(i), {}).get('check', 'auto')
            checks.append(category(name, i in candidates) if check == 'auto' else check)
    matches = []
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
        if query and not any(query in row[j].casefold() for j in cols):
            continue
        matches.append((i, row, status, cells))
    total = len(matches)
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(page, pages)
    subset = matches[(page-1)*PAGE_SIZE:page*PAGE_SIZE]
    return dict(rows=[row for _, row, _, _ in subset], row_numbers=[i for i, _, _, _ in subset],
                review=[status for _, _, status, _ in subset], attestations=[cells for _, _, _, cells in subset],
                total=total, source_rows=len(rows), page=page, pages=pages, page_size=PAGE_SIZE)
