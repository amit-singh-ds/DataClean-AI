# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Bounded one-dimensional isolation forest and descriptive analytics."""
import math
import random
from statistics import correlation, StatisticsError

SAMPLE = 128
TREES = 32
LIMIT = 0.65


def correction(n):
    return 2 * (sum(1 / k for k in range(1, n)) - (n-1)/n) if n > 1 else 0


def grow(sample, depth, limit, rng):
    low, high = min(sample), max(sample)
    if depth >= limit or high == low:
        return depth + correction(len(sample))
    cut = rng.uniform(low, high)
    if cut >= high:
        cut = low
    left = [x for x in sample if x <= cut]
    right = [x for x in sample if x > cut]
    return (cut, grow(left, depth+1, limit, rng), grow(right, depth+1, limit, rng))


def isolation(values):
    """Fit with a repeatable local seed and score the observed training distribution."""
    if len(values) < 8 or min(values) == max(values):
        return []
    rng = random.Random(42)
    size = min(SAMPLE, len(values))
    limit = math.ceil(math.log2(size))
    trees = [grow(rng.sample(values, size), 0, limit, rng) for _ in range(TREES)]
    normalizer = TREES * correction(size)
    cache = {}
    for x in set(values):
        length = 0
        for node in trees:
            while isinstance(node, tuple):
                node = node[1 if x <= node[0] else 2]
            length += node
        cache[x] = 2 ** (-length / normalizer)
    return [cache[x] for x in values]


def inspect_columns(work, numeric, selected):
    if not numeric:
        return None
    idx = selected if selected in numeric else numeric[0]
    observed = [(j+1, float(r[idx])) for j,r in enumerate(work) if r[idx].strip()]
    values = [x for _,x in observed]
    scores = isolation(values)
    flagged = sorted(((score, row, value) for score,(row,value) in zip(scores,observed)
                      if score >= LIMIT), reverse=True)
    lo, hi = min(values), max(values)
    bins = min(10, math.ceil(math.sqrt(len(values)))) if hi > lo else 1
    counts = [0]*bins
    for x in values:
        counts[min(bins-1, int((x-lo)/(hi-lo)*bins)) if hi>lo else 0] += 1
    pairs = []
    for other in numeric:
        if other == idx:
            continue
        xy = [(float(r[idx]),float(r[other])) for r in work if r[idx].strip() and r[other].strip()]
        try:
            coeff = round(correlation(*zip(*xy)), 4) if len(xy)>=3 else None
        except StatisticsError:
            coeff = None
        pairs.append(dict(index=other, n=len(xy), r=coeff))
    return dict(index=idx, numeric=numeric, count=len(values), low=lo, high=hi,
                counts=counts, pairs=pairs, trained=bool(scores), flagged=len(flagged),
                examples=[dict(row=row, value=x, score=round(s,4)) for s,row,x in flagged[:5]])
