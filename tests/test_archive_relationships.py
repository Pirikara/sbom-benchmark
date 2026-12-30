"""Read the authored archive layouts without using a scanner."""
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tomllib
import unittest
from xml.etree import ElementTree
from zipfile import ZipFile

from tools.validate import InvalidCorpus, validate_archive


def fixture(fmt, suffix="-physical-containment-contract"):
    base = Path(__file__).resolve().parents[1]/'cases'/(fmt+suffix)
    pop, = json.loads((base/'expected.json').read_text())['populations']
    file, = (base/'input').iterdir()
    return file.read_bytes(), pop


def members(data):
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        return {m.name: archive.extractfile(m).read() for m in archive}


def unzip(data):
    with ZipFile(io.BytesIO(data)) as archive:
        return {k: archive.read(k) for k in archive.namelist()}


class ArchiveRelationships(unittest.TestCase):
    def test_payload_evidence_and_language_boundaries(self):
        for fmt in ['sdist', 'wheel', 'egg']:
            raw, pop = fixture(fmt)
            files = members(raw) if fmt == 'sdist' else unzip(raw)
            for name, data in files.items():
                if not name.endswith('.dist-info/RECORD') or '/_vendor/' not in name:
                    continue
                record = list(csv.reader(io.StringIO(data.decode())))
                present = [p for p, _, _ in record if p.endswith('.py') and
                           name.rsplit('/', 2)[0]+'/'+p in files]
                self.assertEqual(bool(present), '/leaf-' in name)
            self.assertEqual([p['name'] for p in pop['packages']], ['fixture-host', 'leaf'])
            self.assertEqual(pop['containment_edges'], [{'from':'p1', 'to':'p2'}])
            for ref in pop['archive_references']:
                self.assertIn(ref['path'], files)
            if fmt == 'sdist':
                lock = tomllib.loads(files['fixture_host-1.0.0/Cargo.lock'].decode())
                self.assertEqual([(p['name'], p['version']) for p in lock['package']],
                                 [(r['name'], r['version']) for r in pop['archive_references'] if r['kind']=='locked'])
                manifest = tomllib.loads(files['fixture_host-1.0.0/Cargo.toml'].decode())
                self.assertEqual(manifest['dependencies']['renamed'], {'package':'leaf','version':'2'})

    def test_egg_vendored_record_gains_containment_when_its_payload_is_added(self):
        original, before = fixture('egg')
        extended, after = fixture('egg', '-vendored-payload-present-contract')
        files = unzip(extended)
        self.assertEqual(files.pop('fixture_host/_vendor/ghost/missing.py'), b'__version__ = "3.0.0"\n')
        self.assertEqual(files, unzip(original))
        self.assertEqual(after['packages'], before['packages'] + [dict(id='p3', name='ghost', version='3.0.0')])
        self.assertEqual(after['containment_edges'], before['containment_edges'] + [{'from': 'p1', 'to': 'p3'}])
        for field in ('metrics', 'archive_references', 'dependencies'):
            self.assertEqual(after[field], before[field])

    def test_embedded_jars(self):
        for fmt in ['gem-archive', 'nuget-archive']:
            raw, pop = fixture(fmt, '-embedded-jars-contract')
            if fmt == 'gem-archive':
                outer = members(raw)
                meta = gzip.decompress(outer['metadata.gz']).decode()
                files = {'data.tar.gz!/'+k:v for k,v in members(outer['data.tar.gz']).items()}
                self.assertIn('jar org.example, bridge, 2.0.0', meta)
                self.assertIn('jar org.example:util, 2.0.0', meta)
                self.assertIn('jar org.example:absent, 2.0.0', meta)
                self.assertFalse(any('absent' in k for k in files))
                self.assertEqual([r['name'] for r in pop['archive_references']],
                                 ['org.example:bridge', 'org.example:util', 'org.example:absent'])
            else:
                files = unzip(raw)
                self.assertEqual(files['lib/one/shared.jar'], files['lib/two/shared.jar'])
            jars = pop['embedded_jars']
            self.assertCountEqual([j['path'] for j in jars], [p for p in files if p.endswith('.jar')])
            for j in jars:
                raw = files[j['path']]
                self.assertEqual(hashlib.sha256(raw).hexdigest(), j['sha256'])
                contents = unzip(raw)
                if j['path'].endswith('/opaque.jar'):
                    self.assertEqual((j['name'], j['version']), ('opaque.jar', None))
                    self.assertEqual(list(contents), ['META-INF/MANIFEST.MF'])
                elif fmt == 'gem-archive':
                    name = j['path'].split('/')[-3]
                    self.assertEqual(j['path'], f'data.tar.gz!/lib/org/example/{name}/2.0.0/{name}-2.0.0.jar')
                    self.assertEqual((j['name'], j['version']), ('org.example:'+name, '2.0.0'))
                    if name == 'bridge':
                        self.assertIn('META-INF/maven/org.example/foreign/pom.properties', contents)
                else:
                    self.assertIn(b'version=2.0.0', contents['META-INF/maven/org.example/shared/pom.properties'])
                    self.assertEqual((j['name'], j['version']), ('org.example:shared', '2.0.0'))
            for edit in [dict(path=jars[1]['path']), dict(path='../other.jar'),
                         dict(owner='missing'), dict(name='org.example:guessed')]:
                with self.assertRaises(InvalidCorpus):
                    validate_archive(dict(pop, embedded_jars=[dict(jars[0], **edit), *jars[1:]]), {'p1'})

    def test_removing_one_identical_nuget_jar_preserves_the_other_path(self):
        original, before = fixture('nuget-archive', '-embedded-jars-contract')
        reduced, after = fixture('nuget-archive', '-single-shared-jar-contract')
        files = unzip(original)
        removed = 'lib/two/shared.jar'
        self.assertEqual(files.pop(removed), files['lib/one/shared.jar'])
        self.assertEqual(unzip(reduced), files)
        self.assertEqual(after['embedded_jars'], [record for record in before['embedded_jars']
                                                  if record['path'] != removed])
        for field in ('packages', 'archive_references', 'metrics'):
            self.assertEqual(after[field], before[field])

    def test_nested_archives(self):
        for fmt in ['nuget-archive', 'gem-archive']:
            raw, pop = fixture(fmt)
            if fmt == 'gem-archive':
                gem = members(raw)
                nested, = [v for k,v in members(gem['data.tar.gz']).items() if k.endswith('.gem')]
                self.assertIn(b'name: leaf', gzip.decompress(members(nested)['metadata.gz']))
            else:
                files = unzip(raw)
                nested, = [unzip(v) for k,v in files.items() if k.endswith('.nupkg')]
                self.assertEqual(ElementTree.fromstring(nested['Leaf.nuspec']).findtext('metadata/version'), '2.0.0')
            self.assertEqual(pop['containment_edges'], [{'from':'p1','to':'p2'}])
            self.assertEqual(pop['packages'][1]['version'], '2.0.0')
            self.assertEqual([r['kind'] for r in pop['archive_references']], ['declared'])

    def test_gem_payload_removal_preserves_the_outer_declaration(self):
        with_child, pop = fixture('gem-archive')
        without_child, other = fixture('gem-archive', '-without-nested-gem-contract')
        outer, reduced = members(with_child), members(without_child)
        self.assertEqual(outer['metadata.gz'], reduced['metadata.gz'])
        original_data = members(outer.pop('data.tar.gz'))
        nested = original_data.pop('vendor/cache/leaf-2.0.0.gem')
        self.assertIn(b'name: leaf', gzip.decompress(members(nested)['metadata.gz']))
        self.assertEqual(original_data, members(reduced.pop('data.tar.gz')))
        self.assertEqual(outer, reduced)
        self.assertEqual(other['packages'], [pop['packages'][0]])
        self.assertEqual(other['archive_references'], pop['archive_references'])
        self.assertEqual(other['dependencies'], pop['dependencies'])
        self.assertEqual(other['containment_edges'], [])

    def test_gem_runtime_pin_stays_fixed_when_the_nested_gem_is_added(self):
        original, absent = fixture('gem-archive', '-payload-contract')
        extended, present = fixture('gem-archive', '-pinned-dependency-bundled-contract')
        before, after = members(original), members(extended)
        self.assertEqual(before['metadata.gz'], after['metadata.gz'])
        payload = members(after['data.tar.gz'])
        child = members(payload.pop('vendor/cache/benchmark-not-bundled-1.2.3.gem'))
        self.assertEqual(members(before['data.tar.gz']), payload)
        self.assertIn(b'name: benchmark-not-bundled', gzip.decompress(child['metadata.gz']))

        reported, = absent['forbidden_packages']
        bundled = present['packages'][1]
        self.assertEqual(reported, {key: bundled[key] for key in ('name', 'version')})
        self.assertEqual(present['containment_edges'], [{'from': 'parcel', 'to': 'nested'}])
        declared, = present['archive_references']
        self.assertEqual((declared['name'], declared['requirement']), (reported['name'], '= '+reported['version']))

    def test_jar_with_group_prefixed_pom_only_member(self):
        raw, pop = fixture('jar')
        jars = {k: unzip(v) for k, v in unzip(raw).items() if k.endswith('.jar')}
        leaf = jars.pop('BOOT-INF/lib/leaf.jar')
        self.assertIn(b'version=2.0.0', leaf['META-INF/maven/org.example/leaf/pom.properties'])
        (path, contents), = jars.items()
        (descriptor, data), = contents.items()
        pom = ElementTree.fromstring(data)
        group, artifact, version = (pom.findtext('{*}'+k) for k in ('groupId','artifactId','version'))
        self.assertEqual(descriptor, f'META-INF/maven/{group}/{artifact}/pom.xml')
        self.assertEqual(path, f'BOOT-INF/lib/{group}.{artifact}-{version}.jar')
        self.assertEqual([(p['id'], p['name'], p['version']) for p in pop['packages']],
                         [('p1','org.example:host','1.0.0'), ('p2','org.example:leaf','2.0.0'),
                          ('p3',f'{group}:{artifact}',version)])
        self.assertEqual(pop['containment_edges'], [{'from':'p1','to':'p2'}, {'from':'p1','to':'p3'}])
        self.assertEqual([r['kind'] for r in pop['archive_references']], ['declared'])

    def test_war_includes_auxiliary_jar_outside_classpath(self):
        raw, pop = fixture('war')
        files = unzip(raw)
        jars = {name for name in files if name.endswith('.jar')}
        self.assertEqual(jars, {'WEB-INF/lib-provided/leaf.jar', 'support/startup.jar'})
        by_id = {p['id']: (p['name'], p['version']) for p in pop['packages']}
        self.assertEqual(by_id['p1'], ('org.example:host', '1.0.0'))
        self.assertEqual(len(by_id), 3)
        self.assertCountEqual(pop['containment_edges'], [
            {'from': 'p1', 'to': 'p2'}, {'from': 'p1', 'to': 'p3'}])
        for member, key in [('WEB-INF/lib-provided/leaf.jar', 'p2'),
                            ('support/startup.jar', 'p3')]:
            jar = unzip(files[member])
            descriptor, = [k for k in jar if k.endswith('/pom.properties')]
            props = dict(line.split('=', 1) for line in jar[descriptor].decode().splitlines())
            self.assertEqual(descriptor, 'META-INF/maven/{groupId}/{artifactId}/pom.properties'.format(**props))
            self.assertEqual(by_id[key], (props['groupId']+':'+props['artifactId'], props['version']))
        self.assertEqual(by_id['p2'], ('org.example:leaf', '2.0.0'))
        self.assertEqual(by_id['p3'], ('org.example:launcher', '3.1.0'))
        self.assertEqual([r['kind'] for r in pop['archive_references']], ['declared'])

    def test_removing_auxiliary_war_jar_preserves_the_outer_declaration(self):
        original, before = fixture('war')
        reduced, after = fixture('war', '-without-launcher-containment-contract')
        files = unzip(original)
        removed = unzip(files.pop('support/startup.jar'))
        self.assertEqual(unzip(reduced), files)
        self.assertIn(b'artifactId=launcher', removed['META-INF/maven/org.example/launcher/pom.properties'])
        self.assertEqual(after['packages'], [p for p in before['packages'] if p['id'] != 'p3'])
        self.assertEqual(after['containment_edges'], [edge for edge in before['containment_edges'] if edge['to'] != 'p3'])
        self.assertEqual(after['archive_references'], before['archive_references'])
        self.assertEqual(after['metrics'], before['metrics'])

    def test_scoped_node_modules_parentage(self):
        raw, pop = fixture('npm-archive')
        files = members(raw)
        chain = ['package', 'package/node_modules/@sample/a', 'package/node_modules/@sample/a/node_modules/b']
        self.assertEqual([json.loads(files[p+'/package.json'])['name'] for p in chain],
                         [p['name'] for p in pop['packages']])
        self.assertEqual(pop['containment_edges'], [{'from':'p1','to':'p2'}, {'from':'p2','to':'p3'}])
        self.assertNotIn('package/node_modules/outside/package.json', files)
        self.assertIn('node_modules/outside', json.loads(files['package/npm-shrinkwrap.json'])['packages'])

    def test_npm_bundling_a_lock_only_package_adds_its_physical_parentage(self):
        original, before = fixture('npm-archive')
        extended, after = fixture('npm-archive', '-outside-bundled-contract')
        original_members, extended_members = members(original), members(extended)
        manifest = json.loads(extended_members.pop('package/node_modules/outside/package.json'))
        self.assertEqual(extended_members, original_members)
        lock = json.loads(original_members['package/npm-shrinkwrap.json'])
        self.assertEqual(manifest, {'name': 'outside', 'version': lock['packages']['node_modules/outside']['version']})
        self.assertEqual(after['packages'], before['packages'] + [dict(id='p4', **manifest)])
        self.assertEqual(after['containment_edges'], before['containment_edges'] + [{'from': 'p1', 'to': 'p4'}])
        self.assertEqual(after['archive_references'], before['archive_references'])
        self.assertEqual(after['metrics'], before['metrics'])

    def test_reject_inconsistent_expectations(self):
        for mutate in [lambda p: p['containment_edges'].append({'from':'p2','to':'p1'}),
                       lambda p: p['containment_edges'].append({'from':'p1','to':'p2'}),
                       lambda p: p['archive_references'][0].update(owner='unknown'),
                       lambda p: p['archive_references'][0].update(version='4'),
                       lambda p: p['archive_references'][0].update(path='../file'),
                       lambda p: p.update(lifecycle='installed')]:
            _, pop = fixture('sdist')
            mutate(pop)
            with self.assertRaises(InvalidCorpus):
                validate_archive(pop, {'p1', 'p2'})
