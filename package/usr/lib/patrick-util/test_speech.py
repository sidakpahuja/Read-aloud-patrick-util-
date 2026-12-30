import unittest
from speech import sections

class SectionTests(unittest.TestCase):
    def test_boundaries(self):
        text = " ".join(["A short sentence."] * 200)
        parts = sections(text)
        self.assertEqual(" ".join(parts), text)
        self.assertTrue(all(len(p.split()) <= 80 for p in parts))
        self.assertTrue(all(p.endswith(".") for p in parts))

    def test_empty(self):
        self.assertEqual(sections("  "), [])
