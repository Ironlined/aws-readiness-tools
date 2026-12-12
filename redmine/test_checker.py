import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from redmine_check import RULES, assess, inspect_layout, inspect_files
import os

HERE=Path(__file__).resolve().parent
YES=dict.fromkeys(RULES,'yes')

class TestChecker(unittest.TestCase):
    def test_attachment_metadata(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            self.assertEqual(assess(YES,dict(scan=inspect_files(root)))['status'],'review')
            folder=root/'files/2026/12'
            folder.mkdir(parents=True)
            f=folder/'private-name'
            f.write_bytes(b'do not print')
            self.assertEqual(inspect_files(root),dict(ordinary=1,unsupported=0,unreadable=0))
            os.link(f,folder/'alias')
            result=assess(YES,dict(scan=inspect_files(root)))
            self.assertEqual(result['file_scan']['unsupported'],2)
            self.assertEqual(result['status'],'blocked')
            self.assertNotIn('private-name',json.dumps(result))

    def test_positive_and_every_negative(self):
        self.assertEqual(len(YES),11)
        self.assertEqual(assess(YES)['status'],'rehearse')
        for key in RULES:
            with self.subTest(key=key):
                self.assertEqual(assess(dict(YES,**{key:'no'}))['status'],
                                 'review' if key in ('source','capacity') else 'blocked')
                self.assertEqual(assess(dict(YES,**{key:'unsure'}))['status'],'review')
                self.assertEqual(assess({k:'yes' for k in YES if k!=key})['status'],'review')

    def test_runtime(self):
        self.assertEqual(assess(YES,dict(missing=['python3']))['status'],'blocked')
        self.assertEqual(assess(YES,dict(local=True))['status'],'review')
        from unittest.mock import patch
        from redmine_check import prerequisites
        with patch('sys.version_info',(3,10)), patch('shutil.which',return_value=None):
            missing=prerequisites()
            self.assertIn('mariadb-dump',missing)
            self.assertTrue(any('file_digest' in v for v in missing))
    def test_mixed(self):
        r=assess(dict(source='no',repos='no',login='no'))
        self.assertEqual(r['status'],'blocked')
        self.assertEqual(len(r['findings']),11)

    def test_probe(self):
        with tempfile.TemporaryDirectory() as path:
            root=Path(path)
            self.assertTrue(inspect_layout(root)['storage_review'])
            (root/'files').mkdir()
            ver=root/'lib/redmine/version.rb'
            ver.parent.mkdir(parents=True)
            ver.write_text(' MAJOR = 6\n MINOR = 0\n TINY = 9\n')
            self.assertEqual(inspect_layout(root),{'version':'6.0.9'})
            plugin=root/'plugins/sample/init.rb'
            plugin.parent.mkdir(parents=True)
            plugin.write_text("raise 'Never execute'")
            self.assertEqual(assess(YES,inspect_layout(root))['status'],'review')
            ver.write_text('MAJOR = 6\nMINOR = 1\nTINY = 6\n')
            self.assertEqual(inspect_layout(root)['source'],'no')

    def test_process(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'fixture.json'
            for data,rc in [(YES,0),({},1),({'login':'no'},3),({'key':'secret-marker'},2),([],2)]:
                f.write_text(json.dumps(data))
                r=subprocess.run([sys.executable,str(HERE/'redmine_check.py'),'--answers',str(f),'--json'],
                                 capture_output=True,text=True,timeout=10)
                self.assertEqual(r.returncode,rc)
                self.assertNotIn('secret-marker',r.stdout+r.stderr)
                if rc!=2:
                    self.assertEqual(json.loads(r.stdout)['status'],assess(data)['status'])

if __name__=='__main__':
    unittest.main()
