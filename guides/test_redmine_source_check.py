import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import redmine_source_check as tool


class Comparison(unittest.TestCase):
    def test_release_drift(self):
        a, b = [tool.REFERENCES[v] for v in ('6.0.9', '6.0.13')]
        self.assertEqual(a['db/migrate'], b['db/migrate'])
        self.assertNotEqual(a['app/models'], b['app/models'])
        self.assertNotEqual(b['db/migrate'], tool.REFERENCES['6.1.7']['db/migrate'])

    def test_independent_changes_and_missing_group(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            groups = ('db/migrate', 'app/models')
            for group in groups:
                (root / group).mkdir(parents=True)
                (root / group / 'x.rb').write_bytes(b'test')
            ref = {group: tool.fingerprint(root, group) for group in groups}
            with patch.dict(tool.REFERENCES, {'fixture': ref}):
                self.assertTrue(all(tool.check(root, 'fixture').values()))
                p = root / 'app/models/x.rb'
                p.write_bytes(b'edits')
                self.assertEqual(tool.check(root, 'fixture'), {'app/models': False, 'db/migrate': True})
                p.unlink()
                with self.assertRaises(ValueError):
                    tool.check(root, 'fixture')
