# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Session attestations of retained replacements, not automated source verification."""
import hashlib
import json
import re
from decimal import Decimal, localcontext

MAX_CONFIRMATIONS = 2000
_TOKEN = re.compile(r'[0-9a-f]{64}')
_NUMBER = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)')


def parse_confirmations(encoded):
    if len(encoded) > MAX_CONFIRMATIONS * 68 + 2:
        raise ValueError('Too many review confirmations.')
    values = json.loads(encoded)
    if (not isinstance(values, list) or len(values) > MAX_CONFIRMATIONS
            or any(not isinstance(v, str) or not _TOKEN.fullmatch(v) for v in values)):
        raise ValueError('Invalid review confirmations.')
    return set(values)


def decisions(data, name, rows, records, details, confirmed, sheet_index=None):
    """Bind an attestation to exact imported bytes, worksheet, source position, column, rule and value."""
    digest = hashlib.sha256(data).hexdigest()
    fmt = name.rsplit('.', 1)[-1].lower()
    output = []
    for row, record in zip(rows, records):
        cells = {}
        for col in record['filled']:
            identity = [digest, fmt, record['source_record'], col, details[col]['method'], row[col]]
            if fmt == 'xlsx':
                identity.append(0 if sheet_index is None else sheet_index)
            token = hashlib.sha256(json.dumps(identity, ensure_ascii=True, separators=(',', ':')).encode()).hexdigest()
            cells[str(col)] = dict(token=token, confirmed=token in confirmed)
        output.append(cells)
    return output


def pending(record, cells):
    return bool(record['missing'] or any(not c['confirmed'] for c in cells.values()))


def verification_summary(rows, records, cells, measure):
    confirmed = sum(c['confirmed'] for row in cells for c in row.values())
    unconfirmed = sum(not c['confirmed'] for row in cells for c in row.values())
    ready = sum(not pending(record, cell) for record, cell in zip(records, cells))
    result = dict(confirmed=confirmed, unconfirmed=unconfirmed, pending_rows=len(rows)-ready,
                  cleared_rows=ready, max_confirmations=MAX_CONFIRMATIONS, measure=None)
    if measure is not None:
        counts = dict(observed=0, confirmed=0, unconfirmed=0, missing=0, invalid=0)
        total = Decimal(0)
        # Bounds prevent pathological precision and keep arithmetic exact for supported input.
        with localcontext() as ctx:
            ctx.prec = 80
            for row, cell in zip(rows, cells):
                value = row[measure].strip()
                decision = cell.get(str(measure))
                if not value:
                    counts['missing'] += 1
                elif decision and not decision['confirmed']:
                    counts['unconfirmed'] += 1
                elif len(value) > 32 or not _NUMBER.fullmatch(value):
                    counts['invalid'] += 1
                else:
                    counts['confirmed' if decision else 'observed'] += 1
                    total += Decimal(value)
        result['measure'] = dict(column=measure, total=format(total, 'f'), **counts)
    return result
