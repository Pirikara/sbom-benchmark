"""Exercise coverage accounting independently of the package-manager readers."""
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
        self.assertIn('| All | 4 | 3 (75.0%) | 1 (25.0%) | 1 |', lines)
        self.assertIn('| `coordinates` | 5 | 3 (60.0%) |', lines)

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
