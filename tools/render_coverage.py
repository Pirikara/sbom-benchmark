#!/usr/bin/env python3
"""Render the coverage inventory as documentation. No producers are executed."""
import argparse
from collections import Counter
import json
from pathlib import Path


def render(plan):
    requirements = [r for f in plan['families'] for r in f['requirements']] + plan['cross_cutting']
    counts = Counter(r['state'] for r in requirements)
    closed = plan['scope']['inventory_review'] == 'complete' and not any(
        r['state'] in {'gap','unassessed'} and r.get('gap_kind') != 'consumer_side'
        for r in requirements)
    dims = ['baseline','variants','negative','dependency','origin','semantics','interaction']
    lines = ['# Specification coverage matrix', '',
        'Generated from [coverage-plan.json](../coverage-plan.json). Update that data and run',
        '`python3 tools/render_coverage.py`; CI rejects stale documentation.', '',
        ('**Recorded corpus requirements are closed.** Consumer obligations remain separate.' if closed
         else '**Completion is not established.** Review the open requirements and inventory status below.'),
        'Requirement counts are audit items, not',
        'independent samples, bugs, required new fixtures, or a statistical coverage percentage.', '',
        'States: **asserted** = an existing expectation checks the named claim; **gap** =',
        'applicable but a case, assertion, metric or consumer check is missing;',
        '**not_applicable** = unavailable from the named input, with a stated reason;',
        '**unassessed** = applicability or the revision envelope still needs review.',
        'Asserted never means that a producer passed or that all features of a format are covered.', '',
        '| State | Requirements |', '| --- | ---: |']
    lines += ['| '+state+' | '+str(counts[state])+' |' for state in ['asserted','gap','not_applicable','unassessed']]
    lines += ['', 'Inventory review: **'+plan['scope']['inventory_review']+'**.', '',
        '## Input families', '',
        'These are families, not a count of fully covered versions, protocols or layouts.',
        'The seven observed-image inventories are outside this authored-pattern matrix.', '',
        '| Family | Basic | Variants | Negative | Edges | Positive origins | Semantics | Interaction |',
        '| --- | --- | --- | --- | --- | --- | --- | --- |']
    for family in plan['families']:
        bydim = {r['dimension']: r['state'] for r in family['requirements']}
        lines.append('| ['+family['id']+'](#'+family['id']+') | '+' | '.join(bydim[d] for d in dims)+' |')
    for family in plan['families']:
        lines += ['', '## '+family['id'], '',
            'Specification references: '+', '.join('[reference '+str(i+1)+']('+u+')' for i,u in enumerate(family['specifications']))+'.', '']
        for row in family['requirements']:
            lines += ['- **'+row['id']+' — '+row['state']+'**: '+row['claim'].rstrip('.')+'. '+row['rationale']]
            for ref in row['assertions']:
                lines += ['  - ['+ref['case_id']+'](../cases/'+ref['case_id']+'/expected.json), population `'+ref['population_id']+'`, check `'+ref['check']+'`.']
            if 'gap_kind' in row:
                lines += ['  - Missing capability: `'+row['gap_kind']+'`.']
    lines += ['', '## Cross-cutting requirements', '']
    for row in plan['cross_cutting']:
        lines += ['- **'+row['id']+' — '+row['state']+'**: '+row['claim']+'. '+row['rationale']+' Missing capability: `'+row['gap_kind']+'`.']
    lines += ['', 'See [completion criteria](coverage-policy.md) for purpose-specific gates and',
        'the distinction between absent evidence, absent metrics and producer support.', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    target = root/'docs/coverage-matrix.md'
    content = render(json.loads((root/'coverage-plan.json').read_text()))
    if args.check:
        if not target.is_file() or target.read_text() != content:
            parser.exit(1, 'Coverage documentation is stale; run python3 tools/render_coverage.py\n')
    else:
        target.write_text(content)


if __name__ == '__main__':
    main()
