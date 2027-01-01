"""Checks on the projection from reader output to corpus claims."""
from io import BytesIO
import json
from pathlib import Path
import shutil
import tempfile
import tomllib
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools import verify_native


class OfflineReaderEvidence(unittest.TestCase):
    def test_conan_node_reference_changes_the_edge_without_changing_the_inventory(self):
        home = verify_native.CASES/'conan-v1-host-build-contract'
        original = home/'input/conan.lock'
        coordinates, _, _ = verify_native.read_conan.conan_graph(original)
        data = verify_native.read(original)
        data['graph_lock']['nodes']['1']['requires'] = ['3']
        with tempfile.TemporaryDirectory() as tmp:
            changed = Path(tmp)/'conan.lock'
            changed.write_text(json.dumps(data))
            actual, edges, origins = verify_native.read_conan.conan_graph(changed)
        self.assertEqual(actual, coordinates)
        with self.assertRaisesRegex(ValueError, 'edges'):
            verify_native.check(home, 'conan', actual, direct=None, edges=edges, origins=origins)

    def test_pub_git_subdirectory_is_compared_separately_from_its_repository_and_revision(self):
        home = verify_native.CASES/'pub-hosted-git-path-contract'
        contents = (home/'input/pubspec.lock').read_text()
        self.assertEqual(contents.count('path: packages/git'), 1)
        with tempfile.TemporaryDirectory() as tmp:
            changed = Path(tmp)/'pubspec.lock'
            changed.write_text(contents.replace('path: packages/git', 'path: packages/other'))
            coordinates, edges, origins = verify_native.read_pub.pub_graph(changed)
            with self.assertRaisesRegex(ValueError, 'declared origins'):
                verify_native.check(home, 'pub', coordinates, direct=None, edges=edges, origins=origins)

    def test_wordpress_dependency_header_determines_the_edge(self):
        home = verify_native.CASES/'wordpress-plugin-headers-contract'
        with tempfile.TemporaryDirectory() as tmp:
            inputs = Path(tmp)/'input'
            shutil.copytree(home/'input', inputs)
            plugin = inputs/'wp-content/plugins/bench-tool/main.php'
            plugin.write_text(plugin.read_text().replace('Requires Plugins: bench-base\n', ''))
            coordinates, edges, origins = verify_native.read_wordpress.wordpress_graph(inputs)
            with self.assertRaisesRegex(ValueError, 'edges'):
                verify_native.check(home, 'wordpress', coordinates, direct=None, edges=edges, origins=origins)


class HexAndPearEvidence(unittest.TestCase):
    def test_mix_dependency_can_change_without_changing_the_inventory(self):
        home = verify_native.CASES/'mix-hex-git-contract'
        original = home/'input/mix.lock'
        coordinates, _, _ = verify_native.read_mix.mix_graph(original)
        previous = '{:benchmark_leaf, "~> 2.0", [hex: :benchmark_leaf, repo: "hexpm", optional: false]}'
        replacement = '{:benchmark_private, "~> 3.0", [hex: :benchmark_private, repo: "private", optional: false]}'
        contents = original.read_text()
        self.assertIn(previous, contents)
        with tempfile.TemporaryDirectory() as tmp:
            changed = Path(tmp)/'mix.lock'
            changed.write_text(contents.replace(previous, replacement))
            actual, edges, origins = verify_native.read_mix.mix_graph(changed)
        self.assertEqual(actual, coordinates)
        with self.assertRaisesRegex(ValueError, 'edges'):
            verify_native.check(home, 'hex', actual, direct=None, edges=edges, origins=origins)

    def test_rebar_subdirectory_is_compared_separately_from_repository_and_revision(self):
        home = verify_native.CASES/'rebar-v1.2-git-subdir-contract'
        contents = (home/'input/rebar.lock').read_text()
        self.assertIn('apps/git', contents)
        with tempfile.TemporaryDirectory() as tmp:
            changed = Path(tmp)/'rebar.lock'
            changed.write_text(contents.replace('apps/git', 'apps/other'))
            coordinates, edges, origins = verify_native.read_rebar.rebar_graph(changed)
        with self.assertRaisesRegex(ValueError, 'declared origins'):
            verify_native.check(home, 'hex', coordinates, direct=None, edges=edges, origins=origins)

    def test_pear_backup_release_supplies_exclusion_evidence(self):
        original = verify_native.CASES/'pear-installed-channels-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            backup = home/'input/opt/php/.registry/retired.reg.bak'
            contents = backup.read_bytes()
            self.assertIn(b's:5:"0.9.0";', contents)
            backup.write_bytes(contents.replace(b's:5:"0.9.0";', b's:5:"0.9.1";'))
            with self.assertRaisesRegex(ValueError, 'forbidden_packages'):
                list(verify_native.verify_pear())


class PyPIDeclarationEvidence(unittest.TestCase):
    def test_pdm_compares_dependency_targets_with_the_same_inventory(self):
        home = verify_native.CASES/'pdm-locked-groups-contract'
        original = home/'input/pdm.lock'
        inventory, _, _ = verify_native.read_pdm.pdm_graph(original)
        with tempfile.TemporaryDirectory() as tmp:
            changed = Path(tmp)/'pdm.lock'
            changed.write_text(original.read_text().replace('benchmark-leaf>=2', 'benchmark-tools>=3'))
            coordinates, edges, origins = verify_native.read_pdm.pdm_graph(changed)
        self.assertEqual(coordinates, inventory)
        with self.assertRaisesRegex(ValueError, 'edges'):
            verify_native.check(home, 'pypi', coordinates, direct=None, edges=edges, origins=origins)

    def test_pipenv_uses_the_url_of_the_explicitly_named_index(self):
        home = verify_native.CASES/'pipenv-declared-origins-contract'
        original = verify_native.read(home/'input/Pipfile.lock')
        original['_meta']['sources'][0]['url'] = 'https://other.example.invalid/simple'
        with tempfile.TemporaryDirectory() as tmp:
            changed = Path(tmp)/'Pipfile.lock'
            changed.write_text(json.dumps(original))
            coordinates, edges, origins = verify_native.read_pipenv.pipenv_graph(changed)
        with self.assertRaisesRegex(ValueError, 'declared origins'):
            verify_native.check(home, 'pypi', coordinates, direct=None, edges=edges, origins=origins)

    def test_requirements_include_and_constraint_have_different_inventory_effects(self):
        original = verify_native.CASES/'requirements-includes-constraints-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            requirements = home/'input/requirements.txt'
            requirements.write_text(requirements.read_text().replace('-c constraints.txt', '-r constraints.txt'))
            with self.assertRaisesRegex(ValueError, 'coordinates'):
                list(verify_native.verify_requirements())

    def test_pyproject_include_membership_changes_without_changing_inventory_or_root_targets(self):
        base, qa = (verify_native.CASES/f'pyproject-include-{group}-contract' for group in ('base', 'qa'))
        contents = (qa/'input/pyproject.toml').read_text()
        coordinates, scopes, origins, forbidden = verify_native.read_pyproject.pyproject_graph(
            base/'input/pyproject.toml')
        targets = {coord for coord, _, _ in scopes}

        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/base.name
            shutil.copytree(base, home)
            manifest = home/'input/pyproject.toml'
            manifest.write_text(contents)
            changed, changed_scopes, changed_origins, changed_forbidden = (
                verify_native.read_pyproject.pyproject_graph(manifest))
            self.assertEqual((changed, changed_origins, changed_forbidden), (coordinates, origins, forbidden))
            self.assertEqual({coord for coord, _, _ in changed_scopes}, targets)
            with self.assertRaisesRegex(ValueError, 'root scopes'):
                list(verify_native.verify_pyproject())


class InstalledAndResolvedDeclarations(unittest.TestCase):
    def test_npm_readme_pin_is_excluded_only_for_the_version_it_mentions(self):
        original = verify_native.CASES/'npm-installed-scoped-package-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            readme = home/'input/app/README.txt'
            self.assertIn('benchmark-phantom@9.9.9', readme.read_text())
            readme.write_text(readme.read_text().replace('benchmark-phantom@9.9.9', 'benchmark-phantom@9.9.8'))
            with self.assertRaisesRegex(ValueError, 'forbidden_packages'):
                list(verify_native.verify_npm_installed())

    def test_nuget_configured_feed_does_not_establish_a_package_origin(self):
        home = verify_native.CASES/'nuget-packages-config-origins-contract'
        coordinates, edges, origins = verify_native.read_nuget_packages_config.nuget_packages_config_graph(
            home/'input/packages.config')
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp)/home.name
            shutil.copytree(home, copy)
            expected = verify_native.read(copy/'expected.json')
            package = expected['populations'][0]['packages'][0]
            package['declared_origins'] = [
                {'kind': 'declared_registry', 'url': 'https://packages.example.invalid/v3/index.json'}
            ]
            (copy/'expected.json').write_text(json.dumps(expected))
            with self.assertRaisesRegex(ValueError, 'declared origins'):
                verify_native.check(copy, 'nuget', coordinates, direct=None, edges=edges, origins=origins)


