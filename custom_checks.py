# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Bounded, opt-in business constraints; never mutate cells."""
import re
from decimal import Decimal

_DECIMAL = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)')


def decimal_value(value):
    if not isinstance(value, str):
        return None
    value = value.strip()
    if len(value) > 64 or not _DECIMAL.fullmatch(value):
        return None
    return Decimal(value)


def validate_constraint(rule):
    if not isinstance(rule, dict):
        raise ValueError('Invalid custom constraint.')
    if rule.get('type') == 'range' and set(rule) == {'type', 'min', 'max'}:
        low, high = rule['min'], rule['max']
        if not isinstance(low, str) or not isinstance(high, str):
            raise ValueError('Range bounds must be decimal text.')
        a, b = decimal_value(low), decimal_value(high)
        if ((low != '' and a is None) or (high != '' and b is None)
                or (a is None and b is None) or (a is not None and b is not None and a > b)):
            raise ValueError('Enter at least one decimal bound, with minimum no greater than maximum.')
    elif rule.get('type') == 'allowed' and set(rule) == {'type', 'values'}:
        values = rule['values']
        if (not isinstance(values, list) or not 1 <= len(values) <= 20
                or any(not isinstance(v, str) or not v.strip() or len(v) > 100 or any(c in v for c in '\r\n') for v in values)
                or len(set(values)) != len(values)):
            raise ValueError('Use 1–20 distinct nonblank permitted values of up to 100 characters, one per line.')
    else:
        raise ValueError('Choose a valid custom constraint.')


def constraint_test(rule):
    """Compile once per column. Blanks are accounted for separately."""
    if rule is None:
        return lambda value: True
    if rule['type'] == 'allowed':
        allowed = frozenset(rule['values'])
        return lambda value: not value.strip() or value in allowed
    low, high = decimal_value(rule['min']), decimal_value(rule['max'])

    def passes(value):
        if not value.strip():
            return True
        number = decimal_value(value)
        return number is not None and (low is None or number >= low) and (high is None or number <= high)
    return passes
