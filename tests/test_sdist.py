"""Read each synthetic source distribution independently of consumer code."""
from email.parser import BytesHeaderParser
import hashlib
import json
from pathlib import Path
import tarfile
import unittest


class SourceDistributions(unittest.TestCase):
    def test_metadata_and_compression(self):
        for label, suffix, magic in [('metadata', 'gz', b'\x1f\x8b'), ('legacy', 'bz2', b'BZh'),
                                     ('compression', 'bz2', b'\x1f\x8b')]:
            with self.subTest(label=label):
                case = Path(__file__).resolve().parents[1] / 'cases' / f'python-sdist-{label}-contract'
                archive, = (case / 'input').glob('*.tar.' + suffix)
                raw = archive.read_bytes()
                self.assertTrue(raw.startswith(magic))
                stem = archive.name.rsplit('.tar.', 1)[0]
                with tarfile.open(archive) as tar:
                    self.assertTrue(all(x.name.startswith(stem + '/') for x in tar))
                    headers = BytesHeaderParser().parsebytes(tar.extractfile(stem + '/PKG-INFO').read())
                    if label == 'metadata':
                        self.assertIn(stem + '/pyproject.toml', tar.getnames())
                        self.assertIn(stem + '/tests/sub/PKG-INFO', tar.getnames())
                pop, = json.loads((case / 'expected.json').read_text())['populations']
                pkg, = pop['packages']
                self.assertEqual((pkg['name'], pkg['version']), (headers['Name'].lower().replace('.', '-'), headers['Version']))
                self.assertEqual(pkg['artifact_sha256'], hashlib.sha256(raw).hexdigest())
                self.assertEqual(headers['Requires-Dist'], 'external-only')
                self.assertEqual(pop['dependencies'], [])
                self.assertEqual(pop['lifecycle'], 'artifact')