class RubyGemsArchives(unittest.TestCase):
    def test_an_exact_runtime_pin_is_excludable_only_when_absent(self):
        cases = verify_native.CASES
        paths = [cases/f'gem-archive-{variant}-contract/input/submission.gem'
                 for variant in ('payload', 'pinned-dependency-bundled')]
        graphs = json.loads(verify_native.command('ruby', verify_native.ROOT/'tools/read_rubygems.rb', *paths))
        left, right = (verify_native.rubygems_archive(graphs[str(path)])[1] for path in paths)
        self.assertEqual(left['forbidden_packages'], {('benchmark-not-bundled', '1.2.3')})
        self.assertEqual(right['forbidden_packages'], set())


class RubyGemspec(unittest.TestCase):
    def test_dynamic_version_is_read_without_running_the_expression(self):
        template = (verify_native.CASES/'gemspec-unknown-root-version-contract/input/benchmark.gemspec').read_text()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'benchmark-9.9.9.gemspec'
            path.write_text(template.replace('Benchmark::VERSION', 'raise("gemspec was evaluated")'))
            output = verify_native.command('ruby', verify_native.ROOT/'tools/read_gemspec.rb', path)
        self.assertEqual(json.loads(output), {'coordinates': [['benchmark-app', None]], 'edges': []})


class BundlerRecords(unittest.TestCase):
    def test_swapped_pointers_preserve_packages_and_registries_but_change_records(self):
        home = verify_native.CASES/'bundler-paired-platforms-contract'
        core, leaf = ('benchmark-core', '1.2.3'), ('benchmark-leaf', '2.4.0')
        records = {('input/Gemfile.lock', f'/lines/{line}', coord,
                    ('declared_registry', f'https://{registry}.example.invalid/', None))
                   for coord, registry, lines in [(core, 'gems', (3, 5)), (leaf, 'native', (11, 12))]
                   for line in lines}
        result = verify_native.check(home, 'gem', {core, leaf}, direct=None, records=records)
        self.assertIn('source_records', result['checked'])
        swapped = {'/lines/5': '/lines/11', '/lines/11': '/lines/5'}
        wrong = {(f, swapped.get(p, p), c, o) for f, p, c, o in records}
        with self.assertRaisesRegex(ValueError, 'source records'):
            verify_native.check(home, 'gem', {core, leaf}, direct=None, records=wrong)


class CocoaPods(unittest.TestCase):
    def test_checkout_commit_is_compared_separately_from_the_pod_version(self):
        home = verify_native.CASES/'cocoapods-subspec-sources-contract'
        lock = home/'input/Podfile.lock'
        original = lock.read_text()
        commit = '0123456789abcdef0123456789abcdef01234567'
        self.assertEqual(original.count(commit), 1)
        coordinates, edges, origins = verify_native.cocoapods_graph(lock)
        result = verify_native.check(home, 'cocoapods', coordinates, direct=None, edges=edges, origins=origins)
        self.assertEqual(result['checked'], ['coordinates', 'declared_origins', 'dependency_edges'])

        with tempfile.TemporaryDirectory() as tmp:
            changed = Path(tmp)/'Podfile.lock'
            changed.write_text(original.replace(commit, 'f'*40))
            actual_coordinates, actual_edges, actual_origins = verify_native.cocoapods_graph(changed)
        self.assertEqual((actual_coordinates, actual_edges), (coordinates, edges))
        with self.assertRaisesRegex(ValueError, 'declared origins'):
            verify_native.check(home, 'cocoapods', actual_coordinates, direct=None,
                                edges=actual_edges, origins=actual_origins)


class ComposerInstalled(unittest.TestCase):
    def test_declared_origins_do_not_satisfy_recorded_origins(self):
        home = verify_native.CASES/'composer-installed-runtime-contract'
        installed = verify_native.read(home/'input/app/vendor/composer/installed.json')
        evidence = {((package['name'], package['version'].removeprefix('v')),
                     ('download_url', package['dist']['url'], None))
                    for package in installed['packages']}
        coordinates = {coordinate for coordinate, _ in evidence}

        declared = verify_native.check(home, 'composer', coordinates, direct=None, origins=evidence)
        self.assertNotIn('recorded_origins', declared['checked'])
        self.assertIn('recorded_origins', declared['outside_reader_scope'])
        recorded = verify_native.check(home, 'composer', coordinates, direct=None, recorded_origins=evidence)
        self.assertIn('recorded_origins', recorded['checked'])
        self.assertNotIn('recorded_origins', recorded['outside_reader_scope'])


class PythonOriginPopulations(unittest.TestCase):
    def test_identical_coordinates_keep_declared_and_recorded_origins_separate(self):
        case = 'python-declared-installed-origin-boundary-contract'
        rows = [row for row in verify_native.verify_python_origins() if row['case'] == case]
        self.assertCountEqual(
            [(row['population'], row['checked'], row['outside_reader_scope']) for row in rows],
            [('pypi-resolved-declaration', ['coordinates', 'declared_origins'], []),
             ('pypi-installed-metadata', ['coordinates', 'recorded_origins'], [])],
        )


class PythonReadmeNoise(unittest.TestCase):
    def test_prose_preserves_an_empty_inventory_within_npm_only_inputs(self):
        original = verify_native.CASES/'readme-package-noise-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            inputs = home/'input'
            (inputs/'README.md').write_text('Name: another-example\nVersion: 4.2.0\n')
            row, = verify_native.verify_python_readme_noise()
            self.assertEqual(row['checked'], ['empty_inventory'])

            (inputs/'requirements.txt').write_text('another-example==4.2.0\n')
            with self.assertRaisesRegex(ValueError, 'expected README and npm-only machine-readable input'):
                list(verify_native.verify_python_readme_noise())


class PythonInstalledMetadata(unittest.TestCase):
    def test_single_file_egg_info_identity_comes_from_metadata(self):
        original = verify_native.CASES/'python-legacy-egg-info-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            path, = (home/'input').rglob('*.egg-info')
            misleading = path.with_name('unrelated-9.9.9.egg-info')
            path.rename(misleading)
            row, = verify_native.verify_python_installed()
            self.assertEqual(row['checked'], ['coordinates'])

            contents = misleading.read_text()
            self.assertIn('Version: 1.2.3', contents)
            misleading.write_text(contents.replace('Version: 1.2.3', 'Version: 9.9.9'))
            with self.assertRaisesRegex(ValueError, 'coordinates'):
                list(verify_native.verify_python_installed())

    def test_missing_requirement_supports_exclusion_only_inside_its_range(self):
        original = verify_native.CASES/'python-installed-cycle-missing-contract'
        with tempfile.TemporaryDirectory() as tmp:
            cases = Path(tmp)
            home = cases/original.name
            shutil.copytree(original, home)
            answer = home/'expected.json'
            with patch.object(verify_native, 'CASES', cases):
                row, = verify_native.verify_python_installed()
                self.assertIn('forbidden_packages', row['checked'])
                expected = verify_native.read(answer)
                excluded, = expected['populations'][0]['forbidden_packages']
                excluded['version'] = '8.0.0'
                answer.write_text(json.dumps(expected))
                with self.assertRaisesRegex(ValueError, 'forbidden_packages'):
                    list(verify_native.verify_python_installed())


class NuGetLockOrigins(unittest.TestCase):
    def test_package_source_fields_are_not_silently_ignored(self):
        read_origins = verify_native.read_nuget_lock_origins.nuget_lock_origins
        cases = (
            ('nuget-assets-origins-edges-contract', 'obj/project.assets.json', 'libraries'),
            ('nuget-lock-origins-edges-contract', 'packages.lock.json', 'dependencies'),
        )
        for case, filename, section in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                original = verify_native.CASES/case/'input'/filename
                self.assertEqual(read_origins(original), set())
                doc = verify_native.read(original)
                rows = doc[section]
                if section == 'dependencies':
                    rows = next(iter(rows.values()))
                package = next(row for row in rows.values() if row['type'].lower() != 'project')
                package['source'] = 'https://packages.example.invalid/feed'
                changed = Path(tmp)/original.name
                changed.write_text(json.dumps(doc))
                with self.assertRaisesRegex(ValueError, 'unsupported NuGet fields'):
                    read_origins(changed)


