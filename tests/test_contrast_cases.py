"""Keep each pair's changed condition and invariant claims explicit."""
import json
from pathlib import Path
import tomllib
import unittest
import xml.etree.ElementTree as ET

from tools import verify_native

CASES = Path(__file__).resolve().parents[1] / 'cases'


def read(path):
    return json.loads(path.read_text())


def population(home):
    pop, = read(home/'expected.json')['populations']
    return pop


class ContrastCases(unittest.TestCase):
    def test_cargo_record_selection_survives_coordinate_collapse(self):
        results = []
        for variant, destinations in [('registry', [2, 3]), ('git', [3, 2])]:
            home = CASES/f'cargo-record-left-{variant}-contract'
            rows = tomllib.loads((home/'input/Cargo.lock').read_text())['package']
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[2]['name'], rows[3]['name'])
            self.assertEqual(rows[2]['version'], rows[3]['version'])
            self.assertTrue(rows[2]['source'].startswith('registry+'))
            self.assertTrue(rows[3]['source'].startswith('git+'))
            for origin, dest in enumerate(destinations):
                target = rows[dest]
                self.assertEqual(rows[origin]['dependencies'],
                                 ['{name} {version} ({source})'.format(**target)])
            pop = population(home)
            self.assertIn('record_dependencies', pop['metrics'])
            self.assertEqual(len(pop['packages']), 3)
            self.assertEqual(len(pop['source_records']), 4)
            self.assertEqual(len(pop['dependencies']), 2)
            edges = pop.pop('record_dependencies')
            self.assertEqual({(e['from']['pointer'], e['to']['pointer']) for e in edges},
                             {(f'/package/{i}', f'/package/{t}') for i, t in enumerate(destinations)})
            for row in rows:
                row.pop('dependencies', None)
            results.append((rows, pop))
        self.assertEqual(*results)

    def test_record_reader_rejects_wrong_targets_even_when_coordinates_match(self):
        home = CASES/'cargo-record-left-git-contract'
        pop = population(home)
        ids = {r['id']: (r['name'], r['version']) for r in pop['packages']}
        edges = {(ids[e['from']], ids[e['to']]) for e in pop['dependencies']}
        other = population(CASES/'cargo-record-left-registry-contract')
        links = {tuple((e[k]['input'], e[k]['pointer']) for k in ('from', 'to'))
                 for e in other['record_dependencies']}
        with self.assertRaisesRegex(ValueError, 'record dependencies'):
            verify_native.check(home, 'cargo', set(ids.values()), direct=None, edges=edges, record_edges=links)

    def test_npm_prose_has_no_effect_on_locked_inventory(self):
        plain = CASES/'npm-readme-baseline-contract'
        example = CASES/'npm-readme-noise-contract'
        for filename in ['package.json', 'package-lock.json']:
            self.assertEqual((plain/'input'/filename).read_bytes(), (example/'input'/filename).read_bytes())
        self.assertFalse((plain/'input/README.md').exists())
        pop = population(plain)
        self.assertEqual(dict(pop, evidence=pop['evidence'] + ['input/README.md']), population(example))
        excluded, = pop['forbidden_packages']
        self.assertIn('{name}@{version}'.format(**excluded), (example/'input/README.md').read_text())
        pkg, = pop['packages']
        manifest = read(plain/'input/package.json')
        packages = read(plain/'input/package-lock.json')['packages']
        self.assertEqual(manifest['dependencies'], {pkg['name']: pkg['version']})
        self.assertEqual(packages, {'': manifest, 'node_modules/'+pkg['name']: {'version': pkg['version']}})
        self.assertEqual(pop['root_dependencies'], [dict(to=pkg['id'], scope='node', name='prod')])

    def test_npm_record_reader_rejects_swapped_mirrors(self):
        home = CASES/'npm-workspace-split-sources-contract'
        pop = population(home)
        pkg, = pop['packages']
        coord = pkg['name'], pkg['version']
        a, b = pop['source_records']
        records = {(r['input'], r['pointer'], coord, ('download_url', other['declared_origins'][0]['url'], None))
                   for r, other in [(a, b), (b, a)]}
        with self.assertRaisesRegex(ValueError, 'source records'):
            verify_native.check(home, 'npm', {coord}, direct=set(), records=records)

    def test_parent_management_only_supplies_a_missing_version(self):
        results = []
        ns = {'': 'http://maven.apache.org/POM/4.0.0'}
        for variant, override in [('default', None), ('override', '2.0.0')]:
            home = CASES/f'maven-local-parent-{variant}-contract'
            path = home/'input/app/pom.xml'
            child = ET.parse(path).getroot()
            parent = child.find('parent', ns)
            local = (path.parent/parent.findtext('relativePath', namespaces=ns)).resolve()
            self.assertEqual(local, home/'input/pom.xml')
            pom = ET.parse(local).getroot()
            for field in ['groupId', 'artifactId', 'version']:
                self.assertEqual(parent.findtext(field, namespaces=ns), pom.findtext(field, namespaces=ns))

            def name(dep):
                return ':'.join(dep.findtext(k, namespaces=ns) for k in ('groupId', 'artifactId'))

            managed = {name(d): d.findtext('version', namespaces=ns)
                       for d in pom.findall('dependencyManagement/dependencies/dependency', ns)}
            dep, = child.findall('dependencies/dependency', ns)
            self.assertEqual(dep.findtext('version', namespaces=ns), override)
            pop = population(home)
            pkg, = pop['packages']
            self.assertEqual(pkg['name'], name(dep))
            self.assertEqual(pkg.pop('version'), override or managed[name(dep)])
            self.assertNotEqual(override, managed[name(dep)])
            self.assertEqual(pop['root_dependencies'], [dict(to=pkg['id'], scope='maven', name='compile')])
            self.assertEqual(pop['dependencies'], [])
            excluded = {(n, v) for n, v in managed.items() if n != name(dep)}
            excluded.add((name(parent), parent.findtext('version', namespaces=ns)))
            self.assertEqual({(r['name'], r['version']) for r in pop['forbidden_packages']}, excluded)
            if override:
                dep.remove(dep.find('version', ns))
            ET.indent(child)
            results.append((local.read_bytes(), ET.tostring(child), pop))
        self.assertEqual(*results)
