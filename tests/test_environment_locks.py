"""Verify the scope of checks on environment locks and installed records."""
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import yaml

from tools import verify_native


class EnvironmentLockTests(unittest.TestCase):
    def test_selected_packages_urls_and_package_edges(self):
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
            origin_field = 'recorded_origins' if installed else 'declared_origins'
            self.assertEqual(set(row['checked']), {'coordinates', 'dependency_edges', origin_field})
            self.assertEqual(row['outside_reader_scope'], [])

    def test_empty_pypi_edge_check_rejects_nonempty_lock_declarations(self):
        cases = (
            ('conda-lock-managers-contract', 'conda-lock.yml'),
            ('pixi-v7-environment-contract', 'pixi.lock'),
        )
        for case, filename in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                home = root/case
                shutil.copytree(verify_native.CASES/case, home)
                path = home/'input'/filename
                lock = yaml.safe_load(path.read_text())
                if filename == 'conda-lock.yml':
                    pip, = (row for row in lock['package'] if row['manager'] == 'pip')
                    pip['dependencies'] = {'bench-wheel': '==3.0.0'}
                else:
                    pip, = (row for row in lock['packages'] if 'pypi' in row)
                    pip['requires_dist'] = ['bench-wheel==3.0.0']
                path.write_text(yaml.safe_dump(lock))

                with patch.object(verify_native, 'CASES', root):
                    with self.assertRaisesRegex(ValueError, 'PyPI.*dependenc'):
                        list(verify_native.verify_rattler())