class GoDeclarations(unittest.TestCase):
    def test_native_null_fields_match_omitted_fields(self):
        inputs = verify_native.CASES/'go-workspace-lower-direct-contract/input'
        modules = {inputs/'a/go.mod': dict(Module=dict(Path='modules.example.invalid/workspace-a')),
                   inputs/'b/go.mod': dict(Module=dict(Path='modules.example.invalid/workspace-b'))}
        core = 'modules.example.invalid/benchmark-core'
        modules[inputs/'a/go.mod']['Require'] = [dict(Path=core, Version='v1.2.3')]
        modules[inputs/'b/go.mod']['Require'] = [dict(Path=core, Version='v1.4.0', Indirect=True)]
        workspace = dict(Use=[dict(DiskPath='./a'), dict(DiskPath='./b')])
        declarations = verify_native.read_go_declarations.go_declarations
        expected = (
            {(core, 'v1.2.3'), (core, 'v1.4.0')},
            {((core, 'v1.2.3'), 'go', 'direct')},
        )
        self.assertEqual(declarations(inputs, modules, workspace), expected)
        for doc in modules.values():
            doc.update(Exclude=None, Replace=None, Retract=None, Tool=None, Ignore=None)
        workspace['Replace'] = None
        self.assertEqual(declarations(inputs, modules, workspace), expected)
        modules[inputs/'a/go.mod']['Tool'] = [dict(Path='modules.example.invalid/benchmark-tool')]
        with self.assertRaisesRegex(ValueError, 'unsupported Go declaration fields'):
            declarations(inputs, modules, workspace)


class GoMVS(unittest.TestCase):
    def test_high_version_requirement_changes_parent_without_changing_selection(self):
        left = verify_native.CASES/'go-mvs-left-higher-contract'
        right = verify_native.CASES/'go-mvs-right-higher-contract'
        graph = 'module-graph.txt'
        parse = verify_native.read_go_mvs.go_mvs_graph
        coords, left_edges, scopes, forbidden = parse(left/'input')
        self.assertEqual(parse(right/'input'), (coords, {
            (('modules.example.invalid/benchmark-right', 'v1.0.0'),
             ('modules.example.invalid/benchmark-core', 'v1.2.0'))
        }, scopes, forbidden))
        self.assertEqual(left_edges, {
            (('modules.example.invalid/benchmark-left', 'v1.0.0'),
             ('modules.example.invalid/benchmark-core', 'v1.2.0'))
        })
        self.assertEqual(forbidden, {('modules.example.invalid/benchmark-core', 'v1.1.0')})
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/left.name
            shutil.copytree(left, home)
            row, = verify_native.verify_go()
            self.assertEqual(row['outside_reader_scope'], [])
            self.assertEqual(set(row['checked']), {
                'coordinates', 'dependency_edges', 'root_targets', 'root_scopes', 'forbidden_packages',
            })
            shutil.copyfile(right/'input'/graph, home/'input'/graph)
            with self.assertRaisesRegex(ValueError, 'edges'):
                list(verify_native.verify_go())


class GoVendor(unittest.TestCase):
    def package_rows(self, inputs, requirements):
        return [
            dict(ImportPath=name, Dir=str(inputs/'vendor'/name), GoFiles=['package.go'],
                 Module=dict(Path=name, Version=version))
            for name, version in sorted(requirements)
        ]

    def test_vendor_manifest_and_source_directories_must_agree(self):
        original = verify_native.CASES/'go-vendor-none-contract'
        requirements = {(package['name'], package['version'])
                        for package in verify_native.population(original, 'golang')['packages']}
        package = 'modules.example.invalid/benchmark-leaf'
        with tempfile.TemporaryDirectory() as tmp:
            inputs = Path(tmp)/'input'
            shutil.copytree(original/'input', inputs)
            manifest = inputs/'vendor/modules.txt'
            baseline = manifest.read_text()
            output = '\n'.join(map(json.dumps, self.package_rows(inputs, requirements)))
            with patch.object(verify_native, 'command', side_effect=['', output]):
                self.assertEqual(verify_native.check_go_vendor(inputs, requirements), set())

            manifest.write_text(baseline.replace(f'\n{package}\n', '\n'))
            with patch.object(verify_native, 'command', return_value=''), \
                    self.assertRaisesRegex(ValueError, 'files-only.*benchmark-leaf'):
                verify_native.check_go_vendor(inputs, requirements)

            manifest.write_text(baseline)
            (inputs/'vendor'/package/'package.go').unlink()
            with patch.object(verify_native, 'command', return_value=''), \
                    self.assertRaisesRegex(ValueError, 'listed-only.*benchmark-leaf'):
                verify_native.check_go_vendor(inputs, requirements)

    def test_vendor_imports_use_original_reported_module_ownership(self):
        inputs = verify_native.CASES/'go-vendor-core-imports-leaf-contract/input'
        core = 'modules.example.invalid/benchmark-core', 'v1.2.3'
        leaf = 'modules.example.invalid/benchmark-leaf', 'v1.4.0'
        requirements = {core, leaf}
        rows = self.package_rows(inputs, requirements)
        rows[0]['Imports'] = [leaf[0]]
        output = '\n'.join(map(json.dumps, rows))
        with patch.object(verify_native, 'command', side_effect=['', output]):
            self.assertEqual(verify_native.check_go_vendor(inputs, requirements), {(core, leaf)})
        rows[0]['Imports'] = ['modules.example.invalid/unlisted']
        output = '\n'.join(map(json.dumps, rows))
        with patch.object(verify_native, 'command', side_effect=['', output]), \
                self.assertRaisesRegex(ValueError, 'unexpected import'):
            verify_native.check_go_vendor(inputs, requirements)


class DenoV2V3(unittest.TestCase):
    def test_retargeted_import_changes_the_root_without_changing_coordinates(self):
        for version, number, section, package_table, prefix in [
            ('2', '03', 'npm', 'packages', ''),
            ('3', '07', 'packages', 'npm', 'npm:'),
        ]:
            with self.subTest(version=version), tempfile.TemporaryDirectory() as tmp:
                cases = Path(tmp)
                case = f'deno-interactions-{number}-contract'
                home = cases/case
                shutil.copytree(verify_native.CASES/case, home)
                lock_path = home/'input/deno.lock'
                lock = verify_native.read(lock_path)
                entries = lock[section][package_table]
                specifiers = lock[section]['specifiers']
                first, second = 'benchmark-core@1.2.3', 'benchmark-core@1.3.0'
                entries[second] = dict(entries[first], dependencies={})
                specifiers.update({prefix + first: prefix + first, prefix + second: prefix + second})
                lock_path.write_text(json.dumps(lock))

                answer = home/'expected.json'
                expected = verify_native.read(answer)
                expected['populations'][0]['packages'].append(
                    dict(id='core-later', name='benchmark-core', version='1.3.0', declared_origins=[]),
                )
                answer.write_text(json.dumps(expected))

                with patch.object(verify_native, 'CASES', cases):
                    result, = verify_native.verify_deno(version)
                    self.assertIn('root_targets', result['checked'])
                    self.assertIn('root_scopes', result['checked'])
                    specifiers[prefix + 'benchmark-core@^1.0.0'] = prefix + second
                    lock_path.write_text(json.dumps(lock))
                    with self.assertRaisesRegex(ValueError, 'root targets'):
                        list(verify_native.verify_deno(version))


class DenoV4(unittest.TestCase):
    def test_removing_the_import_removes_the_root_even_with_the_same_specifier(self):
        original = verify_native.CASES/'deno-interactions-11-contract'
        with tempfile.TemporaryDirectory() as tmp:
            cases = Path(tmp)
            home = cases/original.name
            shutil.copytree(original, home)
            with patch.object(verify_native, 'CASES', cases):
                result, = verify_native.verify_deno('4')
                self.assertIn('root_targets', result['checked'])
                self.assertIn('root_scopes', result['checked'])
                (home/'input/main.ts').unlink()
                with self.assertRaisesRegex(ValueError, 'root targets'):
                    list(verify_native.verify_deno('4'))

    def test_the_edge_uses_the_referenced_version_when_both_versions_are_locked(self):
        original = verify_native.CASES/'deno-v4-npm-contract'
        with tempfile.TemporaryDirectory() as tmp:
            cases = Path(tmp)
            home = cases/original.name
            shutil.copytree(original, home)
            lock_path = home/'input/deno.lock'
            lock = verify_native.read(lock_path)
            lock['npm']['benchmark-leaf@3.0.0'] = lock['npm']['benchmark-leaf@2.4.0']
            lock['specifiers'].update({'npm:benchmark-leaf@2.4.0': '2.4.0', 'npm:benchmark-leaf@3.0.0': '3.0.0'})
            lock_path.write_text(json.dumps(lock))
            answer = home/'expected.json'
            expected = verify_native.read(answer)
            expected['populations'][0]['packages'].append(dict(id='p3', name='benchmark-leaf', version='3.0.0'))
            answer.write_text(json.dumps(expected))

            with patch.object(verify_native, 'CASES', cases):
                result, = verify_native.verify_deno('4')
                self.assertIn('dependency_edges', result['checked'])
                lock['npm']['@benchmark/core@1.2.3']['dependencies'] = ['benchmark-leaf@3.0.0']
                lock_path.write_text(json.dumps(lock))
                with self.assertRaisesRegex(ValueError, 'edges'):
                    list(verify_native.verify_deno('4'))


