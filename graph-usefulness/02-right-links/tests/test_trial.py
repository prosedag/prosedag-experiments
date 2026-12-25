"""Tests with invented documents. Run: python3 -m unittest discover -s graph-usefulness/02-right-links/tests"""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from trial import grade, locate  # noqa: E402

DOCS = {"tea/kettle.md": "# Kettle\n\nThe kettle boils for\nthree minutes.\n\nIt is made of steel.\n\nThe kettle boils for\nthree minutes.\n",
        "tea/cups.md": "# Cups\n\n| Cup | Holds *two* spoons of tea |\n", "food/cups.md": "# Cups\n\nNo cups here.\n"}
TASK = {"places": [{"file": "tea/kettle.md", "need": "must", "lines": [[3, 4], [6, 6]]}, {"file": "tea/cups.md", "need": "may", "lines": [[3, 3]]}]}


class Trial(unittest.TestCase):
    def test_quote_over_two_lines_and_nearest_one(self):
        self.assertEqual(locate(DOCS, {"file": "docs/tea/kettle.md", "line": 9, "quote": "boils for three minutes"}), ("tea/kettle.md", {8, 9}, True))
        self.assertEqual(locate(DOCS, {"file": "/work/docs/tea/kettle.md", "line": 3, "quote": "boils for three minutes"}), ("tea/kettle.md", {3, 4}, True))

    def test_marks_do_not_matter_and_line_counts_without_quote(self):
        self.assertEqual(locate(DOCS, {"file": "tea/cups.md", "line": 1, "quote": "holds two spoons"}), ("tea/cups.md", {3}, True))
        self.assertEqual(locate(DOCS, {"file": "tea/cups.md", "line": "line 3", "quote": "not in the text at all"}), ("tea/cups.md", {3}, False))

    def test_file(self):
        self.assertEqual(locate(DOCS, {"file": "kettle.md", "line": 6, "quote": "made of steel"})[0], "tea/kettle.md")
        self.assertIsNone(locate(DOCS, {"file": "cups.md", "line": 3, "quote": "No cups here"})[0])        # two files have this name
        self.assertIsNone(locate(DOCS, {"line": 3})[0])

    def test_grade(self):
        a = lambda f, n, q: {"file": f, "line": n, "quote": q}
        g = grade(DOCS, TASK, [a("tea/kettle.md", 3, "The kettle boils"), a("tea/kettle.md", 6, "made of steel"), a("tea/cups.md", 3, "Holds two spoons"), a("food/cups.md", 3, "No cups here")])
        self.assertEqual((g["found"], g["of"], g["missed"], g["may"], g["named"], len(g["others"])), (1, 1, [], 1, 4, 1))
        self.assertEqual(g["others"][0]["text"], "No cups here.")
        g = grade(DOCS, TASK, [a("tea/kettle.md", 8, "The kettle boils")])                                # the same words elsewhere
        self.assertEqual((g["found"], g["missed"], len(g["others"])), (0, ["tea/kettle.md:3"], 1))


if __name__ == "__main__":
    unittest.main()
