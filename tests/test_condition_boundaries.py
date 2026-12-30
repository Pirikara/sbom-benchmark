"""Check the independent evidence behind the static boundary fixtures."""
import json
from pathlib import Path
import tomllib
import unittest

import yaml

CASES = Path(__file__).resolve().parents[1] / 'cases'


def answer(name):
    home = CASES / f'{name}-contract'
    pop, = json.loads((home / 'expected.json').read_text())['populations']
    records = {p['id']: (p['name'], p['version']) for p in pop['packages']}
    roots = {(records[r['to']], r['name']) for r in pop['root_dependencies']}
    edges = {(records[e['from']], records[e['to']]) for e in pop['dependencies']}
    return home / 'input', set(records.values()), roots, edges


class ConditionBoundaries(unittest.TestCase):
    def test_bun_stale_record_and_optional_target(self):
        for suffix in ['disconnected-record', 'platform-lists']:
            with self.subTest(case=suffix):
                path, records, roots, edges = answer('bun-' + suffix)
                lock = json.loads((path / 'bun.lock').read_text())
                root = lock['workspaces']['']
                self.assertEqual(root, json.loads((path / 'package.json').read_text()))
                core, = root['dependencies'].items()
                self.assertEqual(roots, {(core, 'prod')})
                packages = lock['packages']
                self.assertEqual(records, {tuple(row[0].rsplit('@', 1)) for row in packages.values()})
                leaf, = records - {core}
                self.assertEqual(packages[core[0]][0], '@'.join(core))
                self.assertEqual(packages[leaf[0]][0], '@'.join(leaf))
                if suffix == 'disconnected-record':
                    self.assertTrue(all(row[2] == {} for row in packages.values()))
                    self.assertEqual(edges, set())
                else:
                    self.assertEqual(packages[core[0]][2], {'optionalDependencies': dict([leaf])})
                    self.assertEqual(packages[leaf[0]][2], {
                        'os': ['linux', 'android'], 'cpu': ['arm64', 'x64'], 'libc': 'musl'})
                    self.assertEqual(edges, {(core, leaf)})

    def test_bun_member_owns_its_nested_version(self):
        path, records, roots, edges = answer('bun-workspace-nested')
        lock = json.loads((path / 'bun.lock').read_text())
        member = json.loads((path / 'packages/core/package.json').read_text())
        self.assertEqual(lock['workspaces']['packages/core'], member)
        name = member['name']
        local = name, member['version']
        self.assertEqual(lock['packages'][name], [name + '@workspace:packages/core'])
        deps = lock['workspaces']['']['dependencies']
        self.assertEqual(deps, json.loads((path / 'package.json').read_text())['dependencies'])
        self.assertEqual(deps[name], 'workspace:*')
        nested, = member['dependencies'].items()
        hoisted = nested[0], deps[nested[0]]
        self.assertNotEqual(hoisted, nested)
        self.assertEqual(lock['packages'][name + '/' + nested[0]][0], '@'.join(nested))
        self.assertEqual(lock['packages'][hoisted[0]][0], '@'.join(hoisted))
        self.assertEqual(records, {local, nested, hoisted})
        self.assertEqual(roots, {(local, 'prod'), (hoisted, 'prod')})
        self.assertEqual(edges, {(local, nested)})

    def test_catalog_references_have_locked_targets(self):
        path, records, roots, edges = answer('pnpm-named-catalog')
        lock = yaml.safe_load((path / 'pnpm-lock.yaml').read_text())
        workspace = yaml.safe_load((path / 'pnpm-workspace.yaml').read_text())
        manifest = json.loads((path / 'package.json').read_text())
        expected = set()
        for field, scope, catalog in [('dependencies', 'prod', ''), ('devDependencies', 'dev', 'tools')]:
            name, = manifest[field]
            entry = lock['importers']['.'][field][name]
            self.assertEqual(manifest[field][name], 'catalog:' + catalog)
            self.assertEqual(entry['specifier'], manifest[field][name])
            constraint = workspace['catalogs'][catalog] if catalog else workspace['catalog']
            self.assertEqual(lock['catalogs'][catalog or 'default'][name],
                             {'specifier': constraint[name], 'version': entry['version']})
            expected.add(((name, entry['version']), scope))
        self.assertEqual(roots, expected)
        self.assertEqual(records, {coord for coord, _ in expected})
        for section in ('packages', 'snapshots'):
            self.assertEqual(lock[section], {'@'.join(c): {} for c in records})
        self.assertEqual(edges, set())

    def test_pnpm_catalog_swap_moves_versions_between_root_scopes(self):
        controls = []
        for variant, prod, dev in [('v1', '1.0.0', '2.0.0'), ('v2', '2.0.0', '1.0.0')]:
            path, records, roots, edges = answer('pnpm-catalog-prod-' + variant)
            lock = yaml.safe_load((path/'pnpm-lock.yaml').read_text())
            workspace = yaml.safe_load((path/'pnpm-workspace.yaml').read_text())
            self.assertEqual(workspace['packages'], ['packages/*'])
            name = 'benchmark-core'
            self.assertEqual(workspace['catalog'], {name: prod})
            self.assertEqual(workspace['catalogs'], {'tools': {name: dev}})
            self.assertEqual(set(lock['importers']), {'.', 'packages/tools'})
            manifests, expected = [], set()
            for member, field, scope, catalog in [('.', 'dependencies', 'prod', ''),
                                                   ('packages/tools', 'devDependencies', 'dev', 'tools')]:
                manifest = json.loads((path/member/'package.json').read_text())
                manifests.append(manifest)
                self.assertEqual(manifest[field], {name: 'catalog:' + catalog})
                entry = lock['importers'][member][field][name]
                self.assertEqual(entry['specifier'], manifest[field][name])
                pin = workspace['catalogs'][catalog][name] if catalog else workspace['catalog'][name]
                self.assertEqual(lock['catalogs'][catalog or 'default'][name],
                                 {'specifier': pin, 'version': entry['version']})
                self.assertEqual(entry['version'], pin)
                expected.add(((name, pin), scope))
            self.assertEqual(roots, expected)
            self.assertEqual(records, {coord for coord, _ in expected})
            self.assertEqual(edges, set())
            self.assertEqual(lock['packages'], {'@'.join(c): {'resolution': {}} for c in records})
            self.assertEqual(lock['snapshots'], {'@'.join(c): {} for c in records})
            pop, = json.loads((path.parent/'expected.json').read_text())['populations']
            self.assertTrue(all(p['declared_origins'] == [] for p in pop['packages']))
            self.assertIn('root_dependencies', pop['metrics'])
            pop.pop('root_dependencies')
            controls.append((manifests, lock['packages'], lock['snapshots'], pop))
        self.assertEqual(*controls)

    def test_unselected_cargo_patch(self):
        path, records, roots, edges = answer('cargo-unused-patch')
        manifest = tomllib.loads((path / 'Cargo.toml').read_text())
        lock = tomllib.loads((path / 'Cargo.lock').read_text())
        app, selected = lock['package']
        unused, = lock['patch']['unused']
        name = selected['name']
        self.assertEqual(app['dependencies'], [name])
        self.assertEqual(unused['name'], name)
        self.assertNotEqual(unused['version'], selected['version'])
        self.assertEqual(manifest['dependencies'][name], '=' + selected['version'])
        self.assertEqual(unused['source'].split('#')[0], 'git+' + manifest['patch']['crates-io'][name]['git'])
        self.assertTrue(selected['source'].startswith('registry+'))
        self.assertEqual(records, {(name, selected['version'])})
        self.assertEqual(roots, {((name, selected['version']), 'normal')})
        self.assertEqual(edges, set())

    def test_exact_pin_selects_the_previously_unused_git_patch(self):
        path, records, roots, edges = answer('cargo-selected-patch')
        control = CASES/'cargo-unused-patch-contract/input'
        manifest = tomllib.loads((path/'Cargo.toml').read_text())
        original = tomllib.loads((control/'Cargo.toml').read_text())
        lock = tomllib.loads((path/'Cargo.lock').read_text())
        previous = tomllib.loads((control/'Cargo.lock').read_text())
        patch, = previous['patch']['unused']
        name, version = patch['name'], patch['version']
        self.assertNotEqual(original['dependencies'][name], '=' + version)
        self.assertEqual(manifest, dict(original, dependencies={name: '=' + version}))
        self.assertEqual(lock, {'version': previous['version'], 'package': [previous['package'][0], patch]})
        self.assertEqual(records, {(name, version)})
        self.assertEqual(roots, {((name, version), 'normal')})
        self.assertEqual(edges, set())
        source, revision = patch['source'].split('#')
        url = manifest['patch']['crates-io'][name]['git']
        self.assertEqual(source, 'git+' + url)
        pop, = json.loads((path.parent/'expected.json').read_text())['populations']
        package, = pop['packages']
        self.assertEqual(package['declared_origins'], [dict(kind='vcs', url=url, revision=revision)])
