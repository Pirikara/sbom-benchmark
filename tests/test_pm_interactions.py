"""Check bounded metadata semantics without invoking an SBOM producer."""
import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text())


def coordinate(name, version):
    return name, version.removeprefix('v')


class PMInteractions(unittest.TestCase):
    def check_jsr_references(self, home):
        lock = read(home/'input/deno.lock')
        for entry in lock['jsr'].values():
            for dependency in entry.get('dependencies',[]):
                self.assertIn(dependency,lock['specifiers'])
                name = dependency.removeprefix('jsr:').rsplit('@',1)[0]
                self.assertIn(name+'@'+lock['specifiers'][dependency],lock['jsr'])

    def test_jsr_requests_must_have_specifier_definitions(self):
        for version in ['4','5']:
            original = ROOT/'cases'/('deno-jsr-v'+version+'-dependency-contract')
            self.check_jsr_references(original)
            with tempfile.TemporaryDirectory() as td:
                home = Path(td)/'case'
                shutil.copytree(original,home)
                path = home/'input/deno.lock'
                lock = read(path)
                lock['specifiers'].pop('jsr:@benchmark/leaf@2.4.0')
                path.write_text(json.dumps(lock))
                with self.assertRaises(AssertionError):
                    self.check_jsr_references(home)

    def answer(self, home):
        population = read(home/'expected.json')['populations'][0]
        identities = {p['id']:(p['name'],p['version']) for p in population['packages']}
        return population, identities

    def compare(self, home, records, edges, roots):
        population, ids = self.answer(home)
        self.assertEqual(set(ids.values()), set(records))
        self.assertEqual({(ids[e['from']],ids[e['to']]) for e in population['dependencies']}, edges)
        self.assertEqual({(ids[e['to']],e['scope'],e['name']) for e in population['root_dependencies']}, roots)
        for p in population['packages']:
            self.assertEqual(p['declared_origins'],records[ids[p['id']]])

    def check_bun(self, home):
        row = read(home/'evidence/conditions.json')
        lock = read(home/'input/bun.lock')
        manifest = read(home/'input/package.json')
        self.assertEqual('v'+str(lock['lockfileVersion']), row['format'])
        self.assertEqual(manifest,lock['workspaces'][''])
        fields = {'prod':'dependencies','dev':'devDependencies','optional':'optionalDependencies'}
        self.assertEqual(set(manifest)-{'name'}, {fields[row['scope']]})
        required = manifest[fields[row['scope']]]
        alias = 'chosen-core' if row['alias'] == 'renamed' else 'benchmark-core'
        self.assertEqual(set(required),{alias})
        self.assertEqual(required[alias], 'npm:benchmark-core@1.2.3' if row['alias'] == 'renamed' else '1.2.3')
        records = {tuple(entry[0].rsplit('@',1)):[] for entry in lock['packages'].values()}
        core = lock['packages'][alias]
        self.assertEqual(core[2]['dependencies'],{'benchmark-leaf':'2.4.0'})
        self.compare(home,records,{(('benchmark-core','1.2.3'),('benchmark-leaf','2.4.0'))},
                     {(('benchmark-core','1.2.3'),'node',row['scope'])})

    def check_deno(self, home):
        row = read(home/'evidence/conditions.json')
        lock = read(home/'input/deno.lock')
        self.assertEqual('v'+lock['version'],row['format'])
        if row['format'] == 'v2':
            entries = lock['npm']['packages']
            self.assertEqual(lock['npm']['specifiers'],{'benchmark-core@^1.0.0':'benchmark-core@1.2.3'})
        elif row['format'] == 'v3':
            entries = lock['packages']['npm']
            self.assertEqual(lock['packages']['specifiers'],{'npm:benchmark-core@^1.0.0':'npm:benchmark-core@1.2.3'})
        else:
            entries = lock['npm']
            self.assertEqual(lock['specifiers'],{'npm:benchmark-core@^1.0.0':'1.2.3'})
        records = {tuple(key.rsplit('@',1)):[] for key in entries}
        edges = set()
        for key, entry in entries.items():
            deps = entry['dependencies']
            if row['format'] in {'v2','v3'}:
                self.assertIsInstance(deps,dict)
                deps = deps.values()
            else:
                self.assertIsInstance(deps,list)
            for dep in deps:
                self.assertIn(dep,entries)
                edges.add((tuple(key.rsplit('@',1)),tuple(dep.rsplit('@',1))))
        self.assertEqual(len(edges),2 if row['topology'] == 'chain' else 3)
        source = home/'input/main.ts'
        self.assertEqual(source.is_file(),row['evidence'] == 'source')
        if source.is_file():
            self.assertEqual(source.read_text(),'import "npm:benchmark-core@^1.0.0";\n')
        roots = {(('benchmark-core','1.2.3'),'deno','runtime')} if source.is_file() else set()
        self.compare(home,records,edges,roots)

    def check_composer(self, home):
        row = read(home/'evidence/conditions.json')
        lock = read(home/'input/composer.lock')
        manifest = read(home/'input/composer.json')
        key = 'packages' if row['scope'] == 'prod' else 'packages-dev'
        self.assertEqual(lock['packages-dev' if key == 'packages' else 'packages'],[])
        requires = manifest['require' if row['scope'] == 'prod' else 'require-dev']
        self.assertEqual(requires['benchmark/core'],'1.2.3')
        records = {}
        entries = {p['name']:p for p in lock[key]}
        edges = set()
        for p in entries.values():
            origins = []
            if row['source'] == 'dist':
                self.assertEqual(p['dist']['type'],'zip')
                origins = [{'kind':'download_url','url':p['dist']['url']}]
            elif row['source'] == 'git':
                self.assertEqual(p['source']['type'],'git')
                origins = [{'kind':'vcs','url':p['source']['url'],'revision':p['source']['reference']}]
            else:
                self.assertEqual(p['dist']['type'],'path')
                self.assertTrue(p['dist']['url'].startswith('./packages/'))
            records[coordinate(p['name'],p['version'])] = origins
            for name, constraint in p.get('require',{}).items():
                if '/' not in name:
                    continue
                target = entries[name]
                self.assertEqual(constraint,target['version'])
                edges.add((coordinate(p['name'],p['version']),coordinate(target['name'],target['version'])))
        self.assertEqual(len(edges),1 if row['graph'] == 'chain' else 4)
        self.compare(home,records,edges,{(('benchmark/core','1.2.3'),'composer',row['scope'])})

    def check_bundler(self, home):
        row = read(home/'evidence/conditions.json')
        raw = (home/'input/Gemfile.lock').read_text()
        records = {}; dependencies = []
        section = remote = revision = None
        for line in raw.splitlines():
            if line in {'GEM','GIT','PATH'}:
                section,remote,revision = line,None,None
            elif line.startswith('  remote: '):
                remote = line.removeprefix('  remote: ')
            elif line.startswith('  revision: '):
                revision = line.removeprefix('  revision: ')
            elif match := re.fullmatch(r'    ([\w-]+) \(([^()]+)\)',line):
                name,version = match.groups()
                if '-x86_64-linux' in version:
                    self.assertEqual(row['platform'],'native')
                    version = version.removesuffix('-x86_64-linux')
                source = [] if section == 'PATH' else [{'kind':'vcs' if section == 'GIT' else 'declared_registry','url':remote}]
                if section == 'GIT':
                    source[0]['revision'] = revision
                records[name,version] = source
                owner = name,version
            elif match := re.fullmatch(r'      ([\w-]+) \(= ([^()]+)\)',line):
                dependencies.append((owner,match.groups()))
        self.assertEqual(raw.startswith({'registry':'GEM','git':'GIT','path':'PATH'}[row['source']]),True)
        self.assertEqual('  x86_64-linux\n' in raw,row['platform'] == 'native')
        self.assertEqual('benchmark-missing' in raw,row['topology'] == 'missing')
        edges = {(a,b) for a,b in dependencies if b in records}
        self.compare(home,records,edges,{(('benchmark-core','1.2.3'),'bundler','declared')})

    def test_every_assignment_matches_its_inputs_and_expectations(self):
        for family,count in [('bun',18),('deno',16),('composer',12),('bundler',12)]:
            homes = sorted((ROOT/'cases').glob(family+'-interactions-*-contract'))
            self.assertEqual(len(homes),count)
            for home in homes:
                with self.subTest(case=home.name):
                    getattr(self,'check_'+family)(home)

    def test_wrong_factor_labels_and_source_attribution_fail(self):
        for family, patch in [('bun',{'alias':'renamed'}),('deno',{'evidence':'source'}),
                              ('composer',{'scope':'dev'}),('bundler',{'source':'git'})]:
            with tempfile.TemporaryDirectory() as td:
                home = Path(td)/'case'
                shutil.copytree(ROOT/'cases'/(family+'-interactions-01-contract'),home)
                path = home/'evidence/conditions.json'
                row = read(path);row.update(patch);path.write_text(json.dumps(row))
                with self.assertRaises((AssertionError,KeyError)):
                    getattr(self,'check_'+family)(home)

    def test_boundary_contracts_reject_invented_versions_and_edges(self):
        for protocol,kind in [('git','vcs'),('url','download_url')]:
            home = ROOT/'cases'/('bun-'+protocol+'-unknown-version-contract')
            population,ids = self.answer(home)
            core = next(p for p in population['packages'] if p['id'] == 'core')
            self.assertIsNone(core['version'])
            self.assertEqual(core['version_status'],'unknown')
            self.assertEqual(core['declared_origins'][0]['kind'],kind)
        home = ROOT/'cases/composer-conflicting-literal-pin-contract'
        lock = read(home/'input/composer.lock')
        self.assertEqual(lock['packages'][0]['require']['benchmark/leaf'],'==9.9.9')
        self.assertEqual(lock['packages'][1]['version'],'4.5.6')
        self.assertEqual(self.answer(home)[0]['dependencies'],[])
        home = ROOT/'cases/bundler-conflicting-literal-pin-contract'
        self.assertIn('benchmark-leaf (= 9.9.9)',(home/'input/Gemfile.lock').read_text())
        self.assertIn('benchmark-leaf (2.4.0)',(home/'input/Gemfile.lock').read_text())
        self.assertEqual(self.answer(home)[0]['dependencies'],[])
        home = ROOT/'cases/composer-installed-conflicting-pin-contract'
        installed = read(home/'input/app/vendor/composer/installed.json')
        self.assertEqual(installed['packages'][0]['require'],{'benchmark/leaf':'==9.9.9'})
        self.assertEqual(self.answer(home)[0]['dependencies'],[])
        for name in ['bun-empty-locked-inventory-contract','deno-empty-lock-contract','bundler-empty-lock-contract']:
            populations = read(ROOT/'cases'/name/'expected.json')['populations']
            self.assertTrue(all(p['packages'] == [] and p['metrics'] == ['empty_inventory'] for p in populations))

    def test_virtual_capability_version_is_not_the_provider_release(self):
        home = ROOT/'cases/composer-installed-virtual-capability-contract'
        installed = read(home/'input/app/vendor/composer/installed.json')['packages']
        self.assertEqual(installed[0]['require'],{'benchmark/api':'1.0.0'})
        self.assertEqual(installed[1]['provide'],{'benchmark/api':'1.0.0'})
        self.assertEqual(installed[1]['version'],'9.0.0')
        population,ids = self.answer(home)
        self.assertNotIn('benchmark/api',{name for name,version in ids.values()})
        self.assertEqual(population['dependencies'],[{'from':'core','to':'provider','relationship':'depends_on'}])

    def test_nested_bun_versions_and_jsr_links_keep_their_targets(self):
        home = ROOT/'cases/bun-nested-version-context-contract'
        lock = read(home/'input/bun.lock')
        self.assertEqual(lock['packages']['benchmark-core'][2]['dependencies']['benchmark-leaf'],'2.4.0')
        self.assertEqual(lock['packages']['benchmark-core/benchmark-leaf'][0],'benchmark-leaf@2.4.0')
        self.assertEqual(lock['packages']['benchmark-leaf'][0],'benchmark-leaf@3.0.0')
        self.assertEqual(self.answer(home)[0]['dependencies'],[{'from':'core','to':'leaf','relationship':'depends_on'}])
        for version in ['4','5']:
            home = ROOT/'cases'/('deno-jsr-v'+version+'-dependency-contract')
            lock = read(home/'input/deno.lock')
            self.assertEqual(lock['jsr']['@benchmark/core@1.2.3']['dependencies'],['jsr:@benchmark/leaf@2.4.0'])
            population,ids = self.answer(home)
            self.assertEqual(population['ecosystem'],'jsr')
            self.assertEqual(population['dependencies'],[{'from':'core','to':'leaf','relationship':'depends_on'}])