class DenoV5(unittest.TestCase):
    def test_npm_and_jsr_empty_inventories_require_present_empty_tables(self):
        authored = verify_native.CASES
        original = authored/'deno-empty-lock-contract'
        populated = [
            ('npm', 'benchmark-tail@3.5.0', 'deno-interactions-13-contract'),
            ('jsr', '@benchmark/leaf@2.4.0', 'deno-jsr-v5-dependency-contract'),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            cases = Path(tmp)
            home = cases/original.name
            shutil.copytree(original, home)
            lock_path = home/'input/deno.lock'
            baseline = lock_path.read_text()
            with patch.object(verify_native, 'CASES', cases):
                rows = list(verify_native.verify_deno('5'))
                self.assertCountEqual(
                    [(row['population'], row['checked'], row['outside_reader_scope']) for row in rows],
                    [('fixture-records', ['empty_inventory'], []), ('jsr-empty', ['empty_inventory'], [])],
                )
                for ecosystem, coordinate, fixture in populated:
                    with self.subTest(ecosystem=ecosystem, table='nonempty'):
                        lock = json.loads(baseline)
                        other = verify_native.read(authored/fixture/'input/deno.lock')
                        lock[ecosystem][coordinate] = other[ecosystem][coordinate]
                        lock['specifiers'][f'{ecosystem}:{coordinate}'] = coordinate.rsplit('@', 1)[1]
                        lock_path.write_text(json.dumps(lock))
                        with self.assertRaisesRegex(ValueError, 'coordinates'):
                            list(verify_native.verify_deno('5'))

                    with self.subTest(ecosystem=ecosystem, table='missing'):
                        lock = json.loads(baseline)
                        del lock[ecosystem]
                        lock_path.write_text(json.dumps(lock))
                        with self.assertRaisesRegex(ValueError, 'package tables and expected ecosystems differ'):
                            list(verify_native.verify_deno('5'))


class BunTextLocks(unittest.TestCase):
    def test_workspace_dependency_uses_its_nearest_slot_even_if_the_root_version_matches(self):
        original = verify_native.CASES/'bun-workspace-nested-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            row, = verify_native.verify_bun(1)
            self.assertEqual(row['outside_reader_scope'], [])

            lock_path = home/'input/bun.lock'
            lock = verify_native.read(lock_path)
            lock['workspaces']['packages/core']['dependencies']['benchmark-leaf'] = '1.0.0'
            lock_path.write_text(json.dumps(lock))
            with self.assertRaisesRegex(ValueError, 'workspace fields differ'):
                list(verify_native.verify_bun(1))

            manifest_path = home/'input/packages/core/package.json'
            manifest = verify_native.read(manifest_path)
            manifest['dependencies']['benchmark-leaf'] = '1.0.0'
            manifest_path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, 'Bun request benchmark-leaf=.*locked record'):
                list(verify_native.verify_bun(1))

    def test_a_renamed_requirement_keeps_the_locked_package_and_optional_scope(self):
        for version, number in [(0, '06'), (1, '12'), (2, '18')]:
            original = verify_native.CASES/f'bun-interactions-{number}-contract'
            with self.subTest(version=version), tempfile.TemporaryDirectory() as tmp:
                cases = Path(tmp)
                home = cases/original.name
                shutil.copytree(original, home)
                with patch.object(verify_native, 'CASES', cases):
                    result, = verify_native.verify_bun(version)
                    self.assertIn('root_scopes', result['checked'])
                    answer = home/'expected.json'
                    expected = verify_native.read(answer)
                    root, = expected['populations'][0]['root_dependencies']
                    self.assertEqual(root, dict(to='core', scope='node', name='optional'))
                    root['name'] = 'prod'
                    answer.write_text(json.dumps(expected))
                    with self.assertRaisesRegex(ValueError, 'root scopes'):
                        list(verify_native.verify_bun(version))

    def test_a_legacy_alias_request_must_match_its_slot_even_if_the_target_is_locked(self):
        original = verify_native.CASES/'bun-interactions-10-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            lock_path = home/'input/bun.lock'
            manifest_path = home/'input/package.json'
            lock = verify_native.read(lock_path)
            manifest = verify_native.read(manifest_path)
            lock['workspaces']['']['dependencies']['chosen-core'] = 'npm:benchmark-leaf@2.4.0'
            manifest['dependencies']['chosen-core'] = 'npm:benchmark-leaf@2.4.0'
            lock_path.write_text(json.dumps(lock))
            manifest_path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, 'Bun request chosen-core=.*locked record'):
                list(verify_native.verify_bun(1))

    def test_a_git_revision_is_checked_as_origin_of_an_unknown_version(self):
        original = verify_native.CASES/'bun-git-unknown-version-contract'
        with tempfile.TemporaryDirectory() as tmp:
            cases = Path(tmp)
            home = cases/original.name
            shutil.copytree(original, home)
            with patch.object(verify_native, 'CASES', cases):
                result, = verify_native.verify_bun(2)
                self.assertIn('coordinates', result['checked'])
                self.assertIn('declared_origins', result['checked'])
                answer = home/'expected.json'
                expected = verify_native.read(answer)
                core, = (package for package in expected['populations'][0]['packages'] if package['id'] == 'core')
                self.assertIsNone(core['version'])
                origin, = core['declared_origins']
                origin['revision'] = 'b' * 40
                answer.write_text(json.dumps(expected))
                with self.assertRaisesRegex(ValueError, 'declared origins'):
                    list(verify_native.verify_bun(2))


class ApkInstalled(unittest.TestCase):
    def test_fuzzy_requirement_matches_a_version_component_prefix(self):
        original = verify_native.CASES/'apk-fuzzy-boundary-contract'
        with tempfile.TemporaryDirectory() as tmp:
            cases = Path(tmp)
            home = cases/original.name
            shutil.copytree(original, home)
            answer = home/'expected.json'
            with patch.object(verify_native, 'CASES', cases):
                row, = verify_native.verify_apk_installed()
                self.assertIn('dependency_edges', row['checked'])
                expected = verify_native.read(answer)
                edges = expected['populations'][0]['dependencies']
                edge, = edges
                edges.append(dict(edge, to='other'))
                answer.write_text(json.dumps(expected))
                with self.assertRaisesRegex(ValueError, 'edges'):
                    list(verify_native.verify_apk_installed())


class SwiftPMOrigins(unittest.TestCase):
    def test_git_location_preserves_trailing_slash(self):
        original = verify_native.CASES/'swift-v2-git-trailing-slash-contract'
        with tempfile.TemporaryDirectory() as tmp:
            cases = Path(tmp)
            home = cases/original.name
            shutil.copytree(original, home)
            answer = home/'expected.json'
            with patch.object(verify_native, 'CASES', cases):
                row, = verify_native.verify_swiftpm()
                self.assertIn('declared_origins', row['checked'])
                expected = verify_native.read(answer)
                origin, = expected['populations'][0]['packages'][0]['declared_origins']
                origin['url'] = origin['url'].removesuffix('/')
                answer.write_text(json.dumps(expected))
                with self.assertRaisesRegex(ValueError, 'declared origins'):
                    list(verify_native.verify_swiftpm())

    def test_original_scm_location_is_not_a_registry_origin(self):
        original = verify_native.CASES/'swift-v3-registry-origin-boundary-contract'
        with tempfile.TemporaryDirectory() as tmp:
            cases = Path(tmp)
            home = cases/original.name
            shutil.copytree(original, home)
            answer = home/'expected.json'
            with patch.object(verify_native, 'CASES', cases):
                row, = verify_native.verify_swiftpm()
                self.assertIn('declared_origins', row['checked'])
                expected = verify_native.read(answer)
                registry = expected['populations'][0]['packages'][0]
                pins = verify_native.read(home/'input/Package.resolved')['pins']
                registry['declared_origins'].append({'kind': 'declared_registry', 'url': pins[0]['originalLocation']})
                answer.write_text(json.dumps(expected))
                with self.assertRaisesRegex(ValueError, 'declared origins'):
                    list(verify_native.verify_swiftpm())


class HelmDeclarations(unittest.TestCase):
    def test_manifest_uses_dependency_identity_and_keeps_a_range_unresolved(self):
        original = verify_native.CASES/'helm-chart-manifest-contract'
        with tempfile.TemporaryDirectory() as tmp:
            cases = Path(tmp)
            home = cases/original.name
            shutil.copytree(original, home)
            answer = home/'expected.json'
            baseline = answer.read_text()
            with patch.object(verify_native, 'CASES', cases):
                row, = verify_native.verify_helm()
                self.assertIn('declared_origins', row['checked'])
                for field, value in [('name', 'cache'), ('version', '2.1.0')]:
                    with self.subTest(field=field):
                        expected = json.loads(baseline)
                        package, = expected['populations'][0]['packages']
                        package[field] = value
                        if field == 'version':
                            package.pop('version_status')
                        answer.write_text(json.dumps(expected))
                        with self.assertRaisesRegex(ValueError, 'coordinates'):
                            list(verify_native.verify_helm())


