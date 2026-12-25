"""Tests with invented documents. Run: python3 -m unittest discover -s graph-usefulness/03-missed-effects/tests"""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from effects import PLAN, at_place, verdict  # noqa: E402

DOCS = {"tea/kettle.md": "# Kettle\n\nThe kettle boils for\nthree minutes.\n\nIt is made of steel.\n"}
TASK = {"places": [{"file": "tea/kettle.md", "lines": [[3, 4]]}]}
TASKS = {"tasks": [{"id": "h1", "hard": True}, {"id": "h2", "hard": True}, {"id": "e", "hard": False}]}


def rows(**other) -> list[dict]:
    """Everything right, but for the grades given as model_task=(run 1, run 2)."""
    out = []
    for i, k in enumerate(PLAN["models"]):
        for t in ("h1", "h2", "e"):
            out += [{"model": k, "task": t, "grade": g} for g in other.get(f"m{i}_{t}", ("right", "right"))]
    return out


class Effects(unittest.TestCase):
    def test_place(self):
        a = lambda n, q: at_place(DOCS, TASK, {"file": "docs/tea/kettle.md", "line": n, "quote": q})
        self.assertEqual(a(3, "boils for three minutes"), (True, "tea/kettle.md", [3, 4], True))
        self.assertFalse(a(3, "made of steel")[0])                      # the quote decides, not the line
        self.assertEqual(at_place(DOCS, TASK, {"file": "nowhere.md", "line": 3})[:2], (False, None))

    def test_verdict(self):
        v = lambda **o: verdict(rows(**o), TASKS)["result"]
        self.assertEqual(v(), "no gap")
        self.assertEqual(v(m0_h1=("missed", "place only")), "gap")      # a place without the reason is not found
        self.assertEqual(v(m1_h2=("right", "missed")), "undecided")
        self.assertEqual(v(m0_h1=("missed", "missed"), m1_e=("missed", "missed")), "look at the setup first")
        self.assertEqual(v(m0_h1=("missed",)), "not complete")
        self.assertEqual(v(m0_h1=("missed", None)), "not complete")     # one sheet is not read yet


if __name__ == "__main__":
    unittest.main()
