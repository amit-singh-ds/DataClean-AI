# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Non-destructive, bounded syntax and single-column key validation."""
from collections import Counter

from analysis_rules import category, normalized
from custom_checks import constraint_test


def checks_for(header, candidates, rules):
    checks = []
    for i, name in enumerate(header):
        check = rules.get(str(i), {}).get('check', 'auto')
        checks.append(category(name, i in candidates) if check == 'auto' else check)
    return checks


def repeated_keys(rows, rules, column=''):
    """Exact, case-sensitive nonblank keys; no implicit trim or row removal."""
    result = {}
    for key, rule in rules.items():
        if rule.get('unique', False) and (not column or key == column):
            i = int(key)
            counts = Counter(row[i] for row in rows if row[i].strip())
            result[i] = {value for value, n in counts.items() if n > 1}
    return result


def validation_columns(header, rows, candidates, rules):
    checks = checks_for(header, candidates, rules)
    result = []
    for i, check in enumerate(checks):
        require_unique = rules.get(str(i), {}).get('unique', False)
        groups = Counter(row[i] for row in rows if row[i].strip()) if require_unique else {}
        constraint = rules.get(str(i), {}).get('constraint')
        passes = constraint_test(constraint)
        missing = invalid = duplicate = flagged = custom_invalid = 0
        for row in rows:
            value = row[i]
            if not value.strip():
                missing += 1
                continue
            bad = not normalized(value, check)[1] if check != 'text' else False
            repeated = require_unique and groups[value] > 1
            invalid += bad
            duplicate += repeated
            custom_bad = not passes(value)
            custom_invalid += custom_bad
            flagged += bad or repeated or custom_bad
        passing = len(rows) - missing - flagged
        result.append(dict(check=check, unique=bool(require_unique),
                           missing=missing, invalid=invalid, duplicate_members=duplicate,
                           custom_invalid=custom_invalid, constraint=constraint['type'] if constraint else None,
                           duplicate_groups=sum(n > 1 for n in groups.values()),
                           flagged=flagged, passing=passing,
                           score=round(100 * passing / len(rows), 1) if rows else None))
    return result


def composite_groups(rows, columns):
    """Return nonblank exact tuples; incomplete keys never form duplicate groups."""
    if not columns:
        return {}
    counts = Counter()
    for row in rows:
        key = tuple(row[i] for i in columns)
        if all(value.strip() for value in key):
            counts[key] += 1
    return counts


def composite_summary(rows, columns):
    if not columns:
        return None
    groups = composite_groups(rows, columns)
    complete = sum(groups.values())
    duplicates = sum(n for n in groups.values() if n > 1)
    return dict(complete=complete, incomplete=len(rows)-complete,
                duplicate_members=duplicates, duplicate_groups=sum(n > 1 for n in groups.values()),
                passing=complete-duplicates,
                score=round(100*(complete-duplicates)/len(rows), 1) if rows else None)

