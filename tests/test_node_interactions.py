"""Check input semantics independently of SBOM producers and interaction labels."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from urllib.parse import quote
import yaml

ROOT=Path(__file__).resolve().parents[1]
GROUPS={'dependencies':'prod','devDependencies':'dev','optionalDependencies':'optional'}
def read(p):return json.loads(p.read_text())
def escape(s):return s.replace('~','~0').replace('/','~1')
def coord(key):return tuple(key.lstrip('/').split('(',1)[0].rsplit('@',1))

class NodeInteractions(unittest.TestCase):
    def check(self,home):
        row=read(home/'evidence/conditions.json');p=read(home/'expected.json')['populations'][0]
        packages={v['id']:(v['name'],v['version']) for v in p['packages']}
        manifests=[read(path) for path in sorted((home/'input').rglob('package.json'))]
        roots=set()
        for m in manifests:
            for group,scope in GROUPS.items():
                for name in m.get(group,{}):
                    target=next(c for c in packages.values() if c[0]==name)
                    roots.add((target,'node',scope))
        self.assertEqual(len(manifests),1 if row['layout']=='single' else 3)
        self.assertEqual({r[2] for r in roots},{row['scope']})
        self.assertEqual({(packages[e['to']],e['scope'],e['name']) for e in p['root_dependencies']},roots)
        if 'pnpm' in home.name:self.check_pnpm(home,row,p,packages)
        elif 'yarn-berry' in home.name:self.check_berry(home,row,p,packages)
        else:self.check_classic(home,row,p,packages)

    def check_records(self,p,packages,records,dependencies):
        wanted={(r['input'],r['pointer']):(packages[r['package']],r['declared_origins']) for r in p['source_records']}
        self.assertEqual(wanted,records)
        actual={tuple((e[k]['input'],e[k]['pointer']) for k in ['from','to']) for e in p['record_dependencies']}
        self.assertEqual(actual,dependencies)
        coords={(records[a][0],records[b][0]) for a,b in dependencies}
        self.assertEqual({(packages[e['from']],packages[e['to']]) for e in p['dependencies']},coords)
        for identity in packages.values():
            union={json.dumps(o,sort_keys=True) for c,origins in records.values() if c==identity for o in origins}
            entry=next(v for v in p['packages'] if (v['name'],v['version'])==identity)
            self.assertEqual(union,{json.dumps(o,sort_keys=True) for o in entry['declared_origins']})

    def check_pnpm(self,home,row,p,packages):
        lock=yaml.safe_load((home/'input/pnpm-lock.yaml').read_text());old=lock['lockfileVersion']=='6.0'
        snaps=lock['packages'] if old else lock['snapshots'];metadata=lock['packages']
        self.assertEqual(len([k for k in snaps if k.lstrip('/').startswith('benchmark-core@')]),1 if row['peers']=='single' else 2)
        self.assertEqual('overrides' in lock,row['override']=='applied')
        if row['override']=='applied':
            self.assertEqual(lock['overrides'],yaml.safe_load((home/'input/pnpm-workspace.yaml').read_text())['overrides'])
        self.assertEqual(len(lock['importers']),1 if row['layout']=='single' else 3)
        for importer in lock['importers'].values():
            for key in importer:self.assertEqual(GROUPS[key],row['scope'])
        records={};edges=set();field='packages' if old else 'snapshots'
        selectors={k:('input/pnpm-lock.yaml','/0/'+field+'/'+escape(k)) for k in snaps}
        for key,entry in snaps.items():
            identity=coord(key);base=key.split('(',1)[0];meta=metadata[base] if not old else entry
            records[selectors[key]]=(identity,[{'kind':'download_url','url':meta['resolution']['tarball']}])
            for name,value in entry.get('dependencies',{}).items():
                if identity[0] in {'benchmark-left','benchmark-right'} and name in {'chosen-core','benchmark-core'}:
                    self.assertEqual(name=='chosen-core',row['alias']=='renamed')
                if name=='benchmark-leaf':self.assertEqual(value,'2.0.0' if row['override']=='applied' else '1.0.0')
                target=value if value in snaps else name+'@'+value
                if old:target='/'+target.lstrip('/')
                self.assertIn(target,snaps);edges.add((selectors[key],selectors[target]))
        self.assertEqual(set(packages.values()),{c for c,o in records.values()})
        self.assertTrue(all((x['name'],x['version']) not in packages.values() for x in p['forbidden_packages']))
        self.check_records(p,packages,records,edges)

    def check_berry(self,home,row,p,packages):
        lock=yaml.safe_load((home/'input/yarn.lock').read_text());self.assertEqual(lock['__metadata']['version'],10)
        projects={k:v for k,v in lock.items() if k!='__metadata' and v['linkType']=='soft'}
        externals={k:v for k,v in lock.items() if k!='__metadata' and v['linkType']=='hard'}
        self.assertEqual(len(projects),1 if row['layout']=='single' else 3)
        self.assertTrue(all(v['version']=='0.0.0-use.local' for v in projects.values()))
        records={};edges=set();selectors={k:('input/yarn.lock','/0/'+escape(k)) for k in externals}
        for key,entry in externals.items():
            name=entry['resolution'].split('@',1)[0];identity=name,entry['version'];origins=[]
            if '@https://' in key:origins=[{'kind':'download_url','url':entry['resolution'].split('@',1)[1]}]
            records[selectors[key]]=(identity,origins)
            for name,spec in entry.get('dependencies',{}).items():edges.add((selectors[key],selectors[name+'@'+spec]))
        for key,entry in projects.items():
            for name,spec in entry.get('dependencies',{}).items():
                if name!='benchmark-core':continue
                self.assertTrue(spec.startswith({'npm':'npm:','url':'https://','patch':'patch:'}[row['protocol']]))
                if row['protocol']=='patch':
                    self.assertTrue(spec.startswith('patch:'));bound=name+'@'+spec+'::locator='+quote(entry['resolution'],safe='')
                    self.assertIn(bound,externals);self.assertTrue((home/'input/patches/core.patch').is_file())
                else:self.assertIn(name+'@'+spec,externals)
        self.assertEqual({v['version'] for v in externals.values() if v['resolution'].startswith('benchmark-leaf@')}, {'1.4.0'} if row['versions']=='single' else {'1.4.0','2.1.0'})
        self.check_records(p,packages,records,edges)

    def check_classic(self,home,row,p,packages):
        # v1 is a distinct grammar. Decode quoted fields/selector lists without
        # sharing a parser with any SBOM producer.
        lines=(home/'input/yarn.lock').read_text().splitlines();entries={};entry=None;selectors=[]
        for line in lines:
            if not line or line.startswith('#'):continue
            if not line.startswith(' '):
                selectors=line[:-1].split(', ');entry={'dependencies':{}}
                for key in selectors:entries[key]=entry
            elif line.startswith('  version '):entry['version']=json.loads(line.strip()[8:])
            elif line.startswith('    '):
                name,spec=line.strip().split(' ',1);entry['dependencies'][name]=json.loads(spec)
        external={(key.split('@',1)[0],v['version']) for key,v in entries.items()}
        self.assertEqual(set(packages.values()),external)
        edges={((key.split('@',1)[0],v['version']),(name,entries[name+'@'+spec]['version'])) for key,v in entries.items() for name,spec in v['dependencies'].items()}
        self.assertEqual({(packages[e['from']],packages[e['to']]) for e in p['dependencies']},edges)
        core=entries['benchmark-core@^1.0.0'];self.assertEqual('benchmark-core@~1.2.0' in entries,row['selectors']=='union')
        if row['selectors']=='union':self.assertIs(core,entries['benchmark-core@~1.2.0'])
        self.assertEqual({v for n,v in external if n=='benchmark-leaf'}, {'1.4.0'} if row['versions']=='single' else {'1.4.0','2.1.0'})

    def test_all_rows_match_inputs_and_answers(self):
        homes=[h for family in ['pnpm','yarn-berry','yarn-classic'] for h in (ROOT/'cases').glob(family+'-interactions-*-contract')]
        homes+=list((ROOT/'cases').glob('pnpm-v6-*-records-contract'));self.assertEqual(len(homes),110)
        for home in homes:
            with self.subTest(case=home.name):self.check(home)

    def test_wrong_peer_endpoint_fails_despite_equal_coordinate_edges(self):
        with tempfile.TemporaryDirectory() as td:
            home=Path(td)/'pnpm-contract';shutil.copytree(ROOT/'cases/pnpm-v6-split-records-contract',home)
            p=home/'expected.json';data=read(p);edges=data['populations'][0]['record_dependencies']
            targets=[e for e in edges if 'benchmark-core@' in e['from']['pointer'] and 'benchmark-peer@' in e['to']['pointer']]
            self.assertEqual(len(targets),2);targets[0]['to'],targets[1]['to']=targets[1]['to'],targets[0]['to']
            p.write_text(json.dumps(data))
            with self.assertRaises(AssertionError):self.check(home)

    def test_pnpm_v9_controls_reject_different_faults(self):
        cases = ROOT/'cases'
        controls = [cases/f'pnpm-interactions-{index:02}-contract' for index in (1, 3, 13, 15)]
        cells = set()
        for home in controls:
            with self.subTest(case=home.name):
                self.check(home)
                row = read(home/'evidence/conditions.json')
                self.assertEqual((row['layout'], row['scope'], row['override']), ('single', 'prod', 'absent'))
                cells.add((row['peers'], row['alias']))
        self.assertEqual(cells, {(peers, alias) for peers in ('single', 'split')
                                 for alias in ('canonical', 'renamed')})

        data = read(controls[-1]/'expected.json')
        for fault in ('alias name', 'merged snapshots', 'wrong snapshot', 'missing edge'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as td:
                home = Path(td)/'pnpm-contract'
                shutil.copytree(controls[-1], home)
                changed = read(home/'expected.json')
                pop = changed['populations'][0]
                snapshots = [record for record in pop['source_records']
                             if '/benchmark-core@' in record['pointer']]
                self.assertEqual(len(snapshots), 2)
                first, second = (record['pointer'] for record in snapshots)
                edges = pop['record_dependencies']
                if fault == 'alias name':
                    package = next(p for p in pop['packages'] if p['name'] == 'benchmark-core')
                    package['name'] = 'chosen-core'
                elif fault == 'merged snapshots':
                    pop['source_records'].remove(snapshots[1])
                elif fault == 'wrong snapshot':
                    edge = next(e for e in edges if e['to']['pointer'] == first)
                    edge['to']['pointer'] = second
                else:
                    edge = next(e for e in edges if e['from']['pointer'] == first
                                and '/benchmark-leaf@' in e['to']['pointer'])
                    edges.remove(edge)
                if fault != 'alias name':
                    self.assertEqual(pop['packages'], data['populations'][0]['packages'])
                    self.assertEqual(pop['dependencies'], data['populations'][0]['dependencies'])
                (home/'expected.json').write_text(json.dumps(changed))
                with self.assertRaises(AssertionError):
                    self.check(home)

    def test_wrong_scope_label_fails(self):
        with tempfile.TemporaryDirectory() as td:
            home=Path(td)/'yarn-classic-contract';shutil.copytree(ROOT/'cases/yarn-classic-interactions-01-contract',home)
            p=home/'evidence/conditions.json';r=read(p);r['scope']='dev';p.write_text(json.dumps(r))
            with self.assertRaises(AssertionError):self.check(home)