class JuliaManifest(unittest.TestCase):
    def test_retargeting_a_uuid_changes_the_edge_when_both_versions_are_locked(self):
        original = verify_native.CASES/'julia-v2-uuid-dependencies-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            row, = verify_native.verify_julia()
            self.assertEqual(row['outside_reader_scope'], [])
            manifest = home/'input/Manifest.toml'
            text = manifest.read_text()
            older, newer = tomllib.loads(text)['deps']['BenchmarkLeaf']
            manifest.write_text(text.replace(f'BenchmarkLeaf = "{newer["uuid"]}"',
                                             f'BenchmarkLeaf = "{older["uuid"]}"'))
            with self.assertRaisesRegex(ValueError, 'edges'):
                list(verify_native.verify_julia())


class ArtifactIdentity(unittest.TestCase):
    def test_nuget_archive_exclusion_uses_the_declared_exact_version(self):
        original = verify_native.CASES/'nuget-artifact-identity-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            archive, = (home/'input').glob('*.nupkg')
            with ZipFile(archive) as source:
                entries = [(name, source.read(name)) for name in source.namelist()]
            with ZipFile(archive, 'w') as changed:
                for name, contents in entries:
                    if name.endswith('.nuspec'):
                        self.assertIn(b'[9.9.9]', contents)
                        contents = contents.replace(b'[9.9.9]', b'[9.9.8]')
                    changed.writestr(name, contents)
            with self.assertRaisesRegex(ValueError, 'forbidden_packages'):
                list(verify_native.verify_nuget_archives())

    def test_sdist_distinguishes_archive_bytes_with_the_same_identity(self):
        original = verify_native.CASES/'python-sdist-legacy-contract'
        other = verify_native.CASES/'python-sdist-compression-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            archive, = (home/'input').glob('*.tar.bz2')
            archive.write_bytes((other/'input'/archive.name).read_bytes())
            with self.assertRaisesRegex(ValueError, 'artifact_sha256'):
                list(verify_native.verify_python_sdist_archives())


class JvmArchiveInventory(unittest.TestCase):
    def test_exclusion_follows_the_pom_version_when_the_nested_inventory_is_unchanged(self):
        original = verify_native.CASES/'jar-bundled-inventory-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            path, = (home/'input').glob('*.jar')
            row, = verify_native.verify_jvm_archives()
            self.assertEqual(row['outside_reader_scope'], [])
            baseline = path.read_bytes()
            with ZipFile(BytesIO(baseline)) as original_archive, ZipFile(path, 'w') as changed:
                for member in original_archive.namelist():
                    data = original_archive.read(member)
                    if member.endswith('/pom.xml'):
                        data = data.replace(b'<version>9.9.9</version>', b'<version>8.0.0</version>')
                    changed.writestr(member, data)
            with self.assertRaisesRegex(ValueError, 'forbidden_packages'):
                list(verify_native.verify_jvm_archives())


class GitHubActionsUses(unittest.TestCase):
    def test_only_a_matching_run_example_supports_the_exclusion(self):
        original = verify_native.CASES/'github-actions-uses-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            row, = verify_native.verify_github_actions()
            self.assertEqual(row['outside_reader_scope'], [])
            workflow = home/'input/.github/workflows/build.yml'
            workflow.write_text(workflow.read_text().replace('bench-lab/ignored@v9', 'bench-lab/another@v9'))
            with self.assertRaisesRegex(ValueError, 'forbidden_packages'):
                list(verify_native.verify_github_actions())


class UvRecords(unittest.TestCase):
    def test_static_lock_edge_changes_while_coordinates_and_origins_remain(self):
        home = verify_native.CASES/'uv-registry-dependency-contract'
        path = home/'input/uv.lock'
        coordinates, original_edges, origins = verify_native.read_uv_static.uv_static_graph(path)
        with tempfile.TemporaryDirectory() as tmp:
            changed = Path(tmp)/'uv.lock'
            declaration = 'dependencies = [{ name = "benchmark-leaf" }]'
            self.assertIn(declaration, path.read_text())
            changed.write_text(path.read_text().replace(declaration, 'dependencies = []'))
            actual, edges, actual_origins = verify_native.read_uv_static.uv_static_graph(changed)
        self.assertTrue(original_edges)
        self.assertEqual((actual, edges, actual_origins), (coordinates, set(), origins))
        with self.assertRaisesRegex(ValueError, 'edges'):
            verify_native.check(home, 'pypi', actual, direct=None, edges=edges, origins=actual_origins)

    def test_lock_positions_follow_sources_even_when_uv_sorts_equal_releases(self):
        home = verify_native.CASES/'uv-windows-index-beta-contract'
        path = home/'input/uv.lock'
        nodes = {
            'app': dict(name='benchmark-app', version='0.1.0', kind='package', source={'virtual': '.'},
                        dependencies=[{'id': 'alpha'}, {'id': 'beta'}]),
        }
        for index in ('alpha', 'beta'):
            nodes[index] = dict(name='benchmark-core', version='1.2.3', kind='package', dependencies=[],
                                source={'registry': {'url': f'https://{index}.example.invalid/simple'}})
        tree = {'roots': [{'id': 'app'}], 'resolution': nodes}
        coords, edges, scopes, records = verify_native.uv_graph(path, tree)
        self.assertEqual(scopes, {(('benchmark-core', '1.2.3'), 'base', '')})
        verify_native.check(home, 'pypi', coords, direct=coords, edges=edges, scopes=scopes, records=records)
        other = verify_native.CASES/'uv-windows-index-alpha-contract'
        with self.assertRaisesRegex(ValueError, 'source records'):
            verify_native.check(other, 'pypi', coords, direct=coords, edges=edges, scopes=scopes, records=records)
        nodes['beta']['source'] = nodes['alpha']['source']
        with self.assertRaisesRegex(ValueError, 'missing uv record'):
            verify_native.uv_graph(path, tree)

    def test_unsupported_sources_are_not_silently_truncated(self):
        for source in [{'git': 'https://code.example.invalid/demo.git#main'},
                       {'url': 'https://archives.example.invalid/demo.zip', 'subdirectory': 'src'}]:
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, 'Unsupported uv source'):
                verify_native.uv_source(source)


class RootScopes(unittest.TestCase):
    def test_same_target_and_label_do_not_imply_the_same_scope(self):
        home = verify_native.CASES/'uv-tools-extra-contract'
        core = ('benchmark-core', '1.2.3')
        with self.assertRaisesRegex(ValueError, 'root scopes'):
            verify_native.check(home, 'pypi', {core}, direct={core}, scopes={(core, 'group', 'tools')})


class PoetryGraph(unittest.TestCase):
    def test_group_inclusion_and_extra_forks_preserve_each_direct_target(self):
        def roots(case):
            return verify_native.poetry_graph(verify_native.CASES/case/'input/poetry.lock')[2]

        self.assertEqual(roots('poetry-pinned-extra-forks-contract'), {
            (('benchmark-core', v), 'extra', 'feature') for v in ('1.0.0', '2.0.0')})
        core, leaf = ('benchmark-core', '1.2.3'), ('benchmark-leaf', '2.4.0')
        self.assertEqual(roots('poetry-include-transitive-contract'), {
            (core, 'group', 'check'), (core, 'group', 'lint'), (leaf, 'group', 'test')})

    def test_missing_or_ambiguous_direct_target_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            manifest = verify_native.CASES/'poetry-range-forks-contract/input/pyproject.toml'
            (path/'pyproject.toml').write_bytes(manifest.read_bytes())
            for versions, count in [(('2.0.0',), 0), (('1.0.0', '1.5.0'), 2)]:
                rows = ''.join(f'[[package]]\nname = "benchmark-core"\nversion = "{v}"\n'
                               'optional = false\npython-versions = "*"\nfiles = []\n' for v in versions)
                (path/'poetry.lock').write_text(rows + '[metadata]\nlock-version = "2.1"\n')
                with self.assertRaisesRegex(ValueError, f'expected one locked target .*got {count}'):
                    verify_native.poetry_graph(path/'poetry.lock')

    def test_transitive_ranges_can_exclude_or_ambiguously_match_locked_packages(self):
        cases = verify_native.CASES
        coords, edges, _, _ = verify_native.poetry_graph(cases/'poetry-range-mismatch-contract/input/poetry.lock')
        self.assertEqual(len(coords), 2)
        self.assertEqual(edges, set())
        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp)/'poetry.lock'
            text = (cases/'poetry-range-forks-contract/input/poetry.lock').read_text()
            lock.write_text(text.replace('>=1,<2', '>=1,<3'))
            with self.assertRaisesRegex(ValueError, 'expected one locked target .*got 2'):
                verify_native.poetry_graph(lock)

    def test_git_records_use_the_resolved_revision_at_each_position(self):
        home = verify_native.CASES/'poetry-stable-revision-a-contract'
        other = verify_native.CASES/'poetry-stable-revision-b-contract'
        coords, edges, scopes, records = verify_native.poetry_graph(home/'input/poetry.lock')
        self.assertEqual(len(coords), 1)
        self.assertEqual(len(records), 2)
        verify_native.check(home, 'pypi', coords, direct=coords, edges=edges, scopes=scopes, records=records)
        with self.assertRaisesRegex(ValueError, 'source records'):
            verify_native.check(other, 'pypi', coords, direct=coords, edges=edges, scopes=scopes, records=records)

    def test_requested_branch_alone_is_not_a_resolved_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp)/'poetry.lock'
            text = (verify_native.CASES/'poetry-stable-revision-a-contract/input/poetry.lock').read_text()
            lock.write_text('\n'.join(line for line in text.splitlines() if not line.startswith('resolved_reference')))
            with self.assertRaisesRegex(ValueError, 'incomplete Poetry source'):
                verify_native.poetry_graph(lock)


