import json, tempfile, unittest
from pathlib import Path
import ironlined_lightsail as cli

class Check(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
    def put(self,key,s):
        p=self.root/key
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(s)
    def test_apps(self):
        self.put("redmine/lib/redmine/version.rb","MAJOR = 6\nMINOR = 0\nTINY = 9")
        self.put("prestashop/htdocs/src/Core/Version.php"," public const VERSION = '9.1.1';")
        self.put("prestashop/htdocs/vendor/composer/installed.json",'{"packages":[]}')
        self.assertEqual([x["version"] for x in cli.inventory(self.root)],["9.1.1","6.0.9"])
        self.assertEqual(cli.inventory(self.root/"prestashop/htdocs")[0]["version"],"9.1.1")
    def test_nonstock(self):
        for patch in (3,4,5):
            self.put("vendor/composer/installed.json",json.dumps(dict(packages=[dict(name=cli.EDITION,version=f"2.4.8-p{patch}")])))
            self.put("composer.lock","private-placeholder")
            rows=cli.inventory(self.root)
            self.assertFalse(rows[0]["stock_lock"])
            self.assertEqual(rows[0]["status"],"separate migration review")
            self.assertNotIn("private-placeholder",str(rows))
            self.assertIn("Do not downgrade", rows[0]["next_step"])
            self.assertTrue(rows[0]["guide"].endswith("lightsail-magento-options.html"))

    def test_redmine_backup_is_not_a_stock_export(self):
        self.put("lib/redmine/version.rb", "MAJOR = 6\nMINOR = 1\nTINY = 6\nBRANCH = 'stable'\n")
        row, = cli.inventory(self.root)
        self.assertEqual(row["status"], "separate migration review")
        self.assertTrue(row["guide"].endswith("redmine-upgrade.html"))
        self.assertIn("manifest", row["next_step"])

    def test_redmine_branch(self):
        for branch in ("'devel'", "nil", "'stable'\nBRANCH = 'stable'"):
            self.put("lib/redmine/version.rb", "MAJOR = 6\nMINOR = 0\nTINY = 9\nBRANCH = " + branch)
            with self.assertRaises(ValueError):
                cli.inventory(self.root)

    def test_prestashop_other_sources(self):
        for version in ("8.2.7", "9.1.0", "9.2.1"):
            self.put("src/Core/Version.php", f"public const VERSION = '{version}';")
            row, = cli.inventory(self.root)
            self.assertEqual(row["status"], "separate migration review")
            self.assertIn("9.1.1 source manifest", row["next_step"])

    def test_ambiguous(self):
        for content in ["", "const VERSION = 'private';", "const VERSION = '9.1.1';\nconst VERSION = '9.1.1';"]:
            self.put("src/Core/Version.php",content)
            with self.assertRaises(ValueError):cli.inventory(self.root)
    def test_unsupported(self):
        self.put("lib/redmine/version.rb","MAJOR = 5\nMINOR = 0\nTINY = 9")
        self.assertEqual(cli.inventory(self.root)[0]["status"],"separate migration review")
        self.put("lib/redmine/version.rb","x"*65537)
        with self.assertRaises(ValueError):cli.inventory(self.root)
