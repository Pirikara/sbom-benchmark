"""Check factor labels against first-party inputs, without running a producer."""
import itertools
import json
from pathlib import Path
import shutil
import tempfile
import tomllib
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text())


class InteractionTests(unittest.TestCase):
    def check_uv(self, home):
        factors = read(home/'evidence/conditions.json')
        lock = tomllib.loads((home/'input/uv.lock').read_text())
        manifest = tomllib.loads((home/'input/pyproject.toml').read_text())
        pop = read(home/'expected.json')['populations'][0]
        markers = (["python_full_version < '3.12'", "python_full_version >= '3.12'"]
                   if factors['marker'] == 'python' else ["sys_platform == 'win32'", "sys_platform != 'win32'"])
        versions = ['1.0.0'] if factors['fork'] == 'single' else ['1.0.0','2.0.0']
        root = lock['package'][0]
        self.assertEqual(root['source'], {'virtual':'.'})
        scope = factors['scope']
        if scope == 'base':
            deps = root['dependencies']; reqs = manifest['project']['dependencies']
        elif scope == 'extra':
            deps = root['optional-dependencies']['feature']; reqs = manifest['project']['optional-dependencies']['feature']
        else:
            deps = root['dev-dependencies']['dev']; reqs = manifest['dependency-groups']['dev']
        self.assertEqual([d['version'] for d in deps], versions)
        self.assertEqual([d['marker'] for d in deps], markers[:len(versions)])
        self.assertEqual(reqs, [f'benchmark-core=={v}; {markers[i]}' for i,v in enumerate(versions)])
        cores = [p for p in lock['package'] if p['name']=='benchmark-core']
        self.assertEqual([p['version'] for p in cores], versions)
        for i, core in enumerate(cores):
            self.assertEqual(set(core['source']), {factors['source']})
            target = {'name': 'benchmark-leaf', 'version': versions[i]}
            self.assertEqual(deps[i]['name'], core['name'])
            if len(versions) == 2:
                self.assertEqual(core['resolution-markers'], [markers[i]])
                self.assertEqual(deps[i]['source'], core['source'])
                leaf, = [p for p in lock['package'] if p['name'] == target['name'] and p['version'] == versions[i]]
                target['source'] = leaf['source']
            self.assertEqual(core['dependencies'], [target])
            if factors['source'] != 'registry':
                declared = manifest['tool']['uv']['sources']['benchmark-core'][i]
                self.assertEqual(declared['marker'], markers[i])
                if factors['source']=='git':
                    self.assertEqual(core['source']['git'], declared['git']+'#'+declared['rev'])
                else:
                    self.assertEqual(core['source']['url'], declared['url'])
        actual = {(p['name'],p['version']) for p in lock['package'][1:]}
        self.assertEqual({(p['name'],p['version']) for p in pop['packages']}, actual)
        ids = {p['id']:(p['name'],p['version']) for p in pop['packages']}
        expected_root = {(('benchmark-core',v),scope,'' if scope=='base' else 'feature' if scope=='extra' else 'dev') for v in versions}
        self.assertEqual({(ids[e['to']],e['scope'],e['name']) for e in pop['root_dependencies']}, expected_root)
        self.assertEqual({r['pointer'] for r in pop['source_records']}, {f'/package/{i}' for i in range(1,len(lock['package']))})
        self.assertEqual({(ids[e['from']], ids[e['to']]) for e in pop['dependencies']},
                         {(('benchmark-core',v), ('benchmark-leaf',v)) for v in versions})
        for record in pop['source_records']:
            entry=lock['package'][int(record['pointer'].rsplit('/',1)[1])]
            source=entry['source']
            if 'registry' in source:
                origins=[{'kind':'declared_registry','url':source['registry']}]
            elif 'url' in source:
                origins=[{'kind':'download_url','url':source['url']}]
            else:
                url,revision=source['git'].rsplit('#',1)
                origins=[{'kind':'vcs','url':url,'revision':revision}]
            self.assertEqual(record['declared_origins'],origins)

    def test_uv_factor_rows_cover_all_pairs_and_match_input_semantics(self):
        axes = {'scope':['base','extra','group'],'marker':['python','platform'],
                'source':['registry','git','url'],'fork':['single','split']}
        names = list(axes)
        wanted = {(a,x,b,y) for a,b in itertools.combinations(names,2) for x in axes[a] for y in axes[b]}
        got = set()
        for home in sorted((ROOT/'cases').glob('uv-interactions-*-contract')):
            row = read(home/'evidence/conditions.json')
            self.assertEqual(set(row),set(axes))
            for key,value in row.items(): self.assertIn(value,axes[key])
            got.update((a,row[a],b,row[b]) for a,b in itertools.combinations(names,2))
            self.check_uv(home)
        self.assertEqual(len(wanted),37)
        self.assertEqual(got,wanted)

    def test_uv_factor_claim_without_matching_input_fails(self):
        with tempfile.TemporaryDirectory() as td:
            home=Path(td)/'case'
            shutil.copytree(ROOT/'cases/uv-interactions-01-contract',home)
            path=home/'evidence/conditions.json'; row=read(path); row['marker']='platform';path.write_text(json.dumps(row))
            with self.assertRaises(AssertionError):self.check_uv(home)

    def test_npm_factor_labels_match_actual_locks_and_manifests(self):
        for home in sorted((ROOT/'cases').glob('npm-interactions-*-contract')):
            row=read(home/'evidence/conditions.json')
            locks=sorted((home/'input').rglob('package-lock.json'))
            pop=read(home/'expected.json')['populations'][0]
            ids={p['id']:(p['name'],p['version']) for p in pop['packages']}
            coordinates=set();edges=set();records=set()
            self.assertEqual(len(locks),1 if row['layout']=='single' else 2)
            for path in locks:
                entries=read(path)['packages'];root=entries[''];manifest=read(path.with_name('package.json'))
                self.assertEqual(root['dependencies']==manifest['dependencies'], row['manifest']=='fresh')
                left=entries['node_modules/benchmark-left'];right=entries['node_modules/benchmark-right']
                a=entries['node_modules/benchmark-left/node_modules/benchmark-shared']
                b=entries['node_modules/benchmark-right/node_modules/benchmark-shared']
                self.assertEqual(a['version']==b['version'],row['versions']=='same')
                self.assertEqual(urlsplit(a['resolved']).hostname==urlsplit(b['resolved']).hostname,row['source']=='shared')
                cycle='benchmark-right' in left['dependencies'] and 'benchmark-left' in right['dependencies']
                self.assertEqual(cycle,row['topology']=='cycle')
                self.assertEqual('benchmark-absent' in left['dependencies'],row['topology']=='missing')
                for key,entry in entries.items():
                    if not key:continue
                    coordinate=(key.rsplit('node_modules/',1)[1],entry['version'])
                    coordinates.add(coordinate)
                    records.add((path.relative_to(home).as_posix(),'/packages/'+key.replace('/','~1'),coordinate,entry['resolved']))
                    for dependency in entry.get('dependencies',{}):
                        child=key+'/node_modules/'+dependency
                        if child not in entries:child='node_modules/'+dependency
                        if child in entries:
                            edges.add((coordinate,(dependency,entries[child]['version'])))
            self.assertEqual(set(ids.values()),coordinates)
            self.assertEqual({(ids[e['from']],ids[e['to']]) for e in pop['dependencies']},edges)
            self.assertEqual({(r['input'],r['pointer'],ids[r['package']],r['declared_origins'][0]['url']) for r in pop['source_records']},records)
            self.assertTrue(all(r['declared_origins']==[{'kind':'download_url','url':r['declared_origins'][0]['url']}] for r in pop['source_records']))

    def test_poetry_pins_and_scopes_match_declared_forks(self):
        for scope in ['base','extra','group']:
            home=ROOT/'cases'/f'poetry-pinned-{scope}-forks-contract'
            lock=tomllib.loads((home/'input/poetry.lock').read_text())
            manifest=tomllib.loads((home/'input/pyproject.toml').read_text())
            pop=read(home/'expected.json')['populations'][0]
            self.assertEqual({(p['name'],p['version']) for p in lock['package']},
                             {(p['name'],p['version']) for p in pop['packages']})
            for package in lock['package']:
                if package['name']=='benchmark-core':
                    self.assertEqual(package['dependencies']['benchmark-leaf']['version'],'=='+package['version'])
            markers = ["python_version < '3.12'", "python_version >= '3.12'"]
            versions = ['1.0.0','2.0.0']
            if scope=='base': reqs=manifest['project']['dependencies']
            elif scope=='extra': reqs=manifest['project']['optional-dependencies']['feature']
            else: reqs=manifest['tool']['poetry']['group']['dev']['dependencies']['benchmark-core']
            if scope == 'group':
                self.assertEqual(reqs, [{'version':'=='+v,'markers':m} for v,m in zip(versions,markers)])
            else:
                self.assertEqual(reqs, [f'benchmark-core=={v}; {m}' for v,m in zip(versions,markers)])
            ids = {p['id']:(p['name'],p['version']) for p in pop['packages']}
            self.assertEqual({(ids[e['to']],e['scope'],e['name']) for e in pop['root_dependencies']},
                             {(('benchmark-core',v),scope,'' if scope=='base' else 'feature' if scope=='extra' else 'dev') for v in versions})


if __name__ == '__main__': unittest.main()
