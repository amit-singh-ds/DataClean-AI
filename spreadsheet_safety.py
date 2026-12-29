# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Shared spreadsheet formula-like text guard for CSV exports."""
import re

_PLAIN_DECIMAL = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)')
_FORMULA_PREFIX = re.compile(r'^[\s\ufeff]*[=+\-@＝＋－＠]')
_CONTROL_PREFIX = re.compile(r'^[ \ufeff]*[\t\r\n]')


def csv_literal(value):
    """Guard formula-like text while keeping plain signed decimals unchanged."""
    if (_CONTROL_PREFIX.match(value) or
            (_FORMULA_PREFIX.match(value) and not _PLAIN_DECIMAL.fullmatch(value.strip()))):
        return "'" + value
    return value
