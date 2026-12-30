"""Summarize successful verify_native.py --details results against the catalog."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def fields(metrics):
    result = set(metrics)
    if result & {'coordinate_recall', 'coordinate_precision'}:
        result -= {'coordinate_recall', 'coordinate_precision'}
        result.add('coordinates')
    if 'root_dependencies' in result:
        result.remove('root_dependencies')
        result.update({'root_targets', 'root_scopes'})
    return result


def inventory(root):
    populations = {}
    for entry in json.loads((root/'catalog.json').read_text())['cases']:
        path = root/entry['path']
        case = json.loads(path.read_text())
        if case['category'] != 'authored-contract':
            continue
        expected = json.loads((path.parent/case['expectations']['path']).read_text())
        for pop in expected['populations']:
            populations[case['id'], pop['id']] = pop['ecosystem'], fields(pop['metrics'])
    return populations


def coverage(populations, rows):
    checked = defaultdict(set)
    for row in rows:
        if 'limits' in row:
            continue
        key = row['case'], row['population']
        if key not in populations:
            raise ValueError(f'unknown authored population: {key}')
        required = populations[key][1]
        # Older Bundler results checked positions without verifying full source records.
        seen = set(row['checked']) - {'source_pointers'}
        missing = fields(row['outside_reader_scope'])
        if seen & missing or (seen | missing) != required:
            raise ValueError(f'inconsistent reader fields for {key}')
        checked[key].update(seen)

    # Aggregate only after matching each population. A case may have several
    # populations with the same field names, even within the same ecosystem.
    groups = defaultdict(lambda: defaultdict(list))
    eligible, verified = Counter(), Counter()
    for key, (ecosystem, required) in populations.items():
        seen = checked[key]
        eligible.update(required)
        verified.update(seen)
        for group in ('All', ecosystem):
            groups[group][key[0]].append((bool(seen), seen == required))

    cases = {}
    for group, members in groups.items():
        any_field = sum(any(part for part, _ in states) for states in members.values())
        all_fields = sum(all(full for _, full in states) for states in members.values())
        cases[group] = len(members), any_field, all_fields
    return cases, {name: (total, verified[name]) for name, total in eligible.items()}


def markdown(cases, by_field):
    def rate(count, total):
        return f'{count} ({count / total:.1%})'

    yield '## Independent reader coverage'
    yield ''
    yield 'Authored cases with package populations, including explicit empty inventories.'
    yield 'Each case counts once overall and once in each applicable ecosystem.'
    yield 'The **All fields** column counts cases with every scored field checked across all applicable populations.'
    yield ''
    yield '| Ecosystem | Cases | Any field | All fields | Unchecked |'
    yield '| --- | ---: | ---: | ---: | ---: |'
    for name, (total, some, full) in sorted(cases.items()):
        yield f'| {name} | {total} | {rate(some, total)} | {rate(full, total)} | {total - some} |'
    yield ''
    yield 'Each field counts only populations that score it. Root targets and scopes are separate.'
    yield ''
    yield '| Field | Eligible populations | Checked |'
    yield '| --- | ---: | ---: |'
    for name, (total, count) in sorted(by_field.items()):
        yield f'| `{name}` | {total} | {rate(count, total)} |'
    yield ''
    yield 'These counts describe reader checks in this run. They do not measure producer accuracy.'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('details', type=Path, help='JSON lines from a successful --details run on this checkout')
    args = parser.parse_args()
    with args.details.open() as stream:
        report = coverage(inventory(ROOT), map(json.loads, stream))
    print(*markdown(*report), sep='\n')
