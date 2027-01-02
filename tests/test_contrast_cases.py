"""Keep each pair's changed condition and invariant claims explicit."""
import json
from pathlib import Path
import tomllib
import unittest
import xml.etree.ElementTree as ET

import yaml

from tools import verify_native

CASES = Path(__file__).resolve().parents[1] / 'cases'


def read(path):
    return json.loads(path.read_text())


def population(home):
    pop, = read(home/'expected.json')['populations']
    return pop


def status_records(status):
    # These minimized dpkg paragraphs have only single-line fields.
    return [dict(line.split(': ', 1) for line in block.splitlines())
            for block in status.strip().split('\n\n')]


class ContrastCases(unittest.TestCase):
    def test_berry_grouped_key_and_url_keep_distinct_incoming_edges(self):
        controls = []
        core = '@benchmark/core'
        grouped = f'{core}@npm:^1.0.0, {core}@npm:~1.2.0'
        url = 'https://archives.example.invalid/core-1.2.3.tgz'
        tarball = f'{core}@{url}'

        def pointer(key):
            return '/0/' + key.replace('~', '~0').replace('/', '~1')

        for variant, left, right in [('grouped', grouped, tarball), ('tarball', tarball, grouped)]:
            home = CASES/f'yarn-berry-left-{variant}-contract'
            manifest = (home/'input/package.json').read_bytes()
            lock = yaml.safe_load((home/'input/yarn.lock').read_text())
            app = lock['benchmark-app@workspace:.']
            self.assertEqual(json.loads(manifest)['devDependencies'], {core: '^1.0.0'})
            self.assertEqual(grouped.split(', ')[0], f"{core}@{app['dependencies'][core]}")
            self.assertEqual(lock[grouped]['resolution'], f'{core}@npm:1.2.3')
            self.assertEqual(lock[tarball]['resolution'], tarball)
            self.assertEqual(lock[grouped]['version'], lock[tarball]['version'])
            links = set()
            for side, target in [('left', left), ('right', right)]:
                parent = f'benchmark-{side}@npm:1.0.0'
                request = lock[parent].pop('dependencies')[core]
                self.assertEqual(f'{core}@{request}', target.split(', ')[-1])
                links.add((pointer(parent), pointer(target)))

            pop = population(home)
            records = {r['pointer']: (r['package'], r['declared_origins']) for r in pop['source_records']}
            self.assertEqual(records[pointer(grouped)], ('core', []))
            self.assertEqual(records[pointer(tarball)], ('core', [dict(kind='download_url', url=url)]))
            self.assertEqual({(e['from']['pointer'], e['to']['pointer']) for e in pop.pop('record_dependencies')},
                             links)
            controls.append((manifest, lock, pop))
        self.assertEqual(*controls)

    def test_pnpm_override_target_enters_inventory_with_a_direct_requirement(self):
        control = CASES/'pnpm-interactions-02-contract'
        changed = CASES/'pnpm-override-used-directly-contract'
        name, version = 'benchmark-unused', '7.0.0'
        key = f'{name}@{version}'
        url = f'https://archives.example.invalid/{name}-{version}.tgz'
        self.assertEqual((control/'input/pnpm-workspace.yaml').read_bytes(),
                         (changed/'input/pnpm-workspace.yaml').read_bytes())
        before, after = [read(home/'input/package.json') for home in (control, changed)]
        self.assertEqual(after['dependencies'].pop(name), version)
        self.assertEqual(before, after)
        before, after = [yaml.safe_load((home/'input/pnpm-lock.yaml').read_text()) for home in (control, changed)]
        self.assertEqual(after['importers']['.']['dependencies'].pop(name), dict(specifier=version, version=version))
        self.assertEqual(after['packages'].pop(key), {'resolution': {'tarball': url}})
        self.assertEqual(after['snapshots'].pop(key), {})
        self.assertEqual(before, after)

        absent, present = population(control), population(changed)
        excluded, = absent['forbidden_packages']
        package, = [p for p in present['packages'] if p not in absent['packages']]
        self.assertEqual((package['name'], package['version']), (excluded['name'], excluded['version']))
        self.assertEqual(present['root_dependencies'], absent['root_dependencies'] +
                         [dict(to=package['id'], scope='node', name='prod')])
        self.assertEqual(present['source_records'], absent['source_records'] + [
            dict(package=package['id'], input='input/pnpm-lock.yaml', pointer=f'/0/snapshots/{key}',
                 declared_origins=[dict(kind='download_url', url=url)])])
        self.assertEqual(present['dependencies'], absent['dependencies'])
        self.assertEqual(present['record_dependencies'], absent['record_dependencies'])

    def test_pnpm_bridge_follows_the_importers_peer_through_an_alias(self):
        controls = []
        for via, other in [('1.0.0', '2.0.0'), ('2.0.0', '1.0.0')]:
            home = CASES/f'pnpm-bridge-peer-v{via[0]}-contract'
            lock = yaml.safe_load((home/'input/pnpm-lock.yaml').read_text())
            importers = lock.pop('importers')
            root = importers['.']['dependencies']
            app = importers['packages/app']['dependencies']
            self.assertEqual(set(root), {'benchmark-bridge', 'benchmark-peer'})
            self.assertEqual(set(app), {'@benchmark/core', 'benchmark-peer'})
            for deps, version in [(root, via), (app, other)]:
                self.assertEqual(deps['benchmark-peer'], dict(specifier=version, version=version))
            bridge = 'benchmark-bridge@' + root['benchmark-bridge']['version']
            self.assertEqual(bridge, f'benchmark-bridge@1.0.0(benchmark-peer@{via})')
            self.assertEqual(app['@benchmark/core']['version'], f'1.2.3(benchmark-peer@{other})')
            snapshots = lock['snapshots']
            chosen = snapshots[bridge]['dependencies']['chosen-core']
            self.assertEqual(chosen, f'@benchmark/core@1.2.3(benchmark-peer@{via})')
            self.assertEqual(snapshots[bridge]['transitivePeerDependencies'], ['benchmark-peer'])

            def pointer(key):
                return '/0/snapshots/' + key.replace('/', '~1')

            links = {(pointer(bridge), pointer(chosen))}
            for version in (via, other):
                peer = 'benchmark-peer@' + version
                core = f'@benchmark/core@1.2.3({peer})'
                self.assertEqual(snapshots[core]['dependencies'], {'benchmark-peer': version})
                links.add((pointer(core), pointer(peer)))
            pop = population(home)
            self.assertCountEqual(pop['root_dependencies'], [
                dict(to=p['id'], scope='node', name='prod') for p in pop['packages']])
            self.assertEqual({r['pointer'] for r in pop.pop('source_records')}, {pointer(k) for k in snapshots})
            self.assertEqual({(e['from']['pointer'], e['to']['pointer']) for e in pop.pop('record_dependencies')},
                             links)
            snapshots.pop(bridge)
            controls.append((lock, pop))
        self.assertEqual(*controls)

    def test_go_checksum_history_alone_does_not_declare_a_dependency(self):
        control = CASES/'go-interactions-04-contract'
        changed = CASES/'go-sum-required-module-contract'
        name, version = 'modules.example.invalid/benchmark-unused', 'v1.8.0'
        history = (control/'input/go.sum').read_bytes()
        self.assertEqual(history, (changed/'input/go.sum').read_bytes())
        self.assertEqual(history.split()[:2], [name.encode(), version.encode()])
        original = (control/'input/go.mod').read_text()
        self.assertNotIn(name, original)
        self.assertEqual((changed/'input/go.mod').read_text(),
                         original.replace('\n)\n', f'\n {name} {version}\n)\n', 1))

        before, after = population(control), population(changed)
        self.assertEqual(after['packages'], before['packages'] +
                         [dict(id='history', name=name, version=version, declared_origins=[])])
        self.assertEqual(after['root_dependencies'], before['root_dependencies'] +
                         [dict(to='history', scope='go', name='direct')])
        self.assertEqual(before['forbidden_packages'], [dict(name=name, version=version)] +
                         after['forbidden_packages'])
        self.assertTrue(after['forbidden_packages'])
        for field in ('metrics', 'dependencies', 'replacements'):
            self.assertEqual(before[field], after[field])

    def test_go_workspace_indirect_marker_belongs_to_one_version(self):
        controls = []
        for direct in ('lower', 'higher'):
            home = CASES/f'go-workspace-{direct}-direct-contract'
            work = (home/'input/go.work').read_text()
            members = work.split('use (')[1].split(')')[0].split()
            self.assertEqual(members, ['./a', './b'])
            pop = population(home)
            packages = {pkg['id']: pkg for pkg in pop['packages']}
            self.assertEqual({pkg['name'] for pkg in packages.values()}, {'modules.example.invalid/benchmark-core'})
            modules = []
            for member, key, version in zip(members, ('lower', 'higher'), ('v1.2.3', 'v1.4.0'), strict=True):
                mod = (home/'input'/member/'go.mod').read_text()
                self.assertEqual(packages[key]['version'], version)
                requirement = f"require {packages[key]['name']} {version}"
                self.assertEqual(mod.splitlines()[-1], requirement if key == direct else requirement + ' // indirect')
                modules.append(mod.replace(' // indirect', ''))
            self.assertEqual(pop.pop('root_dependencies'), [dict(to=direct, scope='go', name='direct')])
            controls.append((work, modules, pop))
        self.assertEqual(*controls)

    def test_installed_gemspec_scope_changes_only_the_runtime_edge(self):
        before = CASES/'gem-installed-compatibility-contract'
        after = CASES/'gem-installed-development-only-contract'
        paths = [p.relative_to(before/'input') for p in (before/'input').rglob('*.gemspec')]
        self.assertEqual(set(paths), {p.relative_to(after/'input') for p in (after/'input').rglob('*.gemspec')})
        for path in paths:
            original = (before/'input'/path).read_text()
            if path.name.startswith('bench-reader-'):
                self.assertEqual(original.count('add_runtime_dependency('), 1)
                original = original.replace('add_runtime_dependency(', 'add_development_dependency(')
            self.assertEqual((after/'input'/path).read_text(), original)
        runtime, development = population(before), population(after)
        self.assertEqual(runtime.pop('dependencies'), [
            {'from': 'bench-reader', 'to': 'bench-codec', 'relationship': 'depends_on'}])
        self.assertEqual(development.pop('dependencies'), [])
        self.assertEqual(runtime['packages'], development['packages'])
        self.assertEqual(runtime['metrics'], development['metrics'])

    def test_bundler_each_gem_uses_its_own_remote(self):
        controls = []
        for first, second in [('east', 'west'), ('west', 'east')]:
            home = CASES/f'bundler-core-{first}-contract'
            lock = (home/'input/Gemfile.lock').read_text()
            pop = population(home)
            packages = {pkg['id']: pkg for pkg in pop['packages']}
            core, leaf = packages['core'], packages['leaf']
            blocks = lock.split('\n\n')[:2]
            for pkg, registry, block in zip((core, leaf), (first, second), blocks, strict=True):
                url = f'https://{registry}.example.invalid/'
                self.assertEqual(block.splitlines()[:4], [
                    'GEM', f'  remote: {url}', '  specs:', f"    {pkg['name']} ({pkg['version']})"])
                self.assertEqual(pkg.pop('declared_origins'), [dict(kind='declared_registry', url=url)])
                lock = lock.replace(url, '<registry>')
            self.assertEqual(blocks[0].splitlines()[4:], [f"      {leaf['name']} (= {leaf['version']})"])
            self.assertEqual(pop['dependencies'], [{'from': 'core', 'to': 'leaf', 'relationship': 'depends_on'}])
            controls.append((lock, pop))
        self.assertEqual(*controls)

    def test_bundler_switches_only_the_exact_direct_version(self):
        controls = []
        for i, version in enumerate(('1.2.3', '2.0.0'), 1):
            home = CASES/f'bundler-direct-core-v{i}-contract'
            lock = (home/'input/Gemfile.lock').read_text()
            before, declaration = lock.split('\nDEPENDENCIES\n')
            roots, after = declaration.split('\nBUNDLED WITH\n')
            self.assertEqual(roots, f'  benchmark-core (= {version})\n')
            pop = population(home)
            root, = pop.pop('root_dependencies')
            packages = {p['id']: p for p in pop['packages']}
            self.assertEqual((packages[root['to']]['name'], packages[root['to']]['version']),
                             ('benchmark-core', version))
            self.assertEqual((root['scope'], root['name']), ('bundler', 'declared'))
            self.assertEqual(pop['dependencies'], [])
            controls.append((before, after, pop))
        self.assertEqual(*controls)

    def test_uv_platform_indexes_swap_only_record_origins(self):
        markers = ["sys_platform == 'win32'", "sys_platform != 'win32'"]
        controls = []
        for first, second in [('alpha', 'beta'), ('beta', 'alpha')]:
            home = CASES/f'uv-windows-index-{first}-contract'
            manifest = tomllib.loads((home/'input/pyproject.toml').read_text())
            lock = tomllib.loads((home/'input/uv.lock').read_text())
            pop = population(home)
            pkg, = pop['packages']
            self.assertEqual(manifest['project']['dependencies'], [f"{pkg['name']}=={pkg['version']}"])
            indexes = {i['name']: i['url'] for i in manifest['tool']['uv']['index'] if i['explicit']}
            self.assertEqual(len(set(indexes.values())), 2)
            self.assertEqual({o['url'] for o in pkg['declared_origins']}, set(indexes.values()))
            self.assertEqual(lock['resolution-markers'], markers)
            root, *entries = lock['package']
            sources = manifest['tool']['uv']['sources'][pkg['name']]
            records = {r['pointer']: r for r in pop.pop('source_records')}
            self.assertEqual(set(records), {'/package/1', '/package/2'})
            branches = zip((first, second), markers, sources, root['dependencies'], entries, strict=True)
            for i, (index, marker, source, dep, row) in enumerate(branches, 1):
                self.assertEqual(source.pop('index'), index)
                self.assertEqual(source['marker'], marker)
                self.assertEqual(dep['marker'], marker)
                self.assertEqual(row['resolution-markers'], [marker])
                for item in (dep, row):
                    self.assertEqual((item['name'], item['version']), (pkg['name'], pkg['version']))
                    self.assertEqual(item.pop('source'), {'registry': indexes[index]})
                record = records[f'/package/{i}']
                self.assertEqual((record['input'], record['package']), ('input/uv.lock', pkg['id']))
                self.assertEqual(record['declared_origins'], [dict(kind='declared_registry', url=indexes[index])])
            controls.append((manifest, lock, pop))
        self.assertEqual(*controls)

    def test_uv_tools_keeps_extra_and_group_distinct(self):
        controls = []
        for kind, section in [('extra', 'optional-dependencies'), ('group', 'dev-dependencies')]:
            home = CASES/f'uv-tools-{kind}-contract'
            manifest = tomllib.loads((home/'input/pyproject.toml').read_text())
            lock = tomllib.loads((home/'input/uv.lock').read_text())
            root, core = lock['package']
            requirements = (manifest['project'].pop('optional-dependencies') if kind == 'extra'
                            else manifest.pop('dependency-groups'))
            self.assertEqual(requirements, {'tools': [f"{core['name']}=={core['version']}"]})
            self.assertEqual(root.pop(section), {'tools': [{'name': core['name']}]})
            pop = population(home)
            pkg, = pop['packages']
            self.assertEqual((pkg['name'], pkg['version']), (core['name'], core['version']))
            self.assertEqual(pop.pop('root_dependencies'), [dict(to=pkg['id'], scope=kind, name='tools')])
            controls.append((manifest, lock, pop))
        self.assertEqual(*controls)

    def test_npm_sibling_lock_cannot_override_shrinkwrap(self):
        control = CASES/'npm-shrinkwrap-contract'
        home = CASES/'npm-shrinkwrap-precedence-contract'
        chosen = home/'input/npm-shrinkwrap.json'
        self.assertEqual(chosen.read_bytes(), (control/'input/npm-shrinkwrap.json').read_bytes())
        self.assertEqual(verify_native.npm_locks(home/'input'), [chosen])
        selected = read(chosen)
        ignored = read(home/'input/package-lock.json')
        location = 'node_modules/benchmark-core'
        record = selected['packages'].pop(location)
        other = ignored['packages'].pop(location)
        self.assertEqual(selected, ignored)
        for key in ('version', 'resolved'):
            self.assertNotEqual(record[key], other[key])
        pop = population(home)
        pkg, = pop['packages']
        self.assertEqual((pkg['name'], pkg['version'], pkg['declared_distribution_url']),
                         ('benchmark-core', record['version'], record['resolved']))
        original = population(control)
        self.assertEqual(dict(pop, coverage=original['coverage'], evidence=original['evidence']), original)

    def test_npm_lock_selection_controls_change_only_the_named_factors(self):
        def inputs(case):
            return CASES/case/'input'

        conflicting = inputs('npm-shrinkwrap-precedence-contract')
        baseline = inputs('npm-package-lock-only-precedence-control-contract')
        same = inputs('npm-shrinkwrap-agreeing-lock-contract')
        coherent = inputs('npm-shrinkwrap-manifest-precedence-contract')
        ordinary = conflicting/'package-lock.json'
        shrinkwrap = conflicting/'npm-shrinkwrap.json'
        self.assertEqual((baseline/ordinary.name).read_bytes(), ordinary.read_bytes())
        self.assertEqual(verify_native.npm_locks(baseline), [baseline/ordinary.name])
        for filename in (ordinary.name, shrinkwrap.name):
            self.assertEqual((same/filename).read_bytes(), shrinkwrap.read_bytes())
        self.assertEqual(verify_native.npm_locks(same), [same/shrinkwrap.name])
        manifest = read(coherent/'package.json')
        versions = []
        for filename in (shrinkwrap.name, ordinary.name):
            lock = read(coherent/filename)
            self.assertEqual(lock['packages']['']['dependencies'], manifest['dependencies'])
            versions.append(lock['packages']['node_modules/benchmark-core']['version'])
        self.assertEqual(manifest['dependencies'], {'benchmark-core': '^1.0.0'})
        self.assertEqual(versions, ['1.2.3', '1.3.0'])
        self.assertEqual(verify_native.npm_locks(coherent), [coherent/shrinkwrap.name])

    def test_apk_versioned_provide_preserves_the_physical_edge(self):
        controls = []
        for variant in ('direct', 'virtual'):
            home = CASES/f'apk-{variant}-dependency-contract'
            data = (home/'input/lib/apk/db/installed').read_text()
            # Each field occurs at most once in these two v2 database records.
            core, leaf = [dict(line.split(':', 1) for line in block.splitlines())
                          for block in data.strip().split('\n\n')]
            real = (leaf['P'], leaf['V'])
            provided = tuple(leaf['p'].split('='))
            self.assertNotEqual(real[0], provided[0])
            self.assertNotEqual(real[1], provided[1])
            required = tuple(core.pop('D').split('='))
            self.assertEqual(required, real if variant == 'direct' else provided)

            pop = population(home)
            self.assertTrue({'dependency_edges', 'forbidden_packages'} <= set(pop['metrics']))
            packages = {p['id']: (p['name'], p['version']) for p in pop['packages']}
            source = core['P'], core['V']
            self.assertCountEqual(packages.values(), [source, real])
            self.assertEqual(pop['forbidden_packages'], [dict(name=provided[0], version=provided[1])])
            self.assertEqual([(packages[e['from']], packages[e['to']]) for e in pop['dependencies']],
                             [(source, real)])
            controls.append(((home/'input/etc/os-release').read_bytes(), core, leaf, pop))
        self.assertEqual(*controls)

    def test_nuget_direct_leaf_adds_only_a_framework_root(self):
        controls = []
        for kind in ('Transitive', 'Direct'):
            home = CASES/f'nuget-leaf-{kind.lower()}-contract'
            lock = read(home/'input/packages.lock.json')
            target = lock['dependencies']['net8.0']
            pop = population(home)
            self.assertTrue({'root_dependencies', 'dependency_edges'} <= set(pop['metrics']))
            ids = {p['name']: p['id'] for p in pop['packages']}
            self.assertEqual({p['name']: p['version'] for p in pop['packages']},
                             {k.lower(): p['resolved'] for k, p in target.items()})
            self.assertCountEqual(pop.pop('root_dependencies'),
                                  [dict(to=ids[k.lower()], scope='nuget', name='net8.0')
                                   for k, p in target.items() if p['type'] == 'Direct'])
            leaf = target['Benchmark.Leaf']
            self.assertEqual(target['Benchmark.Core']['type'], 'Direct')
            self.assertEqual(target['Benchmark.Core']['dependencies'], {'benchmark.leaf': leaf['resolved']})
            edge, = pop['dependencies']
            self.assertEqual((edge['from'], edge['to']), (ids['benchmark.core'], ids['benchmark.leaf']))
            self.assertEqual(leaf.pop('type'), kind)
            self.assertEqual(leaf.pop('requested', None), '[2.0.0, )' if kind == 'Direct' else None)
            controls.append((lock, pop))
        self.assertEqual(*controls)

    def test_composer_exact_requirement_selects_one_advertised_version(self):
        self.check_composer_links('lock', [('provide', 'provide'), ('replace', 'replace')])

    def test_composer_self_version_matches_only_the_replacing_release(self):
        self.check_composer_links('self-version', [('match', 'replace'), ('miss', 'provide')])

    def test_composer_concrete_record_satisfies_the_same_api_requirement(self):
        control = CASES/'composer-self-version-miss-contract'
        changed = CASES/'composer-concrete-api-contract'
        before, after = [read(home/'input/composer.lock') for home in (control, changed)]
        provider = before['packages'][1]
        version = provider['provide']['benchmark/api']
        self.assertEqual(before['packages'][0]['require'], {'benchmark/api': version})
        self.assertEqual(after['packages'][1], dict(name='benchmark/api', version=version, type=provider['type']))
        after['packages'][1] = provider
        self.assertEqual(before, after)

        left, right = population(control), population(changed)
        self.assertEqual(right['metrics'], left['metrics'])
        self.assertEqual(right['packages'], [
            dict(id='api', name='benchmark/api', version=version) if p['name'] == provider['name'] else p
            for p in left['packages']])
        self.assertEqual(right['dependencies'], [dict(left['dependencies'][0], to='api')])
        released = dict(name='benchmark/api', version=version)
        self.assertEqual(left['forbidden_packages'], [released] + right['forbidden_packages'])
        self.assertEqual(right['forbidden_packages'], [
            dict(name='benchmark/api', version=before['packages'][2]['version'])])

    def check_composer_links(self, pair, variants):
        controls = []
        for variant, kind in variants:
            home = CASES/f'composer-{pair}-{variant}-contract'
            lock = read(home/'input/composer.lock')
            releases = {p['name']: p for p in lock['packages']}
            required = releases['benchmark/core'].pop('require')['benchmark/api']
            offers = {key: (p['name'], p[key]['benchmark/api'])
                      for p in releases.values() for key in ('provide', 'replace') if key in p}
            if pair == 'self-version':
                fork, constraint = offers['replace']
                self.assertEqual(constraint, 'self.version')
                offers['replace'] = fork, releases[fork]['version']
            else:
                self.assertNotIn(required, {p['version'] for p in releases.values()})
            self.assertEqual([key for key, (_, v) in offers.items() if v == required], [kind])

            pop = population(home)
            self.assertTrue({'dependency_edges', 'forbidden_packages'} <= set(pop['metrics']))
            names = {p['id']: p['name'] for p in pop['packages']}
            self.assertEqual({p['name']: p['version'] for p in pop['packages']},
                             {n: p['version'] for n, p in releases.items()})
            self.assertCountEqual(pop['forbidden_packages'], [dict(name='benchmark/api', version=v)
                                                             for _, v in offers.values()])
            edge, = pop.pop('dependencies')
            self.assertEqual((names[edge['from']], names[edge['to']]), ('benchmark/core', offers[kind][0]))
            controls.append((lock, pop))
        self.assertEqual(*controls)

    def test_poetry_optional_group_keeps_its_own_direct_roots(self):
        controls = []
        for direct in ('lint', 'test'):
            home = CASES/f'poetry-{direct}-direct-leaf-contract'
            manifest = tomllib.loads((home/'input/pyproject.toml').read_text())
            self.assertEqual(manifest['tool']['poetry']['group'], {'lint': {'optional': True}})
            lock = (home/'input/poetry.lock').read_bytes()
            core, leaf = tomllib.loads(lock.decode())['package']
            for pkg in (core, leaf):
                self.assertEqual(pkg['groups'], ['lint', 'test'])
            self.assertEqual(core['dependencies'], {leaf['name']: '==' + leaf['version']})
            groups = manifest['dependency-groups']
            self.assertEqual(groups[direct].pop(), f"{leaf['name']}=={leaf['version']}")
            self.assertEqual(groups, {g: [f"{core['name']}=={core['version']}"] for g in ('lint', 'test')})
            pop = population(home)
            self.assertEqual({p['id']: (p['name'], p['version']) for p in pop['packages']},
                             {'core': (core['name'], core['version']), 'leaf': (leaf['name'], leaf['version'])})
            self.assertEqual(pop['dependencies'], [{'from': 'core', 'to': 'leaf', 'relationship': 'depends_on'}])
            self.assertCountEqual(pop.pop('root_dependencies'), [
                dict(to='core', scope='group', name='lint'), dict(to='core', scope='group', name='test'),
                dict(to='leaf', scope='group', name=direct)])
            controls.append((manifest, lock, pop))
        self.assertEqual(*controls)

    def test_poetry_git_branches_swap_only_resolved_revisions(self):
        controls = []
        url = 'https://code.example.invalid/core.git'
        for stable, other in [('a', 'b'), ('b', 'a')]:
            home = CASES/f'poetry-stable-revision-{stable}-contract'
            manifest = (home/'input/pyproject.toml').read_bytes()
            declarations = tomllib.loads(manifest.decode())['tool']['poetry']['dependencies']
            lock = tomllib.loads((home/'input/poetry.lock').read_text())
            pop = population(home)
            pkg, = pop['packages']
            records = {r['pointer']: r for r in pop.pop('source_records')}
            self.assertEqual(set(records), {'/package/0', '/package/1'})
            self.assertCountEqual(pkg['declared_origins'], [
                dict(kind='vcs', url=url, revision=letter*40) for letter in ('a', 'b')])
            branches = [('stable', '<', stable), ('next', '>=', other)]
            rows = zip(branches, declarations[pkg['name']], lock['package'], strict=True)
            for i, ((branch, op, letter), dep, row) in enumerate(rows):
                self.assertEqual(dep, dict(git=url, branch=branch, python=op+'3.12'))
                self.assertEqual(row['markers'], f"python_version {op} '3.12'")
                self.assertEqual((row['name'], row['version']), (pkg['name'], pkg['version']))
                self.assertEqual(row['source'].pop('resolved_reference'), letter*40)
                self.assertEqual(row['source'], dict(type='git', url=url, reference=branch))
                record = records[f'/package/{i}']
                self.assertEqual((record['input'], record['package']), ('input/poetry.lock', pkg['id']))
                self.assertEqual(record['declared_origins'], [dict(kind='vcs', url=url, revision=letter*40)])
            controls.append((manifest, lock, pop))
        self.assertEqual(*controls)

    def test_poetry_includes_change_direct_roots_with_identical_lock_groups(self):
        controls = []
        for variant, included in [('transitive', ['lint']), ('direct', ['lint', 'test'])]:
            home = CASES/f'poetry-include-{variant}-contract'
            manifest = tomllib.loads((home/'input/pyproject.toml').read_text())
            groups = manifest['tool']['poetry']['group']
            self.assertEqual(groups.pop('check'), {'include-groups': included})
            direct = {}
            for group, fields in groups.items():
                (name, pin), = fields['dependencies'].items()
                self.assertTrue(pin.startswith('=='))
                direct[group] = name, pin[2:]
            core, leaf = direct['lint'], direct['test']
            lock = (home/'input/poetry.lock').read_bytes()
            records = {(p['name'], p['version']): p for p in tomllib.loads(lock.decode())['package']}
            self.assertEqual(set(records), {core, leaf})
            self.assertEqual(records[core]['dependencies'], {leaf[0]: '==' + leaf[1]})
            self.assertEqual(set(records[core]['groups']), {'check', 'lint'})
            self.assertEqual(set(records[leaf]['groups']), {'check', 'lint', 'test'})
            self.assertTrue(all('source' not in p for p in records.values()))

            pop = population(home)
            self.assertTrue({'dependency_edges', 'root_dependencies', 'declared_origins'} <= set(pop['metrics']))
            self.assertTrue(all(p['declared_origins'] == [] for p in pop['packages']))
            ids = {p['id']: (p['name'], p['version']) for p in pop['packages']}
            self.assertEqual(set(ids.values()), set(records))
            self.assertEqual([(ids[e['from']], ids[e['to']]) for e in pop['dependencies']], [(core, leaf)])
            roots = [(ids[r['to']], r['scope'], r['name']) for r in pop.pop('root_dependencies')]
            expected = [(coord, 'group', group) for group, coord in direct.items()]
            self.assertCountEqual(roots, expected + [(direct[g], 'group', 'check') for g in included])
            controls.append((manifest, lock, pop))
        self.assertEqual(*controls)

    def test_pyproject_include_changes_only_the_check_group_target(self):
        controls = []
        for included in ['base', 'qa']:
            home = CASES/f'pyproject-include-{included}-contract'
            manifest = tomllib.loads((home/'input/pyproject.toml').read_text())
            groups = manifest['dependency-groups']
            self.assertEqual(groups.pop('check'), [{'include-group': included}])
            self.assertEqual(set(groups), {'base', 'qa'})
            requirements = {}
            for group, entries in groups.items():
                requirement, = entries
                name, version = requirement.split('==')
                requirements[group] = (name, version)

            pop = population(home)
            self.assertIn('root_dependencies', pop['metrics'])
            ids = {p['id']: (p['name'], p['version']) for p in pop['packages']}
            self.assertEqual(set(ids.values()), set(requirements.values()))
            requirements['check'] = requirements[included]
            self.assertCountEqual([(ids[r['to']], r['scope'], r['name']) for r in pop.pop('root_dependencies')],
                                  [(coord, 'group', group) for group, coord in requirements.items()])
            controls.append((manifest, pop))
        self.assertEqual(*controls)

    def test_cargo_optional_alias_selects_a_specific_version(self):
        controls = []
        for variant, optional in [('lower', 'core_one'), ('higher', 'core_two')]:
            home = CASES/f'cargo-alias-{variant}-optional-contract'
            manifest = tomllib.loads((home/'input/Cargo.toml').read_text())
            lock = (home/'input/Cargo.lock').read_bytes()
            app, *crates = tomllib.loads(lock.decode())['package']
            deps = manifest['dependencies']
            self.assertEqual(set(deps), {'core_one', 'core_two'})
            self.assertIs(deps[optional].pop('optional'), True)
            locked = {(c['name'], c['version']) for c in crates}
            self.assertEqual(locked, {('benchmark-core', '1.2.3'), ('benchmark-core', '2.4.0')})
            self.assertCountEqual(app['dependencies'], [f'{n} {v}' for n, v in locked])
            pop = population(home)
            ids = {(p['name'], p['version']): p['id'] for p in pop['packages']}
            self.assertEqual(set(ids), locked)
            roots = []
            for alias, version in [('core_one', '1.2.3'), ('core_two', '2.4.0')]:
                self.assertEqual(deps[alias], dict(package='benchmark-core', version='=' + version))
                roots.append(dict(to=ids['benchmark-core', version], scope='cargo',
                                  name='optional' if alias == optional else 'normal'))
            self.assertCountEqual(pop.pop('root_dependencies'), roots)
            controls.append((manifest, lock, pop))
        self.assertEqual(*controls)

    def test_cargo_member_inherits_only_the_dependency_it_uses(self):
        controls = []
        for variant in ['direct', 'inherited']:
            home = CASES/f'cargo-workspace-{variant}-contract'
            workspace = (home/'input/Cargo.toml').read_bytes()
            lock = (home/'input/Cargo.lock').read_bytes()
            ws = tomllib.loads(workspace.decode())['workspace']
            self.assertEqual(ws['members'], ['app'])
            available = ws['dependencies']
            self.assertEqual(set(available), {'benchmark-core', 'benchmark-unused'})
            member = tomllib.loads((home/'input/app/Cargo.toml').read_text())
            (name, spec), = member.pop('dependencies').items()
            self.assertEqual(name, 'benchmark-core')
            if variant == 'inherited':
                self.assertEqual(spec, {'workspace': True})
                spec = available[name]
            self.assertEqual(spec, '=1.0.0')

            project, external = tomllib.loads(lock.decode())['package']
            self.assertEqual(project['name'], member['package']['name'])
            self.assertEqual(project['dependencies'], [name])
            self.assertEqual((external['name'], external['version']), (name, spec[1:]))
            pop = population(home)
            self.assertIn('root_dependencies', pop['metrics'])
            self.assertIn('forbidden_packages', pop['metrics'])
            self.assertEqual(len(pop['packages']), 1)
            pkg, = pop['packages']
            self.assertEqual((pkg['name'], pkg['version']), (name, external['version']))
            self.assertEqual(pop['root_dependencies'], [dict(to=pkg['id'], scope='cargo', name='normal')])
            unused = available['benchmark-unused'].removeprefix('=')
            self.assertEqual(pop['forbidden_packages'], [dict(name='benchmark-unused', version=unused)])
            controls.append((workspace, member, lock, pop))
        self.assertEqual(*controls)

    def test_cargo_switching_workspace_pin_changes_the_locked_root_and_exclusion(self):
        control = CASES/'cargo-workspace-inherited-contract'
        changed = CASES/'cargo-workspace-unused-inherited-contract'
        root = (control/'input/Cargo.toml').read_bytes()
        self.assertEqual(root, (changed/'input/Cargo.toml').read_bytes())
        pins = tomllib.loads(root.decode())['workspace']['dependencies']
        controls = []
        for home, selected, absent in (
            (control, 'benchmark-core', 'benchmark-unused'),
            (changed, 'benchmark-unused', 'benchmark-core'),
        ):
            member = tomllib.loads((home/'input/app/Cargo.toml').read_text())
            self.assertEqual(member.pop('dependencies'), {selected: {'workspace': True}})
            lock = tomllib.loads((home/'input/Cargo.lock').read_text())
            project, external = lock.pop('package')
            version = pins[selected].removeprefix('=')
            self.assertEqual(project.pop('dependencies'), [selected])
            self.assertEqual((external.pop('name'), external.pop('version')), (selected, version))
            pop = population(home)
            package, = pop['packages']
            self.assertEqual((package['name'], package['version']), (selected, version))
            self.assertEqual(pop['root_dependencies'], [dict(to=package['id'], scope='cargo', name='normal')])
            self.assertEqual(pop['forbidden_packages'], [dict(name=absent, version=pins[absent].removeprefix('='))])
            controls.append((member, lock, project, external, pop['metrics'], pop['dependencies'],
                             package['declared_origins']))
        self.assertEqual(*controls)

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

    def test_npm_adding_the_exact_locked_target_completes_the_existing_edge(self):
        control = CASES/'npm-interactions-06-contract'
        changed = CASES/'npm-missing-exact-target-locked-contract'
        self.assertEqual((control/'input/package.json').read_bytes(), (changed/'input/package.json').read_bytes())
        before, after = [read(home/'input/package-lock.json') for home in (control, changed)]
        parent = 'node_modules/benchmark-left'
        name = 'benchmark-absent'
        version = before['packages'][parent]['dependencies'][name]
        location = f'{parent}/node_modules/{name}'
        added = after['packages'].pop(location)
        self.assertEqual(added['version'], version)
        self.assertEqual(before, after)

        left, right = population(control), population(changed)
        self.assertEqual(left['forbidden_packages'], [dict(name=name, version=version)])
        self.assertEqual(right['metrics'], [field for field in left['metrics'] if field != 'forbidden_packages'])
        self.assertNotIn('forbidden_packages', right)
        package, = [p for p in right['packages'] if p not in left['packages']]
        origin = dict(kind='download_url', url=added['resolved'])
        self.assertEqual(package, dict(id='p5', name=name, version=version, declared_origins=[origin]))
        self.assertEqual(right['packages'], left['packages'] + [package])
        self.assertEqual(right['dependencies'], left['dependencies'] +
                         [{'from': 'p1', 'to': package['id'], 'relationship': 'depends_on'}])
        pointer = '/packages/' + location.replace('/', '~1')
        self.assertEqual(right['source_records'], left['source_records'] + [
            dict(package=package['id'], input='input/package-lock.json', pointer=pointer, declared_origins=[origin])])

    def test_npm_peer_changes_only_the_plugin_edge(self):
        results = []
        for variant, field in [('regular', 'dependencies'), ('peer', 'peerDependencies')]:
            home = CASES/f'npm-host-{variant}-contract'
            lock = read(home/'input/package-lock.json')
            plugin = lock['packages']['node_modules/benchmark-plugin']
            self.assertEqual(plugin.pop(field), {'benchmark-host': '1.0.0'})
            pop = population(home)
            self.assertIn('dependency_edges', pop['metrics'])
            self.assertIn('root_dependencies', pop['metrics'])
            self.assertCountEqual(pop['root_dependencies'],
                                  [dict(to=p, scope='node', name='prod') for p in ('plugin', 'host')])
            edge = {'from': 'plugin', 'to': 'host', 'relationship': 'depends_on'}
            self.assertEqual(pop.pop('dependencies'), [edge] if variant == 'regular' else [])
            results.append((lock, pop))
        self.assertEqual(*results)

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

    def test_npm_pair_moves_one_git_source_between_equal_coordinates(self):
        results = []
        for side, other in [('left', 'right'), ('right', 'left')]:
            home = CASES/f'npm-record-git-{side}-contract'
            lock = read(home/'input/package-lock.json')
            packages = lock['packages']
            top = 'node_modules/benchmark-shared'
            nested = f'node_modules/benchmark-{side}/{top}'
            omitted = f'node_modules/benchmark-{other}/{top}'
            self.assertNotIn('resolved', packages[omitted])
            git = packages[nested].pop('resolved')
            self.assertEqual(packages[nested], packages[omitted])
            pop = population(home)
            shared, = [p for p in pop['packages'] if p['name'] == 'benchmark-shared']
            download, vcs = shared['declared_origins']
            self.assertEqual(download, dict(kind='download_url', url=packages[top]['resolved']))
            self.assertEqual(vcs['kind'], 'vcs')
            self.assertEqual(git, 'git+{url}#{revision}'.format(**vcs))
            records = pop.pop('source_records')
            self.assertEqual(len(records), 5)
            origins = {r['pointer']: r['declared_origins'] for r in records if r['package'] == shared['id']}
            self.assertEqual(origins, {'/packages/' + key.replace('/', '~1'): values
                                       for key, values in [(top, [download]), (nested, [vcs]), (omitted, [])]})
            results.append((lock, pop))
        self.assertEqual(*results)

    def test_npm_record_reader_requires_the_empty_record_at_its_location(self):
        home = CASES/'npm-record-git-left-contract'
        other = population(CASES/'npm-record-git-right-contract')
        ids = {p['id']: (p['name'], p['version']) for p in other['packages']}
        records = set()
        for r in other['source_records']:
            sources = [(o['kind'], o['url'], o.get('revision')) for o in r['declared_origins']]
            records.add((r['input'], r['pointer'], ids[r['package']], sources[0] if sources else None))
        with self.assertRaisesRegex(ValueError, 'source records'):
            verify_native.check(home, 'npm', set(ids.values()), direct=None, records=records)
        same = CASES/'npm-record-git-right-contract'
        verify_native.check(same, 'npm', set(ids.values()), direct=None, records=records)
        missing = {r for r in records if r[2] != ids['shared'] or r[3] is not None}
        with self.assertRaisesRegex(ValueError, 'source records'):
            verify_native.check(same, 'npm', set(ids.values()), direct=None, records=missing)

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

    def test_dpkg_provides_does_not_add_an_installed_package(self):
        control = CASES/'dpkg-epoch-status-contract'
        home = CASES/'dpkg-versioned-provides-contract'
        self.assertEqual((control/'input/etc/os-release').read_bytes(), (home/'input/etc/os-release').read_bytes())
        path = 'input/var/lib/dpkg/status'
        status = (home/path).read_text()
        provides = 'Provides: benchmark-virtual (= 1.0)\n'
        self.assertEqual(status.count(provides), 1)
        self.assertEqual(status.replace(provides, ''), (control/path).read_text())

        records = status_records(status)
        provider, = [r for r in records if 'Provides' in r]
        self.assertEqual(provider['Package'], 'benchmark-leaf')
        installed = {(r['Package'], r['Version']) for r in records if r['Status'] == 'install ok installed'}
        pop = population(home)
        self.assertEqual({(p['name'], p['version']) for p in pop['packages']}, installed)
        original = population(control)
        self.assertCountEqual(pop.pop('forbidden_packages'), original.pop('forbidden_packages') +
                              [dict(name='benchmark-virtual', version='1.0')])
        self.assertEqual(dict(pop, coverage=original['coverage']), original)

    def test_dpkg_exact_virtual_dependency_keeps_the_physical_edge(self):
        control = CASES/'dpkg-versioned-provides-contract'
        home = CASES/'dpkg-virtual-dependency-contract'
        self.assertEqual((control/'input/etc/os-release').read_bytes(), (home/'input/etc/os-release').read_bytes())
        path = 'input/var/lib/dpkg/status'
        status = (home/path).read_text()
        self.assertEqual(status.replace('Depends: benchmark-virtual (= 1.0)', 'Depends: benchmark-leaf (>= 2.0)'),
                         (control/path).read_text())
        installed = [r for r in status_records(status) if r['Status'] == 'install ok installed']
        core, = [r for r in installed if 'Depends' in r]
        self.assertEqual(core['Depends'], 'benchmark-virtual (= 1.0)')
        provider, = [r for r in installed if r.get('Provides') == core['Depends']]
        self.assertNotEqual(provider['Version'], '1.0')

        pop = population(home)
        coords = {p['id']: (p['name'], p['version']) for p in pop['packages']}
        self.assertEqual([(coords[e['from']], coords[e['to']]) for e in pop['dependencies']],
                         [((core['Package'], core['Version']), (provider['Package'], provider['Version']))])
        original = population(control)
        self.assertEqual(dict(pop, coverage=original['coverage']), original)

    def test_go_version_specific_replacement_must_match_the_requirement(self):
        results = []
        core = 'modules.example.invalid/benchmark-core'
        for variant, old, target, version in [
                ('over', 'v1.2.3', 'benchmark-exact', 'v1.5.0'),
                ('miss', 'v1.2.4', 'benchmark-fallback', 'v1.4.0')]:
            home = CASES/f'go-exact-{variant}-fallback-contract'
            mod = (home/'input/go.mod').read_text()
            self.assertIn(f'require {core} v1.2.3\n', mod)
            specific = f'replace {core} {old} =>'
            self.assertEqual(mod.count(specific), 1)
            pop = population(home)
            self.assertIn('go_replacements', pop['metrics'])
            pkg, = pop['packages']
            self.assertEqual((pkg['name'], pkg['version']), (core, 'v1.2.3'))
            self.assertEqual(pop.pop('replacements'), [
                dict(package=pkg['id'], kind='module', target='modules.example.invalid/'+target, version=version)
            ])
            pop.pop('coverage')
            results.append((mod.replace(specific, f'replace {core} VERSION =>'), pop))
        self.assertEqual(*results)

    def test_maven_tree_leaf_moves_from_package_edge_to_runtime_root(self):
        trees = []
        for variant in ['resolved', 'direct-leaf']:
            home = CASES/f'maven-tree-{variant}-contract'
            tree = read(home/'input/dependency-tree.json')
            pop = population(home)
            self.assertIn('dependency_edges', pop['metrics'])
            self.assertIn('root_dependencies', pop['metrics'])
            ids = {p['id']: (p['name'], p['version']) for p in pop['packages']}
            packages, roots, edges = set(), set(), set()

            def visit(node, parent=None):
                coord = node['groupId'] + ':' + node['artifactId'], node['version']
                packages.add(coord)
                if parent is None:
                    roots.add((coord, 'maven', node['scope']))
                else:
                    edges.add((parent, coord))
                for child in node.get('children', []):
                    visit(child, coord)

            for child in tree['children']:
                visit(child)
            self.assertEqual(set(ids.values()), packages)
            self.assertEqual({(ids[e['from']], ids[e['to']]) for e in pop['dependencies']}, edges)
            self.assertEqual({(ids[e['to']], e['scope'], e['name']) for e in pop['root_dependencies']}, roots)
            trees.append(tree)

        nested, direct = trees
        mid, = [n for n in nested['children'] if n['artifactId'] == 'benchmark-mid']
        leaf, = mid.pop('children')
        self.assertEqual((leaf['artifactId'], leaf['scope']), ('benchmark-leaf', 'runtime'))
        nested['children'].append(leaf)
        self.assertEqual(nested, direct)

    def test_maven_project_management_overrides_a_matching_bom_import(self):
        default = CASES/'maven-local-bom-default-contract'
        override = CASES/'maven-local-bom-override-contract'
        self.assertEqual(self.check_bom_imports(default, ['benchmark-bom']),
                         self.check_bom_imports(override, ['benchmark-bom'], override=True))

    def test_maven_first_import_wins_without_local_management(self):
        alpha = CASES/'maven-bom-alpha-first-contract'
        beta = CASES/'maven-bom-beta-first-contract'
        self.assertEqual(self.check_bom_imports(alpha, ['alpha-bom', 'beta-bom']),
                         self.check_bom_imports(beta, ['beta-bom', 'alpha-bom']))

    def check_bom_imports(self, home, order, override=False):
        ns = {'': 'http://maven.apache.org/POM/4.0.0'}
        management = 'dependencyManagement/dependencies'

        def gav(node):
            return tuple(node.findtext(k, namespaces=ns) for k in ('groupId', 'artifactId', 'version'))

        def jar(node):
            self.assertIsNone(node.find('classifier', ns))
            self.assertIsNone(node.find('type', ns))
            group, artifact, version = gav(node)
            return group + ':' + artifact, version

        app = ET.parse(home/'input/pom.xml').getroot()
        self.assertEqual(app.findtext('repositories/repository/url', namespaces=ns),
                         'file://${project.basedir}/repo')
        dep, = app.findall('dependencies/dependency', ns)
        name, declared = jar(dep)
        self.assertIsNone(declared)
        self.assertIsNone(dep.find('scope', ns))
        entries = app.find(management, ns)
        if override:
            local = entries[-1]
            key, local_version = jar(local)
            self.assertEqual(key, name)
            entries.remove(local)
        imports = entries.findall('dependency', ns)
        self.assertEqual([gav(d)[1] for d in imports], order)
        remaining = set((home/'input/repo').rglob('*.pom'))
        files, excluded, versions = {}, set(), []
        for imported in imports:
            self.assertEqual(imported.findtext('type', namespaces=ns), 'pom')
            self.assertEqual(imported.findtext('scope', namespaces=ns), 'import')
            group, artifact, version = gav(imported)
            path = home/'input/repo'/group.replace('.', '/')/artifact/version/f'{artifact}-{version}.pom'
            self.assertIn(path, remaining)
            remaining.remove(path)
            files[artifact] = path.read_bytes()
            bom = ET.fromstring(files[artifact])
            self.assertEqual(gav(bom), gav(imported))
            self.assertEqual(bom.findtext('packaging', namespaces=ns), 'pom')
            managed = dict(jar(d) for d in bom.findall(management + '/dependency', ns))
            versions.append(managed.pop(name))
            excluded.add((group + ':' + artifact, version))
            excluded.update(managed.items())
        self.assertFalse(remaining)
        self.assertEqual(len(set(versions)), len(order))
        if override:
            self.assertNotIn(local_version, versions)
        pop = population(home)
        pkg, = pop['packages']
        self.assertEqual((pkg['name'], pkg.pop('version'), pkg['declared_origins']),
                         (name, local_version if override else versions[0], []))
        self.assertEqual(pop['root_dependencies'], [dict(to=pkg['id'], scope='maven', name='compile')])
        self.assertEqual(pop['dependencies'], [])
        self.assertEqual({(p['name'], p['version']) for p in pop['forbidden_packages']}, excluded)

        # Compare the rest of the inputs after normalizing the one intended difference.
        entries[:] = sorted(imports, key=gav)
        ET.indent(app)
        return files, ET.tostring(app), pop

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
