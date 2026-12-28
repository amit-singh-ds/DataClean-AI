# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Portable, explicitly saved cleaning checkpoints; no dataset rows or attestations."""
import json
from datetime import datetime
from recipes import validate_recipe, MAX_RECIPE_BYTES

MAX_WORKFLOW_BYTES = 256 * 1024
MAX_CHECKPOINTS = 10


def parse_workflow(encoded, header, candidates):
    if len(encoded.encode('utf-8')) > MAX_WORKFLOW_BYTES:
        raise ValueError('Workflow exceeds 256 KiB.')
    try:
        obj = json.loads(encoded)
    except (ValueError, RecursionError):
        raise ValueError('Invalid JSON workflow.') from None
    if not isinstance(obj, dict) or set(obj) != {'version', 'header', 'checkpoints'}:
        raise ValueError('Invalid workflow structure.')
    if type(obj['version']) is not int or obj['version'] != 1:
        raise ValueError('Unsupported workflow version.')
    if obj['header'] != header:
        raise ValueError('Workflow columns must match the current file in name and order.')
    checkpoints = obj['checkpoints']
    if not isinstance(checkpoints, list) or not 1 <= len(checkpoints) <= MAX_CHECKPOINTS:
        raise ValueError('Workflow must contain 1 to 10 checkpoints.')
    seen = set()
    for item in checkpoints:
        if not isinstance(item, dict) or set(item) != {'name', 'saved_at', 'settings'}:
            raise ValueError('Invalid checkpoint structure.')
        name, saved = item['name'], item['saved_at']
        if (not isinstance(name, str) or not 1 <= len(name) <= 80 or name != name.strip()
                or not name.isprintable() or name.casefold() in seen):
            raise ValueError('Choose distinct printable checkpoint names of 1 to 80 characters.')
        seen.add(name.casefold())
        if not isinstance(saved, str) or len(saved) > 40:
            raise ValueError('Invalid checkpoint timestamp.')
        try:
            ts = datetime.fromisoformat(saved)
            if ts.tzinfo is None:
                raise ValueError()
        except ValueError:
            raise ValueError('Invalid checkpoint timestamp.') from None
        recipe = dict(version=1, header=header, settings=item['settings'])
        validate_recipe(recipe, header, candidates)
        if len(json.dumps(recipe, ensure_ascii=False).encode('utf-8')) > MAX_RECIPE_BYTES:
            raise ValueError('Checkpoint recipe exceeds 64 KiB.')
    return obj
