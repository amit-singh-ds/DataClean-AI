# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Local column rules. Derived statistics use observed values before imputation."""
import json
import re
from collections import Counter
from datetime import datetime
from decimal import Decimal
from statistics import mean, median, quantiles
from engine import clean, check_text_budget
from insights import inspect_columns


def category(name, numeric):
    key = name.lower().replace('-', '')
    if 'email' in key:
        return 'email'
    if any(word in key for word in ('phone', 'mobile', 'telephone')):
        return 'phone'
    if re.search(r'(^|[^a-z])(date|dob)($|[^a-z])', key):
        return 'date'
    return 'number' if numeric else 'text'


def normalized(value, check):
    text = value.strip()
    if not text:
        return value, True
    if check == 'number':
        return value, bool(re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)', text))
    if check == 'integer':
        return value, bool(re.fullmatch(r'[+-]?[0-9]+', text))
    if check == 'nonnegative':
        valid = re.fullmatch(r'\+?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)', text)
        return value, bool(valid)
    if check == 'boolean':
        return value, text.casefold() in ('true', 'false', 'yes', 'no', '1', '0')
    if check == 'email':
        valid = re.fullmatch(r'[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+', text)
        return value, bool(valid)
    if check == 'phone':
        digits = re.sub(r'[ ()\-.]', '', text)
        return value, bool(re.fullmatch(r'\+?[0-9]{7,15}', digits))
    if check in ('date','dmy','mdy'):
        formats = ['%Y-%m-%d', '%Y-%m-%d 00:00:00']
        if check != 'date':
            formats.append('%d-%m-%Y' if check == 'dmy' else '%m-%d-%Y')
        for fmt in formats:
            try:
                return datetime.strptime(text.replace('/', '-').replace('.', '-'), fmt).date().isoformat(), True
            except ValueError:
                pass
        return value, False
    return value, True


def analyze(header, rows, candidates, trim, dedup, mode, fill, measure, encoded, selected=None, include_insights=True, include_source=False, removed=None):
    rules = json.loads(encoded)
    if not isinstance(rules, dict) or len(rules) > len(header):
        raise ValueError('Invalid column rules.')
    if mode not in ('keep','fill','drop') or (mode == 'fill' and not fill.strip()):
        raise ValueError('Enter a replacement value.')
    work, changes, source = clean(rows, trim, dedup, return_source=True)
    if removed is not None:
        retained_sources = set(source)
        removed.update((i, 'initial_duplicate') for i in range(1, len(rows)+1) if i not in retained_sources)
    observed_rows = work.copy()
    work = [row.copy() for row in work]
    total_chars = sum(map(len, header)) + sum(sum(map(len, row)) for row in work)
    check_text_budget(total_chars)
    details = []
    drop = set()
    for i, name in enumerate(header):
        opts = rules.get(str(i), {})
        if not isinstance(opts, dict):
            raise ValueError('Invalid column settings.')
        kind = category(name, i in candidates)
        check = opts.get('check', 'auto')
        if check == 'auto':
            check = kind
        method = opts.get('method', 'default')
        if method == 'default':
            method = 'keep' if i == measure and mode == 'fill' else mode
        if check not in ('email','phone','text','date','dmy','mdy','number','integer','nonnegative','boolean'):
            raise ValueError('Choose a valid format.')
        if method not in ('mean','median','mode','keep','drop','fill'):
            raise ValueError('Choose a valid missing value rule.')
        if method in ('mean','median') and i not in candidates:
            raise ValueError('Mean and median require a numeric column.')
        invalid, blanks, values, converted = [], [], [], 0
        for j, row in enumerate(work):
            old = row[i]
            if not old.strip():
                blanks.append(j)
                continue
            value, valid = normalized(old, check)
            if not valid:
                invalid.append(j+1)
            converted += int(value != old)
            total_chars += len(value) - len(old)
            row[i] = value
            values.append(value)
        check_text_budget(total_chars)
        numeric = i in candidates and check in ('number','text','integer','nonnegative')
        stats, extremes = {}, []
        if numeric:
            nums = list(map(Decimal, values))
            stats = dict(min=str(min(nums)), max=str(max(nums)),
                         mean=format(round(mean(nums),4),'f').rstrip('0').rstrip('.'),
                         median=str(median(nums)))
            if len(nums) >= 4:
                low, _, high = quantiles(nums, n=4, method='inclusive')
                margin = (high-low)*Decimal('1.5')
                extremes = [j+1 for j,r in enumerate(work) if r[i].strip()
                            and not low-margin <= Decimal(r[i]) <= high+margin]
        replacement = None
        note = ''
        if blanks:
            if method == 'drop':
                drop.update(blanks)
            elif method == 'fill':
                replacement = fill.strip()
            elif method in ('mean','median'):
                if not numeric:
                    raise ValueError('Select Auto or Text for numeric calculations.')
                replacement = stats[method]
            elif method == 'mode':
                counts = Counter(values).most_common(2)
                if counts and (len(counts)==1 or counts[0][1]>counts[1][1]):
                    replacement = counts[0][0]
                else:
                    note = 'No unique mode. Blanks kept.'
        if replacement is not None:
            total_chars += len(replacement) * len(blanks) - sum(len(work[j][i]) for j in blanks)
            check_text_budget(total_chars)
            for j in blanks:
                work[j][i] = replacement
            changes['filled'] += len(blanks)
        details.append(dict(kind=check, method=method, invalid=len(invalid), outliers=len(extremes),
                            examples=sorted(set(invalid+extremes))[:8], stats=stats,
                            converted=converted, observed=len(values), note=note,
                            filled=len(blanks) if replacement is not None else 0))
    if removed is not None:
        removed.update((source[j], 'missing_value_rule') for j in drop)
    retained = [j for j in range(len(work)) if j not in drop]
    output = [work[j] for j in retained]
    source = [source[j] for j in retained]
    changes['incomplete'] = len(drop)
    if dedup:
        output, final, final_positions = clean(output, False, True, return_source=True)
        if removed is not None:
            keep_positions = set(final_positions)
            removed.update((record, 'final_duplicate') for pos, record in enumerate(source, 1)
                           if pos not in keep_positions)
        source = [source[pos-1] for pos in final_positions]
        changes['repeated'] += final['repeated']
    numeric = [i for i,d in enumerate(details) if d['stats']]
    result = (output, changes, details, inspect_columns(observed_rows, numeric, selected) if include_insights else None)
    return (*result, source) if include_source else result

