import copy
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import io
import zipfile
import itertools

spec = importlib.util.spec_from_file_location('corpus', Path(__file__).resolve().parents[1]/'tools/validate.py')
corpus = importlib.util.module_from_spec(spec)
spec.loader.exec_module(corpus)
ROOT = Path(__file__).resolve().parents[1]


class CorpusTests(unittest.TestCase):
    def test_observed_populations_are_recall_only(self):
        self.reset_case('alpine-3.23-arm64')
        self.change_expected(lambda d: d['populations'][0].update(
            metrics=['coordinate_recall', 'dependency_edges'], dependencies=[]))
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'recall-only'):
            corpus.validate(self.root)

    def test_observed_coordinate_changes_fail_even_with_new_hashes(self):
        for name in ['alpine-3.23-arm64', 'wolfi-python-arm64', 'debian-bookworm-arm64',
                     'pggb-0.7.4-amd64', 'ruby-3.3-arm64', 'node-24-arm64', 'composer-2.8-arm64']:
            data = self.read(ROOT/'cases'/name/'expected.json')
            for index, pop in enumerate(data['populations']):
                with self.subTest(case=name, population=pop['id']):
                    self.reset_case(name)
                    self.change_expected(lambda d: d['populations'][index]['packages'][0].update(version='0.0.0'))
                    with self.assertRaisesRegex(corpus.InvalidCorpus, 'evidence-only') as error:
                        corpus.validate(self.root)
                    for field in (name, pop['id'], pop['evidence'][0], '0.0.0'):
                        self.assertIn(field, str(error.exception))

    def test_observed_coordinates_are_complete_and_scoped(self):
        def swap_scopes(ps):
            ps[1]['id'], ps[2]['id'] = ps[2]['id'], ps[1]['id']

        for edit in [lambda ps: ps[0]['packages'].pop(),
                     lambda ps: ps[0]['packages'].append(dict(id='extra', name='extra', version='1')),
                     lambda ps: ps[1].update(evidence=ps[2]['evidence']),
                     swap_scopes,
                     lambda ps: ps.pop()]:
            self.reset_case('pggb-0.7.4-amd64')
            self.change_expected(lambda d: edit(d['populations']))
            with self.assertRaisesRegex(corpus.InvalidCorpus, 'evidence'):
                corpus.validate(self.root)

    def test_inventory_method_and_raw_format_are_checked(self):
        self.reset_case('node-24-arm64')
        self.change_case(lambda c: next(r for r in c['evidence'] if r['path'] == 'evidence/npm.json')
                         ['method'].update(arguments=['query']))
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'observation command'):
            corpus.validate(self.root)
        for name, filename, suffix in [('alpine-3.23-arm64', 'apk.txt', 'unreadable'),
                                       ('debian-bookworm-arm64', 'dpkg.tsv', 'bad columns'),
                                       ('ruby-3.3-arm64', 'gem.json', '[]')]:
            self.reset_case(name)
            path = self.home/'evidence'/filename
            path.write_text(path.read_text() + suffix)
            self.change_case(lambda c: next(r for r in c['evidence'] if r['path'] == 'evidence/'+filename)
                             .update(sha256=corpus.digest(path)))
            with self.assertRaisesRegex(corpus.InvalidCorpus, 'invalid inventory evidence'):
                corpus.validate(self.root)

    def test_distinct_dpkg_coordinates_preserve_epoch_and_exclude_removed(self):
        output = 'pkg\t1:2.0-3\tarm64\tii \npkg\t1:2.0-3\tamd64\tii \nold\t2\tall\trc \n'
        self.assertEqual(set(corpus.observed_packages._text_pairs('deb', output, False)), {('pkg', '1:2.0-3')})

    def test_archive_digest_binds_to_the_actual_input_and_metric(self):
        for case in ['npm-archive-payload-contract', 'gem-archive-payload-contract']:
            for patch in [lambda pop: pop['packages'][0].update(artifact_sha256='0'*64),
                          lambda pop: pop['packages'][0].pop('artifact_sha256'),
                          lambda pop: pop['metrics'].remove('artifact_sha256'),
                          lambda pop: pop.update(lifecycle='declared')]:
                with self.subTest(case=case):
                    self.reset_case(case)
                    self.change_expected(lambda ex: patch(ex['populations'][0]))
                    with self.assertRaises(corpus.InvalidCorpus):
                        corpus.validate(self.root)

    def test_archive_requires_its_own_metadata(self):
        for path in ['submission.gem', 'submission.tgz']:
            invalid = self.root/path
            invalid.write_bytes(b'not a package')
            with self.assertRaises(corpus.InvalidCorpus):
                corpus.fixture_file_limit(invalid)


    def test_pm_root_scopes_match_their_ecosystem_and_known_names(self):
        for case,patch in [('composer-interactions-01-contract',{'scope':'bundler','name':'declared'}),
                           ('bundler-interactions-01-contract',{'name':'dev'}),
                           ('deno-interactions-03-contract',{'scope':'node','name':'runtime'}),
                           ('bun-interactions-01-contract',{'scope':'deno','name':'dev'})]:
            self.reset_case(case)
            self.change_expected(lambda d:d['populations'][0]['root_dependencies'][0].update(patch))
            with self.assertRaises(corpus.InvalidCorpus):
                corpus.validate(self.root)

    def test_installed_runtime_needs_matching_observed_version_and_command(self):
        for patch in [{'version':'0.0.0'}, {'name':'python'}, {'evidence':'evidence/missing'}]:
            self.reset_case('node-24-arm64')
            self.change_expected(lambda ex: ex['installed_runtimes'][0].update(patch))
            with self.assertRaises(corpus.InvalidCorpus):
                corpus.validate(self.root)

    def test_toolchain_version_commands_preserve_raw_output(self):
        for case, name in [('go-1.26.11-arm64', 'go'), ('rustc-1.91.1-arm64', 'rustc')]:
            record = json.loads((ROOT/'cases'/case/'expected.json').read_text())['installed_runtimes'][0]
            case_data = json.loads((ROOT/'cases'/case/'case.json').read_text())
            method = next(e['method'] for e in case_data['evidence'] if e['path'] == record['evidence'])
            output = (ROOT/'cases'/case/record['evidence']).read_text()
            self.assertTrue(corpus.matches_observed_version(name, record['version'], method, output))
            for other in [output + 'extra line', 'prefix ' + output, record['version']]:
                self.assertFalse(corpus.matches_observed_version(name, record['version'], method, other))
            self.assertFalse(corpus.matches_observed_version(name, record['version'], {**method, 'arguments': []}, output))

    def test_runtime_claims_require_registered_scopes_and_sources(self):
        for patch in [{'scope':'not-a-project'}, {'input':'input/missing'}, {'selector':'line:9999'},
                      {'relation':'installed'}, {'selector':'not-a-selector'}]:
            self.reset_case('go-pseudo-version-contract')
            self.change_expected(lambda ex: ex['runtime_requirements'][0].update(patch))
            with self.assertRaises(corpus.InvalidCorpus):
                corpus.validate(self.root)

    def test_go_runtime_directives_must_be_unique(self):
        for case, path in [('go-pseudo-version-contract', 'input/go.mod'),
                           ('runtime-rust-go-workspace-contract', 'input/go.work')]:
            self.reset_case(case)
            original = (self.home/path).read_text()
            self.change_input(path, '// go 1.19.0\n' + original.replace('go1.24.2', 'go1.24.2 // toolchain go1.19.0'))
            corpus.validate(self.root)
            for key, value in [('go', '1.23.0'), ('go', '1.22.0'),
                               ('toolchain', 'go1.24.2'), ('toolchain', 'go1.23.0')]:
                with self.subTest(path=path, key=key, value=value):
                    self.change_input(path, f'\t{key} {value}\n' + original)
                    with self.assertRaisesRegex(corpus.InvalidCorpus, f'duplicate {key} directive'):
                        corpus.validate(self.root)

    def test_runtime_literals_and_pointers_are_bound_to_the_input(self):
        for patch in [{'selector': '/missing'}, {'selector': '/engines/npm'}, {'value': '0.0.0'},
                      {'selector': '/volta/node/0'}, {'selector': 'filename'}]:
            with self.subTest(patch=patch):
                self.reset_case('runtime-javascript-manifests-contract')
                self.change_expected(lambda d: d['runtime_requirements'][0].update(patch))
                with self.assertRaisesRegex(corpus.InvalidCorpus, 'runtime evidence mismatch'):
                    corpus.validate(self.root)

    def test_every_recorded_runtime_rejects_a_different_literal(self):
        for path in (ROOT/'cases').glob('*/expected.json'):
            for record in self.read(path).get('runtime_requirements', []):
                with self.subTest(case=path.parent.name, selector=record['selector'], name=record['name']):
                    source = path.parent/record['input']
                    corpus.runtime_evidence.verify(source, record, corpus.load)
                    with self.assertRaisesRegex(ValueError, 'runtime evidence mismatch'):
                        corpus.runtime_evidence.verify(source, dict(record, value='unrelated'), corpus.load)

    def test_pointer_decoding_distinguishes_keys_and_array_indices(self):
        resolve = corpus.runtime_evidence.resolve
        self.assertEqual(resolve({'': {'~/': ['v']}}, '//~0~1/0'), ('v', '0'))
        self.assertEqual(resolve({'01': 1}, '/01'), (1, '01'))
        for pointer in ['/-1', '/00', '/+0', '/~2', '/1']:
            with self.assertRaises((IndexError, ValueError)):
                resolve(['v'], pointer)

    def test_configuration_memberships_require_registered_unique_scopes(self):
        for patch in [{'package':'missing'}, {'input':'input/unknown/gradle.lockfile'},
                      {'configurations':[]}, {'configurations':['compileClasspath','compileClasspath']},
                      {'configurations':['invalid name']}]:
            self.reset_case('gradle-interactions-01-contract')
            self.change_expected(lambda d:d['populations'][0]['configuration_memberships'][0].update(patch))
            with self.assertRaises(corpus.InvalidCorpus):
                corpus.validate(self.root)
        self.reset_case('gradle-interactions-01-contract')
        self.change_expected(lambda d:d['populations'][0]['configuration_memberships'].pop())
        with self.assertRaisesRegex(corpus.InvalidCorpus,'omit packages'):
            corpus.validate(self.root)

    def test_bundler_selectors_bind_to_the_spec_and_single_registry(self):
        for patch in [{'pointer':'/lines/4'}, {'pointer':'/lines/03'}, {'pointer':'/lines/2'},
                      {'declared_origins':[{'kind':'declared_registry','url':'https://native.example.invalid/'}]}]:
            self.reset_case('bundler-paired-platforms-contract')
            self.change_expected(lambda d: d['populations'][0]['source_records'][0].update(patch))
            with self.assertRaises(corpus.InvalidCorpus):
                corpus.validate(self.root)

    def test_record_dependencies_require_registered_unique_endpoints(self):
        for mode in ['dangling', 'duplicate', 'missing-source-metric']:
            self.reset_case('pnpm-interactions-01-contract')
            def mutate(data):
                pop=data['populations'][0]
                if mode=='dangling':pop['record_dependencies'][0]['to']['pointer']='/0/snapshots/missing'
                elif mode=='duplicate':pop['record_dependencies'].append(copy.deepcopy(pop['record_dependencies'][0]))
                else:pop['metrics'].remove('source_records')
            self.change_expected(mutate)
            with self.assertRaises(corpus.InvalidCorpus):corpus.validate(self.root)

    def test_yaml_source_selector_must_resolve_to_its_identity(self):
        self.reset_case('yarn-berry-interactions-01-contract')
        self.change_expected(lambda d:d['populations'][0]['source_records'][0].update(pointer='/0/missing'))
        with self.assertRaises(corpus.InvalidCorpus):corpus.validate(self.root)

    def test_go_replacements_require_declared_targets_and_correct_version_kind(self):
        for patch in [{'package':'missing'}, {'kind':'local'}, {'version':None}, {'target':'https://example.invalid/fork'}, {'target':'../fork'}]:
            self.reset_case('go-interactions-25-contract')
            self.change_expected(lambda d:d['populations'][0]['replacements'][0].update(patch))
            with self.assertRaises(corpus.InvalidCorpus):corpus.validate(self.root)
        self.reset_case('go-interactions-49-contract')
        self.change_expected(lambda d:d['populations'][0]['replacements'][0].update(version='v1.0.0'))
        with self.assertRaises(corpus.InvalidCorpus):corpus.validate(self.root)

    def test_go_and_cargo_scopes_cannot_be_assigned_to_other_ecosystems(self):
        for name,patch in [('go-interactions-01-contract',{'scope':'base','name':''}),
                           ('cargo-interactions-01-contract',{'scope':'go','name':'direct'})]:
            self.reset_case(name)
            self.change_expected(lambda d:d['populations'][0]['root_dependencies'][0].update(patch))
            with self.assertRaises(corpus.InvalidCorpus):corpus.validate(self.root)

    def test_nuget_root_scopes_preserve_literal_targets(self):
        for patch in [{'scope':'base','name':''},{'name':'net8.0\nnet9.0'}]:
            self.reset_case('nuget-interactions-01-contract')
            self.change_expected(lambda d:d['populations'][0]['root_dependencies'][0].update(patch))
            with self.assertRaises(corpus.InvalidCorpus):corpus.validate(self.root)

    def test_maven_root_scopes_match_ecosystem_and_scope_vocabulary(self):
        for patch in [{'scope':'base','name':''},{'scope':'maven','name':'import'}, {'scope':'maven','name':'Runtime'}]:
            self.reset_case('maven-interactions-01-contract')
            self.change_expected(lambda d:d['populations'][0]['root_dependencies'][0].update(patch))
            with self.assertRaises(corpus.InvalidCorpus):corpus.validate(self.root)

    def test_source_record_must_reference_its_actual_lock_identity(self):
        self.reset_case('uv-interactions-01-contract')
        def swap(d):
            records=d['populations'][0]['source_records']
            records[0]['package'],records[1]['package']=records[1]['package'],records[0]['package']
        self.change_expected(swap)
        with self.assertRaisesRegex(corpus.InvalidCorpus,'identity differs'):
            corpus.validate(self.root)

    def test_root_dependencies_require_registered_targets_and_named_scopes(self):
        for patch in [{'to':'missing'},{'scope':'unknown'},{'scope':'extra','name':''},
                      {'scope':'base','name':'unexpected'},{'scope':'group','name':'DEV'}]:
            self.reset_case('uv-interactions-01-contract')
            self.change_expected(lambda d:d['populations'][0]['root_dependencies'][0].update(patch))
            with self.assertRaises(corpus.InvalidCorpus):corpus.validate(self.root)

    def test_interaction_rows_cover_every_selected_condition_pair(self):
        axes = {'topology':['diamond','cycle','missing'], 'source':['shared','split'],
                'layout':['single','nested'], 'versions':['same','two'], 'manifest':['fresh','stale']}
        names = list(axes)
        wanted = {(a,x,b,y) for a,b in itertools.combinations(names,2) for x in axes[a] for y in axes[b]}
        observed = set()
        for p in (ROOT/'cases').glob('npm-interactions-*/evidence/conditions.json'):
            row = self.read(p)
            self.assertEqual(set(row),set(axes))
            for name, value in row.items():
                self.assertIn(value, axes[name])
            observed.update((a,row[a],b,row[b]) for a,b in itertools.combinations(names,2))
        self.assertEqual(len(wanted),48)
        self.assertEqual(observed,wanted)

    def test_empty_inventory_is_an_explicit_closed_negative(self):
        self.reset_case('npm-empty-lock-contract')
        self.assertEqual(corpus.validate(self.root)['coordinate_expectations'], 0)
        self.change_expected(lambda d:d['populations'][0].update(metrics=['coordinate_recall']))
        with self.assertRaises(corpus.InvalidCorpus):
            corpus.validate(self.root)

    def test_empty_inventory_cannot_be_open_or_contain_expected_packages(self):
        for action in [lambda p:p.update(closed_world=False),
                       lambda p:p.update(packages=[{'id':'x','name':'unexpected','version':'1.0'}])]:
            self.reset_case('npm-empty-lock-contract')
            self.change_expected(lambda d:action(d['populations'][0]))
            with self.assertRaises(corpus.InvalidCorpus):
                corpus.validate(self.root)

    def test_source_record_selectors_are_registered_and_resolve(self):
        for update in [{'input':'evidence/not-an-input.json'}, {'pointer':'/packages/absent'},
                       {'pointer':'/packages/~2invalid'}, {'package':'missing'}]:
            self.reset_case('npm-interactions-01-contract')
            self.change_expected(lambda d:d['populations'][0]['source_records'][0].update(update))
            with self.assertRaises(corpus.InvalidCorpus):
                corpus.validate(self.root)

    def test_source_records_cannot_change_the_coordinate_origin_union(self):
        self.reset_case('npm-interactions-01-contract')
        self.change_expected(lambda d:d['populations'][0]['source_records'][0]['declared_origins'][0].update(url='https://different.example.invalid/artifact.tgz'))
        with self.assertRaises(corpus.InvalidCorpus):
            corpus.validate(self.root)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)/'corpus'
        self.root.mkdir()
        source = ROOT/'cases/npm-alias-lock-contract'
        self.home = self.root/'cases'/source.name
        shutil.copytree(source, self.home)
        self.write_catalog()

    def read(self, path):
        return json.loads(path.read_text())

    def write(self, path, data):
        path.write_text(json.dumps(data, indent=2)+'\n')

    def write_catalog(self):
        case = self.home/'case.json'
        self.write(self.root/'catalog.json', {'schema_version':1, 'cases':[{'id':self.home.name, 'path':str(case.relative_to(self.root)), 'sha256':corpus.digest(case)}]})

    def change_case(self, action):
        path = self.home/'case.json'
        d = self.read(path)
        action(d)
        self.write(path, d)
        self.write_catalog()

    def change_expected(self, action):
        path = self.home/'expected.json'
        d = self.read(path)
        action(d)
        self.write(path, d)
        self.change_case(lambda c: c['expectations'].update(sha256=corpus.digest(path)))

    def reset_case(self, name):
        shutil.rmtree(self.home)
        source = ROOT/'cases'/name
        self.home = self.root/'cases'/name
        shutil.copytree(source, self.home)
        self.write_catalog()

    def change_input(self, relative_path, content):
        path = self.home/relative_path
        path.write_text(content)
        def update(case):
            for ref in case['target']['files']+case['evidence']:
                if ref['path'] == relative_path:
                    ref['sha256'] = corpus.digest(path)
        self.change_case(update)

    def test_bulk_fixture_with_updated_hashes_fails(self):
        self.change_input('input/package.json', json.dumps({'padding':'x'*9000}))
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'not minimized'):
            corpus.validate(self.root)

    def test_unknown_version_is_explicit(self):
        self.reset_case('gemspec-unknown-root-version-contract')
        self.assertEqual(corpus.validate(self.root)['unknown_version_expectations'], 1)

    def test_null_without_unknown_status_fails(self):
        self.reset_case('gemspec-unknown-root-version-contract')
        self.change_expected(lambda d: d['populations'][0]['packages'][0].pop('version_status'))
        with self.assertRaises(corpus.InvalidCorpus):
            corpus.validate(self.root)

    def test_known_version_with_unknown_status_fails(self):
        self.reset_case('gemspec-unknown-root-version-contract')
        self.change_expected(lambda d: d['populations'][0]['packages'][0].update(version='9.9.9'))
        with self.assertRaises(corpus.InvalidCorpus):
            corpus.validate(self.root)

    def test_declared_origins_are_explicit_and_scoped(self):
        self.reset_case('pipenv-declared-origins-contract')
        self.assertEqual(corpus.validate(self.root)['cases'], 1)
        self.change_expected(lambda d: d['populations'][0]['packages'][0].pop('declared_origins'))
        with self.assertRaises(corpus.InvalidCorpus):
            corpus.validate(self.root)

    def test_recorded_origins_require_installation_metadata_scope(self):
        self.reset_case('composer-installed-runtime-contract')
        self.assertEqual(corpus.validate(self.root)['cases'], 1)
        self.change_expected(lambda d: d['populations'][0].update(lifecycle='resolved-declaration'))
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'recorded origins require installed metadata'):
            corpus.validate(self.root)

    def test_recorded_origins_require_explicit_expectations(self):
        self.reset_case('composer-installed-runtime-contract')
        self.change_expected(lambda d: d['populations'][0]['packages'][0].pop('recorded_origins'))
        with self.assertRaises(corpus.InvalidCorpus):
            corpus.validate(self.root)

    def test_invalid_declared_origins_fail(self):
        for patch in [
            {'url':'https://user:password@code.example.invalid/library.git'},
            {'url':'https://code.example.invalid/library.git?token=example'},
            {'kind':'download_url','revision':'v1'},
            {'revision':'../invalid'},
            {'subdirectory':'../outside'},
        ]:
            with self.subTest(patch=patch):
                self.reset_case('pipenv-declared-origins-contract')
                self.change_expected(lambda d: d['populations'][0]['packages'][0]['declared_origins'][0].update(patch))
                with self.assertRaises(corpus.InvalidCorpus):
                    corpus.validate(self.root)

    def test_duplicate_declared_origin_fails(self):
        self.reset_case('pipenv-declared-origins-contract')
        self.change_expected(lambda d: d['populations'][0]['packages'][0]['declared_origins'].append(
            d['populations'][0]['packages'][0]['declared_origins'][0].copy()))
        with self.assertRaises(corpus.InvalidCorpus):
            corpus.validate(self.root)

    def test_invalid_toml_with_updated_hashes_fails(self):
        self.reset_case('uv-registry-dependency-contract')
        self.change_input('input/uv.lock', 'version = [\n')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'invalid TOML'):
            corpus.validate(self.root)

    def test_invalid_yaml_with_updated_hashes_fails(self):
        self.reset_case('pnpm-v9-snapshots-contract')
        self.change_input('input/pnpm-lock.yaml', 'packages: [\n')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'invalid YAML'):
            corpus.validate(self.root)

    def test_invalid_conan_json_with_updated_hashes_fails(self):
        self.reset_case('conan-v1-host-build-contract')
        self.change_input('input/conan.lock', '{"version": "0.4",\n')
        with self.assertRaises(corpus.InvalidCorpus):
            corpus.validate(self.root)

    def test_invalid_pub_yaml_with_updated_hashes_fails(self):
        self.reset_case('pub-hosted-git-path-contract')
        self.change_input('input/pubspec.lock', 'packages: [\n')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'invalid YAML'):
            corpus.validate(self.root)

    def test_minimized_artifact_and_installed_database_contracts(self):
        for name in ['jar-bundled-inventory-contract', 'war-provided-inventory-contract',
                     'wheel-artifact-identity-contract', 'nuget-artifact-identity-contract',
                     'deb-artifact-epoch-contract', 'rpm-artifact-epoch-contract',
                     'rpm-sqlite-capability-contract']:
            with self.subTest(case=name):
                self.reset_case(name)
                self.assertEqual(corpus.validate(self.root)['cases'], 1)

    def change_binary(self, name, data):
        p = self.home/name
        p.write_bytes(data)
        def update(case):
            for ref in case['target']['files']+case['evidence']:
                if ref['path'] == name:
                    ref['sha256'] = corpus.digest(p)
        self.change_case(update)

    def test_invalid_zip_with_updated_hash_fails(self):
        self.reset_case('jar-bundled-inventory-contract')
        self.change_binary('input/misleading-9.9.9.jar', b'not a ZIP')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'invalid ZIP'):
            corpus.validate(self.root)

    def test_large_compressed_member_fails(self):
        self.reset_case('jar-bundled-inventory-contract')
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('padding', b'x'*9000)
        self.change_binary('input/misleading-9.9.9.jar', stream.getvalue())
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'member is not minimized'):
            corpus.validate(self.root)

    def test_binary_size_limit_is_not_unbounded(self):
        self.reset_case('rpm-artifact-epoch-contract')
        self.change_binary('input/misleading-name-9.9.9.noarch.rpm', bytes.fromhex('edabeedb')+b'x'*65536)
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'not minimized'):
            corpus.validate(self.root)

    def test_invalid_xml_with_updated_hashes_fails(self):
        self.reset_case('maven-property-version-contract')
        self.change_input('input/pom.xml', '<project>')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'invalid XML'):
            corpus.validate(self.root)

    def test_nuget_cache_rejects_malformed_records_even_with_updated_hashes(self):
        for pattern, contents, error in (
            ('.nupkg.metadata', '{"version":2,"source":', 'Expecting value'),
            ('*.nuspec', '<package>', 'invalid XML'),
        ):
            with self.subTest(pattern=pattern):
                self.reset_case('nuget-cache-recorded-origins-contract')
                path = next((self.home/'input').rglob(pattern))
                self.change_input(path.relative_to(self.home).as_posix(), contents)
                with self.assertRaisesRegex(corpus.InvalidCorpus, error):
                    corpus.validate(self.root)

    def test_gradle_module_metadata_rejects_duplicate_json_keys_after_rehash(self):
        self.reset_case('gradle-module-metadata-contract')
        path, = (self.home/'input').glob('*.module')
        self.change_input(path.relative_to(self.home).as_posix(),
                          '{"formatVersion":"1.1","formatVersion":"1.1"}')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'duplicate JSON key'):
            corpus.validate(self.root)

    def test_invalid_bom_pom_with_updated_hashes_fails(self):
        self.reset_case('maven-local-bom-default-contract')
        self.change_input('input/repo/org/benchmark/benchmark-bom/1.0.0/benchmark-bom-1.0.0.pom', '<project>')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'invalid XML'):
            corpus.validate(self.root)

    def test_repository_corpus(self):
        result = corpus.validate(ROOT)
        self.assertEqual(result['cases'], len(self.read(ROOT/'catalog.json')['cases']))
        self.assertGreater(result['coordinate_expectations'], 0)

    def test_valid_isolated_case(self):
        self.assertEqual(corpus.validate(self.root)['coordinate_expectations'], 2)

    def test_changed_fixture_bytes_fail(self):
        path = self.home/'input/package.json'
        path.write_text(path.read_text()+' ')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'hash mismatch'):
            corpus.validate(self.root)

    def test_path_traversal_fails(self):
        self.change_case(lambda c: c['expectations'].update(path='../elsewhere.json'))
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'unsafe path'):
            corpus.validate(self.root)

    def test_symlink_input_fails(self):
        path = self.home/'input/package.json'
        original = path.read_bytes()
        path.unlink()
        outside = self.root/'outside.json'
        outside.write_bytes(original)
        path.symlink_to(outside)
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'symlink'):
            corpus.validate(self.root)

    def test_duplicate_coordinates_fail(self):
        def change(d):
            other = copy.deepcopy(d['populations'][0]['packages'][0])
            other['id'] = 'another-id'
            d['populations'][0]['packages'].append(other)
        self.change_expected(change)
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'duplicate expected'):
            corpus.validate(self.root)

    def test_dangling_edge_fails(self):
        self.change_expected(lambda d: d['populations'][0]['dependencies'][0].update(to='absent'))
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'dangling dependency'):
            corpus.validate(self.root)

    def test_precision_on_open_population_fails(self):
        self.change_expected(lambda d: d['populations'][0].update(closed_world=False))
        with self.assertRaises(corpus.InvalidCorpus):
            corpus.validate(self.root)

    def test_unregistered_file_fails(self):
        (self.home/'accidental-output.json').write_text('{}')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'unregistered case files'):
            corpus.validate(self.root)

    def test_duplicate_json_keys_fail(self):
        (self.root/'catalog.json').write_text('{"schema_version":1,"schema_version":1,"cases":[]}')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'duplicate JSON key'):
            corpus.validate(self.root)

    def test_unregistered_case_fails(self):
        (self.root/'cases/unregistered').mkdir()
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'unregistered case directory'):
            corpus.validate(self.root)

    def test_mutable_image_fails(self):
        source = ROOT/'cases/alpine-3.23-arm64'
        shutil.rmtree(self.home)
        self.home = self.root/'cases'/source.name
        shutil.copytree(source, self.home)
        self.change_case(lambda c: c['target'].update(reference='alpine:latest'))
        with self.assertRaises(corpus.InvalidCorpus):
            corpus.validate(self.root)

    def test_unknown_expectation_field_fails(self):
        self.change_expected(lambda d: d['populations'][0].update(scanner_results=[]))
        with self.assertRaises(corpus.InvalidCorpus):
            corpus.validate(self.root)

    def test_array_catalog_fails(self):
        (self.root/'catalog.json').write_text('[]')
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'expected JSON object'):
            corpus.validate(self.root)

    def test_wrong_config_digest_fails(self):
        source = ROOT/'cases/alpine-3.23-arm64'
        shutil.rmtree(self.home)
        self.home = self.root/'cases'/source.name
        shutil.copytree(source, self.home)
        self.change_case(lambda c: c['target'].update(config_digest='sha256:'+'0'*64))
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'image config mismatch'):
            corpus.validate(self.root)

    def test_contradictory_negative_fails(self):
        def change(d):
            pop = d['populations'][0]
            pop['metrics'].append('forbidden_packages')
            pop['forbidden_packages'] = [{'name':pop['packages'][0]['name'],'version':pop['packages'][0]['version']}]
        self.change_expected(change)
        with self.assertRaisesRegex(corpus.InvalidCorpus, 'contradictory negative'):
            corpus.validate(self.root)


if __name__ == '__main__':
    unittest.main()
