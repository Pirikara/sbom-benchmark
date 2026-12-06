#!/usr/bin/env python3
"""Validate finite interaction data coverage; never generate or scan inputs."""
import itertools
import json
from pathlib import Path
import re


def measure(axes, rows):
    if not isinstance(axes, dict) or not 2 <= len(axes) <= 8:
        raise ValueError('expected two to eight named axes')
    for name, values in axes.items():
        if not re.fullmatch('[a-z][a-z0-9_]*', name) or not isinstance(values, list) or not 2 <= len(values) <= 8:
            raise ValueError('invalid interaction axis')
        if any(not isinstance(v, str) or not v for v in values) or len(set(values)) != len(values):
            raise ValueError('invalid or duplicate axis value')
    names = list(axes)
    expected = set(itertools.product(*axes.values()))
    actual = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != set(axes):
            raise ValueError('factor row has different axes')
        assignment = tuple(row[n] for n in names)
        if assignment not in expected:
            raise ValueError('factor row has an invalid value')
        if assignment in actual:
            raise ValueError('duplicate full assignment')
        actual.add(assignment)
    if actual != expected:
        raise ValueError(f'missing {len(expected - actual)} full assignments')
    strengths = {}
    for strength in range(2, len(names)+1):
        total = 0
        for indices in itertools.combinations(range(len(names)), strength):
            total += len({tuple(row[i] for i in indices) for row in expected})
        strengths[str(strength)] = {'covered': total, 'expected': total}
    return {'assignments': len(actual), 'strengths': strengths}


def validate(root):
    model = json.loads((root/'interaction-models.json').read_text())
    if (set(model) != {'schema_version', 'coverage', 'models', 'scope'} or
            model['schema_version'] != 1 or model['coverage'] != 'full-factorial' or
            not isinstance(model['scope'], str) or not model['scope']):
        raise ValueError('invalid interaction model header')
    catalog = {e['id'] for e in json.loads((root/'catalog.json').read_text())['cases']}
    result = {}
    for name, definition in model['models'].items():
        if (not re.fullmatch('[a-z][a-z0-9-]*', name) or set(definition) != {'axes', 'case_glob'} or
                definition['case_glob'] != name+'-interactions-*-contract'):
            raise ValueError('invalid interaction model definition')
        homes = sorted((root/'cases').glob(definition['case_glob']))
        if not all(home.name in catalog for home in homes):
            raise ValueError('unregistered interaction case')
        rows = [json.loads((home/'evidence/conditions.json').read_text()) for home in homes]
        result[name] = measure(definition['axes'], rows)
    if not result:
        raise ValueError('empty interaction models')
    return result


if __name__ == '__main__':
    print(json.dumps(validate(Path(__file__).resolve().parents[1]), indent=2))