class GradleModuleMetadata(unittest.TestCase):
    def test_constraint_coordinate_enters_inventory_when_declared_as_a_dependency(self):
        home = verify_native.CASES/'gradle-module-metadata-contract'
        original, = (home/'input').glob('*.module')
        coordinates, edges, forbidden = verify_native.read_gradle_module.gradle_module_graph(original)
        publisher = ('invalid.example:benchmark-library', '1.0.0')
        constraint = ('invalid.example:benchmark-constraint', '3.4.5')
        self.assertEqual(forbidden, {constraint})

        document = verify_native.read(original)
        runtime = next(variant for variant in document['variants'] if variant['name'] == 'runtimeElements')
        conflict = next(entry for entry in runtime['dependencyConstraints']
                        if entry['module'] == 'benchmark-constraint')
        runtime['dependencies'].append(conflict)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/original.name
            path.write_text(json.dumps(document))
            now_coordinates, now_edges, now_forbidden = verify_native.read_gradle_module.gradle_module_graph(path)

        self.assertEqual(now_coordinates, coordinates | {constraint})
        self.assertEqual(now_edges, edges | {(publisher, constraint)})
        self.assertEqual(now_forbidden, set())

    def test_constraint_version_is_checked_even_when_inventory_and_edges_match(self):
        original = verify_native.CASES/'gradle-module-metadata-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            path, = (home/'input').glob('*.module')
            row, = verify_native.verify_gradle()
            self.assertEqual(row['checked'], ['coordinates', 'dependency_edges', 'forbidden_packages'])
            document = verify_native.read(path)
            updated = False
            for variant in document['variants']:
                for entry in variant.get('dependencyConstraints', []):
                    if entry['module'] == 'benchmark-constraint':
                        entry['version'] = {'strictly': '3.4.6', 'requires': '3.4.6'}
                        updated = True
            self.assertTrue(updated)
            path.write_text(json.dumps(document))
            with self.assertRaisesRegex(ValueError, 'forbidden_packages'):
                list(verify_native.verify_gradle())


class MavenTree(unittest.TestCase):
    def test_transitive_parent_changes_with_the_same_coordinates_and_direct_scopes(self):
        control = verify_native.CASES/'maven-tree-resolved-contract'
        changed = verify_native.CASES/'maven-tree-transitive-parent-contract'
        tree = 'input/dependency-tree.json'
        coordinates, edges, scopes = verify_native.maven_tree(control/tree)
        new_coordinates, new_edges, new_scopes = verify_native.maven_tree(changed/tree)

        leaf = ('invalid.example:benchmark-leaf', '3.1.0')
        self.assertEqual(new_coordinates, coordinates)
        self.assertEqual(new_scopes, scopes)
        self.assertEqual(edges, {(('invalid.example:benchmark-mid', '2.0.0'), leaf)})
        self.assertEqual(new_edges, {(('invalid.example:benchmark-tests', '4.2.0'), leaf)})

        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/changed.name
            shutil.copytree(changed, home)
            (home/tree).write_bytes((control/tree).read_bytes())
            with self.assertRaisesRegex(ValueError, 'maven-tree-transitive-parent-contract edges:'):
                list(verify_native.verify_maven_tree())

    def test_reparenting_the_runtime_leaf_changes_edges_and_direct_scopes(self):
        original = verify_native.CASES/'maven-tree-resolved-contract'
        with tempfile.TemporaryDirectory() as tmp:
            cases = Path(tmp)
            home = cases/original.name
            shutil.copytree(original, home)
            path = home/'input/dependency-tree.json'
            coordinates, edges, scopes = verify_native.maven_tree(path)
            leaf = ('invalid.example:benchmark-leaf', '3.1.0')
            self.assertNotIn((leaf, 'maven', 'runtime'), scopes)
            tree = verify_native.read(path)
            mid, tests = tree['children']
            tree['children'] = [mid, tests, *mid.pop('children')]
            path.write_text(json.dumps(tree))
            moved_coordinates, moved_edges, moved_scopes = verify_native.maven_tree(path)
            self.assertEqual(moved_coordinates, coordinates)
            self.assertEqual(moved_edges, set())
            self.assertEqual(len(edges), 1)
            self.assertEqual(moved_scopes - scopes, {(leaf, 'maven', 'runtime')})
            with patch.object(verify_native, 'CASES', cases):
                with self.assertRaisesRegex(ValueError, 'edges'):
                    list(verify_native.verify_maven_tree())


class MavenModels(unittest.TestCase):
    def test_unavailable_maven_bom_leaves_version_unknown_and_scope_is_checked(self):
        original = verify_native.CASES/'maven-interactions-06-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            pom = home/'input/pom.xml'
            incomplete, roots = verify_native.read_maven_local.maven_local_declarations(pom)
            self.assertTrue(incomplete)
            self.assertIn((('org.benchmark:benchmark-core', None), 'maven', 'compile'), roots)
            contents = pom.read_text()
            marker = '<artifactId>benchmark-core</artifactId>'
            self.assertEqual(contents.count(marker), 1)
            pom.write_text(contents.replace(marker, marker + '<scope>test</scope>'))
            with self.assertRaisesRegex(ValueError, 'root scopes'):
                list(verify_native.verify_maven_local_declarations())

    def test_maven_unused_parent_management_version_supplies_exclusion_evidence(self):
        original = verify_native.CASES/'maven-local-parent-default-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            parent = home/'input/pom.xml'
            contents = parent.read_text()
            self.assertIn('9.9.9', contents)
            parent.write_text(contents.replace('9.9.9', '9.9.8'))
            child = home/'input/app/pom.xml'
            model_output = f'{child}\torg.benchmark:benchmark-core\t1.2.0\tcompile\n'
            with patch.object(verify_native, 'command', return_value=model_output):
                with self.assertRaisesRegex(ValueError, 'forbidden_packages'):
                    list(verify_native.verify_maven(Path('/unused')))

    def test_maven_range_does_not_supply_its_lower_bound_as_a_version(self):
        home = verify_native.CASES/'maven-version-requirements-contract'
        original = (home/'input/pom.xml').read_text()
        self.assertIn('[2.0,)', original)
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            copy = Path(tmp)/home.name
            shutil.copytree(home, copy)
            (copy/'input/pom.xml').write_text(original.replace('[2.0,)', '2.0'))
            with self.assertRaisesRegex(ValueError, 'coordinates'):
                list(verify_native.verify_maven_requirements())

    def test_maven_uses_only_interaction_projects_with_local_models(self):
        cases = verify_native.CASES
        actual = {p.relative_to(cases).parts[0] for p in verify_native.maven_projects()
                  if p.relative_to(cases).parts[0].startswith('maven-interactions-')}
        want = set()
        for path in cases.glob('maven-interactions-*/evidence/conditions.json'):
            conditions = verify_native.read(path)
            if conditions['parent'] == 'none' and conditions['version'] in {'explicit', 'managed'}:
                want.add(path.parents[1].name)
        self.assertTrue(want)
        self.assertEqual(actual, want)

    def test_nested_maven_projects_supply_edges_only_for_in_scope_owners(self):
        original = verify_native.CASES/'maven-interactions-05-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            main = home/'input/pom.xml'
            nested = home/'input/nested/pom.xml'
            model_output = (
                f'{main}\torg.benchmark:benchmark-core\t1.2.3\truntime\n'
                f'{main}\torg.benchmark:benchmark-tools\t3.1.0\tcompile\n'
                f'{nested}\torg.benchmark:benchmark-core\t2.2.3\truntime\n'
                f'{nested}\torg.benchmark:benchmark-tools\t4.1.0\tcompile\n'
            )
            with patch.object(verify_native, 'command', return_value=model_output):
                row, = verify_native.verify_maven(Path('/unused'))
                self.assertEqual(row['case'], home.name)
                self.assertEqual(row['checked'], [
                    'coordinates', 'declared_origins', 'dependency_edges', 'root_scopes', 'root_targets',
                ])
                self.assertEqual(row['outside_reader_scope'], [])
                pom = nested.read_text()
                self.assertIn('<artifactId>benchmark-app-1</artifactId>', pom)
                nested.write_text(pom.replace('<artifactId>benchmark-app-1</artifactId>',
                                              '<artifactId>benchmark-core</artifactId>', 1)
                                  .replace('<version>0.1.0</version>', '<version>1.2.3</version>', 1))
                with self.assertRaisesRegex(ValueError, 'edges'):
                    list(verify_native.verify_maven(Path('/unused')))

    def test_scopes_and_versions_belong_to_each_application(self):
        child = Path('parent/input/app/pom.xml')
        app = Path('bom/input/pom.xml')
        empty = Path('empty/input/pom.xml')
        output = (f'{app}\torg.example:core\t2.0.0\tcompile\n'
                  f'{child}\torg.example:core\t1.0.0\truntime\n')
        self.assertEqual(verify_native.maven_scopes([child, app, empty], output), {
            child: {(('org.example:core', '1.0.0'), 'runtime')},
            app: {(('org.example:core', '2.0.0'), 'compile')},
            empty: set(),
        })


