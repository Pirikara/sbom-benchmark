"""Summarize successful verify_native.py --details results against the catalog."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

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


def authored_cases(root):
    cases = {}
    for entry in json.loads((root/'catalog.json').read_text())['cases']:
        path = root/entry['path']
        case = json.loads(path.read_text())
        if case['category'] != 'authored-contract':
            continue
        expected = json.loads((path.parent/case['expectations']['path']).read_text())
        target = case['target']
        if 'files' in target:
            target = {**target, 'files': sorted(target['files'], key=lambda ref: ref['path'])}
        cases[case['id']] = target, expected
    return cases


def case_populations(cases):
    populations = {}
    for case_id, (_, expected) in cases.items():
        for pop in expected['populations']:
            populations[case_id, pop['id']] = pop['ecosystem'], fields(pop['metrics'])
    return populations


def inventory(root):
    return case_populations(authored_cases(root))


def checked_fields(populations, rows):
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
    return checked


def coverage(populations, rows):
    return summarize(populations, checked_fields(populations, rows))


def summarize(populations, checked):
    # Aggregate only after matching each population. A case may have several
    # populations with the same field names, even within the same ecosystem.
    groups = defaultdict(lambda: defaultdict(list))
    eligible, verified = Counter(), Counter()
    for key, (ecosystem, required) in populations.items():
        seen = checked.get(key, set())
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


def coverage_regressions(baseline_cases, cases, baseline_checked, checked):
    losses = []
    for (case_id, population), fields_before in baseline_checked.items():
        if case_id not in cases or cases[case_id] != baseline_cases[case_id]:
            continue
        lost = fields_before - checked.get((case_id, population), set())
        losses.extend((case_id, population, field) for field in lost)
    return sorted(losses)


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
    parser.add_argument('--baseline-root', type=Path, help='checkout that produced the baseline results')
    parser.add_argument('--baseline-details', type=Path, help='JSON lines from a successful baseline --details run')
    args = parser.parse_args()
    if (args.baseline_root is None) != (args.baseline_details is None):
        parser.error('--baseline-root and --baseline-details must be used together')

    cases = authored_cases(ROOT)
    populations = case_populations(cases)
    with args.details.open() as stream:
        checked = checked_fields(populations, map(json.loads, stream))
    print(*markdown(*summarize(populations, checked)), sep='\n', flush=True)

    if args.baseline_root is not None:
        baseline_cases = authored_cases(args.baseline_root)
        with args.baseline_details.open() as stream:
            baseline_checked = checked_fields(case_populations(baseline_cases), map(json.loads, stream))
        if not any(baseline_checked.values()):
            raise SystemExit('Baseline run contains no checked fields.')
        losses = coverage_regressions(baseline_cases, cases, baseline_checked, checked)
        if losses:
            print('Independent reader coverage regressed on unchanged cases.', file=sys.stderr)
            for case_id, population, field in losses:
                print(f'{case_id} / {population}: {field}', file=sys.stderr)
            raise SystemExit(1)
        print('\nPreviously checked fields retained on unchanged cases.')
