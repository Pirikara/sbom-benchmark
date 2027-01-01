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


def markdown(cases, by_field, *, baseline_totals=None, losses=()):
    def rate(count, total):
        return f'{count} ({count / total:.1%})'

    yield '## Independent reader coverage'
    yield ''
    total, some, full = cases.get('All', (0, 0, 0))
    if total:
        yield f'**{full}/{total} authored package cases fully checked ({full / total:.1%})**'
        yield ''
        yield f'{some - full} partially checked · {total - some} unchecked'
    else:
        yield 'No authored package cases in this run.'
    yield ''

    if baseline_totals is not None:
        if losses:
            yield '**PR regression check failed.**'
            yield ''
            yield f'Lost checks on unchanged cases ({len(losses)})'
            yield ''
            for case_id, population, field in losses:
                yield f'- `{case_id}` / `{population}` / `{field}`'
        else:
            yield '**PR regression check passed.**'
            yield ''
            yield 'Previously checked fields retained on unchanged cases.'
        yield ''
        base_total, _, base_full = baseline_totals
        yield f'The PR base fully checked **{base_full}/{base_total}** authored package cases.'
        yield ''

    if not total:
        return

    yield '<details>'
    yield '<summary>Coverage by ecosystem</summary>'
    yield ''
    yield '| Ecosystem | Cases | Fully checked | Partially checked | Unchecked |'
    yield '| --- | ---: | ---: | ---: | ---: |'
    for name, (total, some, full) in sorted(cases.items()):
        if name != 'All':
            yield f'| {name} | {total} | {rate(full, total)} | {some - full} | {total - some} |'
    yield ''
    yield 'Cases with multiple ecosystems count once within each applicable ecosystem.'
    yield ''
    yield '</details>'
    yield ''
    yield '<details>'
    yield '<summary>Coverage by scored field</summary>'
    yield ''
    yield '| Field | Eligible populations | Checked |'
    yield '| --- | ---: | ---: |'
    for name, (total, count) in sorted(by_field.items()):
        yield f'| `{name}` | {total} | {rate(count, total)} |'
    yield ''
    yield 'Each field counts only package populations that score it.'
    yield ''
    yield '</details>'
    yield ''
    yield 'Fully checked cases have an independent check for every scored field in each package population.'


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
    baseline_totals = None
    losses = []
    if args.baseline_root is not None:
        baseline_cases = authored_cases(args.baseline_root)
        baseline_populations = case_populations(baseline_cases)
        with args.baseline_details.open() as stream:
            baseline_checked = checked_fields(baseline_populations, map(json.loads, stream))
        if not any(baseline_checked.values()):
            raise SystemExit('Baseline run contains no checked fields.')
        baseline_summary, _ = summarize(baseline_populations, baseline_checked)
        baseline_totals = baseline_summary['All']
        losses = coverage_regressions(baseline_cases, cases, baseline_checked, checked)

    print(*markdown(*summarize(populations, checked),
                    baseline_totals=baseline_totals, losses=losses), sep='\n', flush=True)
    if losses:
        print('Independent reader coverage regressed on unchanged cases.', file=sys.stderr)
        for case_id, population, field in losses:
            print(f'{case_id} / {population}: {field}', file=sys.stderr)
        raise SystemExit(1)
