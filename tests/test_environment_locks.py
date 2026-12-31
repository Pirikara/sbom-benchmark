"""Verify the scope of checks on environment locks and installed records."""
import unittest

from tools import verify_native


class EnvironmentLockTests(unittest.TestCase):
    def test_selected_packages_urls_and_conda_edges(self):
        rows = list(verify_native.verify_rattler())
        environments = {
            'conda-installed-prefix-contract': ['fixture-records'],
            'conda-lock-managers-contract': ['conda-records', 'pypi-records'],
            'pixi-v6-environment-contract': ['conda-records'],
            'pixi-v7-environment-contract': ['conda-records', 'pypi-records'],
        }
        self.assertCountEqual([(r['case'], r['population']) for r in rows],
                              [(c, p) for c, pops in environments.items() for p in pops])
        for row in rows:
            installed = row['case'] == 'conda-installed-prefix-contract'
            conda = installed or row['population'] == 'conda-records'
            expected = {'coordinates', 'recorded_origins' if installed else 'declared_origins'}
            if conda:
                expected.add('dependency_edges')
            self.assertEqual(set(row['checked']), expected)
            self.assertEqual(row['outside_reader_scope'], [] if conda else ['dependency_edges'])
