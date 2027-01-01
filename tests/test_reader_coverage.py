"""Exercise coverage accounting independently of the package-manager readers."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from tools import reader_coverage as report
from tools import verify_native


def row(case, population, checked, missing=()):
    return dict(case=case, population=population, checked=checked, outside_reader_scope=missing)


class ReaderCoverage(unittest.TestCase):
    def test_catalog_includes_empty_inventories_but_excludes_images_and_runtime_only_cases(self):
        inventory = report.inventory(report.ROOT)
        names = {case for case, _ in inventory}
        self.assertNotIn('node-24-arm64', names)
        self.assertNotIn('runtime-composer-platform-contract', names)
        self.assertEqual(inventory['readme-package-noise-contract', 'npm-resolved-declaration'],
                         ('npm', {'empty_inventory'}))
        self.assertEqual(inventory['npm-shrinkwrap-contract', 'fixture-records'],
                         ('npm', {'coordinates', 'declared_distribution_urls'}))

    def test_population_boundaries_and_repeated_observations(self):
        inventory = {
            ('mixed', 'a'): ('conda', {'coordinates', 'dependency_edges'}),
            ('mixed', 'b'): ('pypi', {'coordinates', 'dependency_edges'}),
            ('same', 'a'): ('pypi', {'coordinates'}),
            ('same', 'b'): ('pypi', {'coordinates'}),
            ('empty', 'a'): ('npm', {'empty_inventory'}),
            ('unread', 'a'): ('npm', {'coordinates'}),
        }
        complete = row('mixed', 'a', ['coordinates', 'dependency_edges'])
        cases, fields = report.coverage(inventory, [
            complete, complete, row('mixed', 'b', ['coordinates'], ['dependency_edges']),
            row('same', 'a', ['coordinates']), row('empty', 'a', ['empty_inventory']),
            {'reader': 'example', 'limits': {'dependency_edges': 'Out of scope'}},
        ])
        self.assertEqual(cases, {'All': (4, 3, 1), 'conda': (1, 1, 1), 'pypi': (2, 2, 0), 'npm': (2, 1, 1)})
        self.assertEqual(fields, {'coordinates': (5, 3), 'dependency_edges': (2, 1), 'empty_inventory': (1, 1)})
        lines = list(report.markdown(cases, fields))
        self.assertIn('**1/4 authored package cases fully checked (25.0%)**', lines)
        self.assertIn('| npm | 2 | 1 (50.0%) | 0 | 1 |', lines)
        self.assertIn('| pypi | 2 | 0 (0.0%) | 2 | 0 |', lines)
        self.assertIn('| `coordinates` | 5 | 3 (60.0%) |', lines)

    def test_standalone_summary_splits_partial_from_full_before_the_tables(self):
        lines = list(report.markdown(
            {'All': (8, 6, 3), 'npm': (8, 6, 3)}, {'coordinates': (8, 6)},
        ))
        self.assertEqual(lines[0], '## Independent reader coverage')
        self.assertIn('**3/8 authored package cases fully checked (37.5%)**', lines)
        split = next(i for i, line in enumerate(lines) if '3 partially checked · 2 unchecked' in line)
        details = [i for i, line in enumerate(lines) if line == '<details>']
        self.assertEqual(len(details), 2)
        self.assertLess(split, details[0])
        self.assertIn('<summary>Coverage by ecosystem</summary>', lines[details[0]:details[1]])
        self.assertIn('<summary>Coverage by scored field</summary>', lines[details[1]:])
        self.assertNotIn('PR regression check', '\n'.join(lines))

    def test_pr_regression_result_and_loss_are_visible_before_collapsed_details(self):
        cases = {'All': (8, 7, 5)}
        baseline = (8, 7, 3)
        passed = list(report.markdown(cases, {}, baseline_totals=baseline))
        self.assertLess(passed.index('**PR regression check passed.**'), passed.index('<details>'))

        # Another case improving the totals cannot hide a lost scored field.
        failed = list(report.markdown(
            cases, {}, baseline_totals=baseline,
            losses=[('example-case', 'runtime', 'dependency_edges')],
        ))
        failure = failed.index('**PR regression check failed.**')
        visible = failed[failure + 1:failed.index('<details>')]
        self.assertTrue(any(line.startswith('- ') and all(term in line for term in (
            '`example-case`', '`runtime`', '`dependency_edges`',
        )) for line in visible), visible)

    def test_target_only_and_pointer_only_checks_do_not_complete_a_population(self):
        required = report.fields(['coordinate_recall', 'coordinate_precision', 'root_dependencies', 'source_records'])
        inventory = {('case', 'p'): ('gem', required)}
        partial = row('case', 'p', ['coordinates', 'root_targets', 'source_pointers'],
                      ['root_scopes', 'source_records'])
        cases, fields = report.coverage(inventory, [partial])
        self.assertEqual(cases['All'], (1, 1, 0))
        self.assertEqual(fields, {'coordinates': (1, 1), 'root_targets': (1, 1),
                                  'root_scopes': (1, 0), 'source_records': (1, 0)})
        other = row('case', 'p', ['coordinates', 'source_records'], ['root_dependencies'])
        cases, fields = report.coverage(inventory, [partial, other])
        self.assertEqual(fields['source_records'], (1, 1))
        self.assertEqual(cases['All'], (1, 1, 0))

    def test_poetry_lock_and_manifest_checks_cover_the_same_population(self):
        case = 'poetry-interactions-02-contract'
        result = next(r for r in verify_native.verify_poetry() if r['case'] == case)
        key = case, result['population']
        inventory = {key: report.inventory(report.ROOT)[key]}
        cases, fields = report.coverage(inventory, [result])
        self.assertEqual(cases['All'], (1, 1, 1))
        self.assertEqual(fields, {'coordinates': (1, 1), 'dependency_edges': (1, 1),
                                  'declared_origins': (1, 1), 'source_records': (1, 1),
                                  'root_targets': (1, 1), 'root_scopes': (1, 1)})

    def test_unknown_population_or_inconsistent_scope_fails(self):
        inventory = {('case', 'p'): ('npm', {'coordinates', 'dependency_edges'})}
        for bad in [row('other', 'p', ['coordinates']), row('case', 'q', ['coordinates']),
                    row('case', 'p', ['coordinates']),
                    row('case', 'p', ['coordinates', 'dependency_edges'], ['dependency_edges'])]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                report.coverage(inventory, [bad])

    def test_omitted_population_loses_its_previously_checked_fields(self):
        inventory = {('case', 'inventory'): ('npm', {'coordinates', 'dependency_edges'})}
        cases = {'case': ({}, {})}
        baseline = report.checked_fields(inventory, [
            row('case', 'inventory', ['coordinates', 'dependency_edges']),
        ])
        current = report.checked_fields(inventory, [])
        self.assertEqual(report.coverage_regressions(cases, cases, baseline, current), [
            ('case', 'inventory', 'coordinates'),
            ('case', 'inventory', 'dependency_edges'),
        ])

    def test_gain_in_another_population_does_not_offset_a_lost_scope(self):
        required = {'coordinates', 'root_targets', 'root_scopes'}
        inventory = {('case', part): ('npm', required) for part in ('a', 'b')}
        cases = {'case': ({}, {})}
        baseline = report.checked_fields(inventory, [
            row('case', 'a', required),
            row('case', 'b', ['coordinates', 'root_targets'], ['root_scopes']),
        ])
        partial = row('case', 'a', ['coordinates', 'root_targets'], ['root_scopes'])
        current = report.checked_fields(inventory, [
            partial, partial, row('case', 'b', required),
        ])
        self.assertEqual(report.coverage_regressions(cases, cases, baseline, current), [
            ('case', 'a', 'root_scopes'),
        ])

    def test_explicit_contract_changes_and_new_coverage_are_allowed(self):
        target = {'files': [{'path': 'input/lock.json', 'sha256': '1' * 64}]}
        changed_target = {'files': [{'path': 'input/lock.json', 'sha256': '2' * 64}]}
        expected = {'populations': [{'id': 'p', 'packages': [{'name': 'original'}]}]}
        changed_expected = {'populations': [{'id': 'p', 'packages': [{'name': 'corrected'}]}]}
        baseline_cases = {
            'changed_input': (target, expected),
            'changed_answer': (target, expected),
            'unchanged': (target, expected),
        }
        cases = {
            'changed_input': (changed_target, expected),
            'changed_answer': (target, changed_expected),
            'unchanged': (target, expected),
            'new': (target, expected),
        }
        baseline = {(case, 'p'): {'coordinates'} for case in baseline_cases}
        current = {
            ('unchanged', 'p'): {'coordinates', 'dependency_edges'},
            ('new', 'p'): {'coordinates'},
        }
        self.assertEqual(report.coverage_regressions(baseline_cases, cases, baseline, current), [])

    def test_descriptor_edits_do_not_exempt_an_unchanged_contract(self):
        expected = {'populations': [{'id': 'p'}]}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            descriptor = root / 'cases/case/case.json'
            descriptor.parent.mkdir(parents=True)
            (root / 'catalog.json').write_text(json.dumps({
                'cases': [{'id': 'case', 'path': 'cases/case/case.json'}],
            }))
            answer = descriptor.with_name('expected.json')
            files = [{'path': 'input/' + name, 'sha256': '1' * 64} for name in ('a.json', 'b.json')]
            case = {
                'id': 'case',
                'category': 'authored-contract',
                'target': {'kind': 'files', 'directory': 'input', 'files': files},
                'expectations': {'path': 'expected.json'},
                'title': 'Original title',
            }
            answer.write_text(json.dumps(expected))
            case['expectations']['sha256'] = sha256(answer.read_bytes()).hexdigest()
            descriptor.write_text(json.dumps(case))
            baseline = report.authored_cases(root)

            case['title'] = 'Edited title'
            case['target']['files'].reverse()
            answer.write_text(json.dumps(expected, indent=2) + '\n')
            case['expectations']['sha256'] = sha256(answer.read_bytes()).hexdigest()
            descriptor.write_text(json.dumps(case))
            current = report.authored_cases(root)
        self.assertEqual(baseline, current)
        self.assertEqual(report.coverage_regressions(baseline, current, {('case', 'p'): {'coordinates'}}, {}), [
            ('case', 'p', 'coordinates'),
        ])
