"""Read the actual lock files via Rattler, independently of fixture construction."""
import json
from pathlib import Path
import unittest

from rattler import CondaLockedBinaryPackage, LockFile, MatchSpec, PypiLockedPackage


CASES = Path(__file__).resolve().parents[1] / 'cases'


def observe(path):
    packages, edges = set(), set()
    for _, environment in LockFile.from_path(path).environments():
        for platform in environment.platforms():
            binaries = []
            for item in environment.packages(platform):
                if isinstance(item, CondaLockedBinaryPackage):
                    binaries.append(item)
                    ecosystem = 'conda'
                elif isinstance(item, PypiLockedPackage):
                    ecosystem = 'pypi'
                else:
                    raise ValueError(f'unhandled package type {type(item)}')
                packages.add((ecosystem, str(item.name), str(item.version), str(item.location)))
            for source in binaries:
                for dependency in source.package_record.depends:
                    if dependency.startswith('__'):
                        continue  # Virtual system constraints are outside the package set.
                    candidates = [p for p in binaries if p.satisfies(MatchSpec(dependency))]
                    if len(candidates) != 1:
                        raise ValueError(f'unresolved or ambiguous dependency {dependency}')
                    target = candidates[0]
                    edges.add((str(source.name), str(source.version), str(target.name), str(target.version)))
    return packages, edges


class EnvironmentLockTests(unittest.TestCase):
    def test_selected_packages_urls_and_conda_edges(self):
        for case, filename in [('conda-lock-managers-contract', 'conda-lock.yml'),
                               ('pixi-v6-environment-contract', 'pixi.lock'),
                               ('pixi-v7-environment-contract', 'pixi.lock')]:
            with self.subTest(case=case):
                home = CASES / case
                packages, edges = observe(home / 'input' / filename)
                gold, links = set(), set()
                for pop in json.loads((home / 'expected.json').read_text())['populations']:
                    coords = {}
                    for item in pop['packages']:
                        coords[item['id']] = item['name'], item['version']
                        origin, = item['declared_origins']
                        self.assertEqual(origin['kind'], 'download_url')
                        gold.add((pop['ecosystem'], item['name'], item['version'], origin['url']))
                    if pop['ecosystem'] == 'conda':
                        for edge in pop['dependencies']:
                            links.add((*coords[edge['from']], *coords[edge['to']]))
                self.assertEqual(packages, gold)
                self.assertEqual(edges, links)
