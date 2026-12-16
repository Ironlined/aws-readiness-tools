from pathlib import Path
import os
import tempfile
import unittest
from compare_files import compare


class TestCopies(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.a, self.b = (Path(folder.name) / n for n in ("source", "restore"))
        for root in (self.a, self.b):
            (root / "year").mkdir(parents=True)

    def test_equal_counts_and_lengths_can_hide_corruption(self):
        for root in (self.a, self.b):
            (root / "year/image").write_bytes(b"abc")
        self.assertEqual(compare(self.a, self.b), dict(source=1, restored=1, changed=0, missing=0, extra=0))
        (self.b / "year/image").write_bytes(b"xyz")
        self.assertEqual(compare(self.a, self.b)["changed"], 1)
        (self.b / "year/image").rename(self.b / "new")
        self.assertEqual(compare(self.a, self.b), dict(source=1, restored=1, changed=0, missing=1, extra=1))

    def test_empty_or_overlapping(self):
        for dest in (self.a, self.a / "year", self.b):
            with self.assertRaises(ValueError):
                compare(self.a, dest)

    def test_link(self):
        (self.a / "doc").write_bytes(b"abc")
        (self.b / "doc").write_bytes(b"abc")
        os.link(self.b / "doc", self.b / "copy")
        with self.assertRaises(ValueError):
            compare(self.a, self.b)
