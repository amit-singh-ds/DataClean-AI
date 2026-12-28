# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Versioned cleaning settings that never embed the dataset's rows."""
import json
from custom_checks import validate_constraint

MAX_RECIPE_BYTES = 64 * 1024
METHODS = {'default', 'keep', 'mean', 'median', 'mode', 'drop', 'fill'}
CHECKS = {'auto', 'text', 'number', 'email', 'phone', 'date', 'dmy', 'mdy', 'integer', 'nonnegative', 'boolean'}


def validate_recipe(recipe, header, candidates):
    if not isinstance(recipe, dict) or set(recipe) != {'version', 'header', 'settings'}:
        raise ValueError('Invalid cleaning recipe structure.')
    if type(recipe['version']) is not int or recipe['version'] != 1:
        raise ValueError('Unsupported cleaning recipe version.')
    if recipe['header'] != header:
        raise ValueError('Recipe columns must match the current file in name and order.')
    s = recipe['settings']
    required = {'trim', 'dedup', 'mode', 'fill', 'measure', 'rules'}
    if not isinstance(s, dict) or not required <= set(s) <= required | {'composite_key'}:
        raise ValueError('Invalid cleaning recipe settings.')
    if type(s['trim']) is not bool or type(s['dedup']) is not bool:
        raise ValueError('Invalid recipe switches.')
    if not isinstance(s['mode'], str) or s['mode'] not in ('keep', 'fill', 'drop'):
        raise ValueError('Invalid recipe missing-value strategy.')
    if not isinstance(s['fill'], str) or len(s['fill']) > 100:
        raise ValueError('Recipe replacement must contain at most 100 characters.')
    if s['mode'] == 'fill' and not s['fill'].strip():
        raise ValueError('Recipe replacement cannot be blank.')
    measure = s['measure']
    if not isinstance(measure, str) or (measure != '' and measure not in {str(i) for i in candidates}):
        raise ValueError('Recipe numeric column is incompatible with this dataset.')
    rules = s['rules']
    if not isinstance(rules, dict) or len(rules) > len(header):
        raise ValueError('Invalid recipe column rules.')
    for key, rule in rules.items():
        if key not in {str(i) for i in range(len(header))} or not isinstance(rule, dict) or not set(rule) <= {'method', 'check', 'unique', 'constraint'}:
            raise ValueError('Invalid recipe column rule.')
        if 'constraint' in rule:
            validate_constraint(rule['constraint'])
        if type(rule.get('unique', False)) is not bool:
            raise ValueError('Unique-key check must be true or false.')
        method, check = rule.get('method', 'default'), rule.get('check', 'auto')
        if not isinstance(method, str) or method not in METHODS or not isinstance(check, str) or check not in CHECKS:
            raise ValueError('Invalid recipe method or format.')
        if method in ('mean', 'median') and (int(key) not in candidates or check not in ('auto', 'text', 'number')):
            raise ValueError('Recipe mean or median requires a compatible numeric column.')
        if method == 'fill' and not s['fill'].strip():
            raise ValueError('Recipe replacement cannot be blank.')
    key = s.get('composite_key', [])
    if (not isinstance(key, list) or not (len(key) == 0 or 2 <= len(key) <= 5)
            or any(type(i) is not int or not 0 <= i < len(header) for i in key)
            or len(set(key)) != len(key)):
        raise ValueError('Choose two to five distinct composite-key columns, or none.')
    return s


def parse_recipe(encoded, header, candidates):
    if len(encoded.encode('utf-8')) > MAX_RECIPE_BYTES:
        raise ValueError('Recipe exceeds 64 KiB.')
    try:
        recipe = json.loads(encoded)
    except (ValueError, RecursionError):
        raise ValueError('Invalid JSON cleaning recipe.') from None
    return validate_recipe(recipe, header, candidates)