class ComposerGraph(unittest.TestCase):
    def test_locked_links_use_physical_versions_and_manifest_scopes(self):
        origin = ['vcs', 'https://code.example.invalid/core.git', 'a' * 40]
        lock = {
            'records': {
                '/packages-dev/0': dict(name='demo/core', version='v1.0.0', origin=origin,
                                        requires=['demo/fork']),
                '/packages/0': dict(name='demo/fork', version='vnext', origin=None, requires=[]),
            },
            'roots': {'prod': [], 'dev': ['demo/core']},
        }
        core, fork = ('demo/core', '1.0.0'), ('demo/fork', 'vnext')
        coords, edges, scopes, records = verify_native.composer_graph(lock)
        self.assertEqual(coords, {core, fork})
        self.assertEqual(edges, {(core, fork)})
        self.assertEqual(scopes, {(core, 'dev')})
        self.assertEqual(records, {('input/composer.lock', '/packages-dev/0', core, tuple(origin)),
                                   ('input/composer.lock', '/packages/0', fork, None)})

    def test_duplicate_locked_names_are_ambiguous(self):
        row = dict(name='demo/core', version='1.0.0', origin=None, requires=[])
        records = {'/packages/0': row, '/packages-dev/0': dict(row, version='2.0.0')}
        with self.assertRaisesRegex(ValueError, 'ambiguous Composer package demo/core'):
            verify_native.composer_graph({'records': records, 'roots': {}})


class YarnBerryGraph(unittest.TestCase):
    def test_swapping_equal_version_targets_preserves_only_coordinate_edges(self):
        home = verify_native.CASES/'yarn-berry-left-grouped-contract'
        other = verify_native.CASES/'yarn-berry-left-tarball-contract'
        pop = verify_native.population(other, 'npm')
        ids = {p['id']: (p['name'], p['version']) for p in pop['packages']}
        edges = {(ids[e['from']], ids[e['to']]) for e in pop['dependencies']}
        links = {tuple((e[k]['input'], e[k]['pointer']) for k in ('from', 'to'))
                 for e in pop['record_dependencies']}
        with self.assertRaisesRegex(ValueError, 'record dependencies'):
            verify_native.check(home, 'npm', set(ids.values()), direct=None, edges=edges, record_edges=links)


class ClosedLockExclusions(unittest.TestCase):
    def test_npm_queried_package_is_no_longer_absent_when_in_the_raw_lock(self):
        home = verify_native.CASES/'npm-readme-baseline-contract'
        original = home/'input/package-lock.json'
        inventory = verify_native.read_lock_exclusions.npm_lock_inventory(original)
        sample = ('benchmark-sample', '9.9.9')
        self.assertEqual(verify_native.closed_lock_exclusions(home, inventory, inventory), {sample})
        lock = verify_native.read(original)
        lock['packages']['node_modules/benchmark-sample'] = {'version': sample[1]}

        with tempfile.TemporaryDirectory() as tmp:
            changed = Path(tmp)/original.name
            changed.write_text(json.dumps(lock))
            observed = verify_native.read_lock_exclusions.npm_lock_inventory(changed)
        self.assertEqual(observed, inventory | {sample})
        with self.assertRaisesRegex(ValueError, 'complete lock inventories disagree'):
            verify_native.closed_lock_exclusions(home, inventory, observed)
        self.assertEqual(verify_native.closed_lock_exclusions(home, observed, observed), set())

    def test_pnpm_exclusion_requires_consistent_package_and_snapshot_tables(self):
        home = verify_native.CASES/'pnpm-interactions-01-contract'
        original = home/'input/pnpm-lock.yaml'
        contents = original.read_text()
        snapshot = '\n  benchmark-leaf@1.0.0: {}'
        self.assertEqual(contents.count(snapshot), 1)
        with tempfile.TemporaryDirectory() as tmp:
            changed = Path(tmp)/original.name
            changed.write_text(contents.replace(snapshot, ''))
            with self.assertRaisesRegex(ValueError, 'pnpm packages and snapshot bases disagree'):
                verify_native.read_lock_exclusions.pnpm_lock_inventory(changed)


class PnpmGraph(unittest.TestCase):
    def test_override_exclusion_requires_agreement_with_workspace_and_absence(self):
        target = ('benchmark-unused', '7.0.0')
        graph = {'unusedExactOverrides': [target]}
        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp)/'pnpm-lock.yaml'
            workspace = lock.with_name('pnpm-workspace.yaml')
            self.assertIsNone(verify_native.pnpm_override_exclusions(lock, graph, set()))
            workspace.write_text('overrides:\n  benchmark-unused: 7.0.1\n')
            self.assertEqual(verify_native.pnpm_override_exclusions(lock, graph, set()), set())
            workspace.write_text('overrides:\n  benchmark-unused: 7.0.0\n')
            self.assertEqual(verify_native.pnpm_override_exclusions(lock, graph, set()), {target})
            self.assertEqual(verify_native.pnpm_override_exclusions(lock, graph, {target}), set())

    def test_v6_shared_leaf_keeps_both_slash_prefixed_peer_records(self):
        core = ('@benchmark/core', '1.0.0')
        leaf = ('benchmark-leaf', '1.0.0')
        variants = [f'/@benchmark/core@1.0.0(peer@{v}.0.0)' for v in (1, 2)]
        target = '/benchmark-leaf@1.0.0'
        graph = {
            'lockfileVersion': '6.0',
            'records': [(key, *core, None) for key in variants] + [(target, *leaf, None)],
            'edges': [(key, target) for key in variants],
            'roots': [], 'links': [],
        }
        _, edges, _, records, links = verify_native.node_lock_graph(Path('pnpm-lock.yaml'), graph)
        self.assertEqual(edges, {(core, leaf)})
        source = 'input/pnpm-lock.yaml'
        end = (source, '/0/packages/~1benchmark-leaf@1.0.0')
        starts = {(source, f'/0/packages/~1@benchmark~1core@1.0.0(peer@{v}.0.0)') for v in (1, 2)}
        self.assertEqual(links, {(start, end) for start in starts})
        self.assertEqual({(path, ptr) for path, ptr, _, _ in records}, starts | {end})

    def test_same_coordinate_with_another_peer_fails_only_the_record_edge(self):
        home = verify_native.CASES/'pnpm-bridge-peer-v1-contract'
        bridge = 'benchmark-bridge@1.0.0(benchmark-peer@1.0.0)'
        first = '@benchmark/core@1.2.3(benchmark-peer@1.0.0)'
        second = '@benchmark/core@1.2.3(benchmark-peer@2.0.0)'
        graph = {
            'lockfileVersion': '9.0',
            'records': [(bridge, 'benchmark-bridge', '1.0.0', None),
                        (first, '@benchmark/core', '1.2.3', None),
                        (second, '@benchmark/core', '1.2.3', None),
                        ('benchmark-peer@1.0.0', 'benchmark-peer', '1.0.0', None),
                        ('benchmark-peer@2.0.0', 'benchmark-peer', '2.0.0', None)],
            'edges': [(bridge, first), (first, 'benchmark-peer@1.0.0'), (second, 'benchmark-peer@2.0.0')],
            'roots': [], 'links': [],
        }
        path = home/'input/pnpm-lock.yaml'
        coords, edges, _, _, links = verify_native.node_lock_graph(path, graph)
        result = verify_native.check(home, 'npm', coords, edges=edges, direct=None, record_edges=links)
        self.assertIn('record_dependencies', result['checked'])
        graph['edges'][0] = bridge, second
        coords, edges, _, _, wrong = verify_native.node_lock_graph(path, graph)
        with self.assertRaisesRegex(ValueError, 'record dependencies'):
            verify_native.check(home, 'npm', coords, edges=edges, direct=None, record_edges=wrong)


