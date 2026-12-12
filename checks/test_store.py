import unittest, tempfile, json, hashlib
from unittest.mock import patch
from pathlib import Path
from store_check import inspect,inventory

class Check(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=r=Path(t.name)
        for name in ['modules/example','img','themes','pub/media','vendor/composer']:
            (r/name).mkdir(parents=True)
        for name in ['img/file','pub/media/file','composer.lock']:
            (r/name).write_bytes(b'abc')
        (r/'vendor/composer/installed.json').write_text(json.dumps({'packages':[{'name':'magento/product-community-edition','version':'2.4.8-p3'}]}))
    def test_magento(self):
        self.assertIn('lock',inspect('magento',self.root)['issues'][0])
        with patch('store_check.LOCK',hashlib.sha256(b'abc').hexdigest()):
            self.assertFalse(inspect('magento',self.root)['issues'])
            (self.root/'vendor/composer/installed.json').write_text('{"packages":[]}')
            self.assertTrue(inspect('magento',self.root)['issues'])
    def test_prestashop(self):
        report=inspect('prestashop',self.root)
        self.assertEqual(report['directory_counts']['modules'],1)
        self.assertEqual(report['media']['bytes'],3)
        self.assertFalse(report['issues'])
    def test_missing(self):
        (self.root/'img/file').unlink()
        self.assertTrue(inspect('prestashop',self.root)['issues'])
        (self.root/'img').rmdir()
        with self.assertRaises(OSError):inspect('prestashop',self.root)
    def test_link(self):
        import os
        os.link(self.root/'img/file',self.root/'img/other')
        self.assertEqual(inventory(self.root/'img')['review_entries'],2)

