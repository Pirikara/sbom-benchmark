"""Checks on the projection from reader output to corpus claims."""
import unittest

from tools import verify_native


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


class NuGetAssets(unittest.TestCase):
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