class PnpmRuntime(unittest.TestCase):
    def test_runtime_version_change_keeps_registry_inventory(self):
        original = verify_native.CASES/'runtime-pnpm-runtime-protocol-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            lock = home/'input/pnpm-lock.yaml'
            root = home/'input/package.json'
            expected = {('node', '18.19.1')}
            self.assertEqual(verify_native.read_pnpm_runtime.pnpm_runtime_coordinates(lock), expected)
            for file in (lock, root):
                original_text = file.read_text()
                self.assertIn('22.14.0', original_text)
                file.write_text(original_text.replace('22.14.0', '22.14.1'))
            row, = verify_native.verify_pnpm_runtime()
            self.assertEqual(row['checked'], ['coordinates'])
            self.assertEqual(verify_native.read_pnpm_runtime.pnpm_runtime_coordinates(lock), expected)

            workspace = home/'input/packages/legacy/package.json'
            for file in (lock, workspace):
                file.write_text(file.read_text().replace('18.19.1', '18.19.2'))
            with self.assertRaisesRegex(ValueError, 'coordinates'):
                list(verify_native.verify_pnpm_runtime())


class NpmGraph(unittest.TestCase):
    def test_peer_constraints_do_not_create_dependencies(self):
        plugin, host = ('plugin', '1.0.0'), ('host', '1.0.0')
        for kind in ['prod', 'optional', 'peer', 'peerOptional']:
            with self.subTest(kind=kind):
                child = dict(location='node_modules/host', type=kind)
                nodes = [
                    dict(location='', dependencies=[dict(location='node_modules/plugin', type='prod'), child]),
                    dict(location='node_modules/plugin', name='plugin', version='1.0.0', dependencies=[child]),
                    dict(location='node_modules/host', name='host', version='1.0.0', dependencies=[]),
                ]
                packages, edges, scopes = verify_native.npm_graph(nodes)
                self.assertEqual(set(packages.values()), {plugin, host})
                if kind in {'prod', 'optional'}:
                    self.assertEqual(edges, {(plugin, host)})
                    self.assertEqual(scopes, {(plugin, 'prod'), (host, kind)})
                else:
                    self.assertEqual(edges, set())
                    self.assertEqual(scopes, {(plugin, 'prod')})


class NpmOrigin(unittest.TestCase):
    def test_legacy_lock_distinguishes_git_revision_and_local_member_path(self):
        cases = verify_native.CASES
        v1 = verify_native.read(cases/'npm-v1-git-origins-contract/input/package-lock.json')
        locator = v1['dependencies']['benchmark-core']['version']
        url, revision = locator.removeprefix('git+').split('#')
        git = dict(location='node_modules/benchmark-core', name='benchmark-core', version=None,
                   resolved=locator, origin=['vcs', url, revision])
        self.assertEqual(verify_native.npm_legacy_origin(v1, git), ('vcs', url, revision))
        v1['dependencies']['benchmark-core']['resolved'] = 'https://mirror.example.invalid/core.tgz'
        with self.assertRaisesRegex(ValueError, 'conflicting npm v1 Git locators'):
            verify_native.npm_legacy_origin(v1, git)

        v2 = verify_native.read(cases/'npm-v2-local-link-contract/input/package-lock.json')
        member = dict(location='leaf', name='benchmark-local', version='2.0.0',
                      resolved=None, origin=None)
        self.assertIsNone(verify_native.npm_legacy_origin(v2, member))
        v2['packages']['node_modules/benchmark-local']['resolved'] = 'https://mirror.example.invalid/leaf.tgz'
        with self.assertRaisesRegex(ValueError, 'unsupported npm v2 local link'):
            verify_native.npm_legacy_origin(v2, member)

    def test_only_literal_resolved_values_count_as_explicit_origins(self):
        url = 'https://mirror.example.invalid/leaf.tgz'
        node = dict(location='node_modules/leaf', resolved=url, origin=['download_url', url, None])
        self.assertIsNone(verify_native.npm_origin({}, node))
        self.assertEqual(verify_native.npm_origin({'resolved': url}, node), ('download_url', url, None))
        for value in [None, '', 'https://other.example.invalid/leaf.tgz']:
            with self.assertRaisesRegex(ValueError, 'inconsistent npm resolved'):
                verify_native.npm_origin({'resolved': value}, node)


def target(framework, version, rid=None):
    return {
        'framework': framework, 'rid': rid,
        'libraries': [
            dict(type='package', name='Core', version=version, dependencies=['LEAF']),
            dict(type='package', name='Leaf', version=version, dependencies=[]),
            dict(type='project', name='Bridge', version='0.1.0', dependencies=['Tools']),
            dict(type='package', name='Tools', version='5.0.0', dependencies=[]),
        ],
    }


class NuGetCache(unittest.TestCase):
    def test_swapped_recorded_origins_change_the_result_with_the_same_coordinates(self):
        original = verify_native.CASES/'nuget-cache-recorded-origins-contract'
        with tempfile.TemporaryDirectory() as tmp, patch.object(verify_native, 'CASES', Path(tmp)):
            home = Path(tmp)/original.name
            shutil.copytree(original, home)
            inputs = home/'input'
            row, = verify_native.verify_nuget_cache()
            self.assertEqual(row['checked'], ['coordinates', 'recorded_origins'])
            coordinates, origins = verify_native.read_nuget_cache.nuget_cache_graph(inputs)
            first, second = sorted(inputs.rglob('.nupkg.metadata'))
            left, right = (verify_native.read(path) for path in (first, second))
            self.assertNotEqual(left['source'], right['source'])
            left['source'], right['source'] = right['source'], left['source']
            first.write_text(json.dumps(left))
            second.write_text(json.dumps(right))

            swapped_coordinates, swapped_origins = verify_native.read_nuget_cache.nuget_cache_graph(inputs)
            self.assertEqual(swapped_coordinates, coordinates)
            self.assertEqual({locator for _, locator in swapped_origins}, {locator for _, locator in origins})
            with self.assertRaisesRegex(ValueError, 'recorded origins'):
                list(verify_native.verify_nuget_cache())


class NuGetGraph(unittest.TestCase):
    def test_lock_direct_entries_belong_to_their_target_and_keep_incoming_edges(self):
        first = dict(target('net8.0', '1.0.0'), direct=['CORE'])
        second = dict(target('net9.0', '1.0.0'), direct=['Core', 'leaf'])
        for item in (first, second):
            item['libraries'][2]['version'] = None  # Project entries have no resolved package version.
        coords, edges, roots = verify_native.nuget_graph({'targets': [first, second]})
        core, leaf, tools = ('core', '1.0.0'), ('leaf', '1.0.0'), ('tools', '5.0.0')
        self.assertEqual(coords, {core, leaf, tools})
        self.assertEqual(edges, {(core, leaf)})
        self.assertEqual(roots, {(core, 'net8.0'), (core, 'net9.0'), (leaf, 'net9.0'),
                                 (tools, 'net8.0'), (tools, 'net9.0')})

    def test_lock_package_requires_a_resolved_version(self):
        item = dict(target('net8.0', '1.0.0'), direct=['Core'])
        item['libraries'][1]['version'] = None
        with self.assertRaisesRegex(ValueError, 'net8.0: missing package version for leaf'):
            verify_native.nuget_graph({'targets': [item]})

    def test_versions_and_project_roots_are_resolved_per_target(self):
        assets = {
            'groups': {'net8.0': ['CORE >= 1.0.0', 'Bridge >= 0.1.0'], 'net9.0': ['Core >= 2.0.0']},
            'targets': [target('net8.0', '1.0.0'), target('net8.0', '1.0.0', 'linux-x64'),
                        target('net9.0', '2.0.0')],
        }
        coords, edges, roots = verify_native.nuget_graph(assets)
        tools = ('tools', '5.0.0')
        versions = {'net8.0': '1.0.0', 'net8.0/linux-x64': '1.0.0', 'net9.0': '2.0.0'}
        self.assertEqual(coords, {tools} | {(n, v) for n in ('core', 'leaf') for v in versions.values()})
        self.assertEqual(edges, {(('core', v), ('leaf', v)) for v in versions.values()})
        self.assertEqual(roots, {(('core', v), name) for name, v in versions.items()} |
                         {(tools, name) for name in versions})

    def test_missing_and_ambiguous_target_libraries_fail(self):
        first, second = target('net8.0', '1.0.0'), target('net9.0', '2.0.0')
        assets = {'groups': {'net8.0': ['Core'], 'net9.0': ['Core']}, 'targets': [first, second]}
        leaf = first['libraries'].pop(1)
        with self.assertRaisesRegex(ValueError, 'net8.0: missing dependency leaf'):
            verify_native.nuget_graph(assets)
        first['libraries'].extend([leaf, dict(leaf, name='LEAF', version='3.0.0')])
        with self.assertRaisesRegex(ValueError, 'net8.0: ambiguous'):
            verify_native.nuget_graph(assets)
