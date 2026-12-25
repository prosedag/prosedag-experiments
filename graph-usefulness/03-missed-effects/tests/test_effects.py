"""Tests with invented documents. Run: python3 -m unittest discover -s graph-usefulness/03-missed-effects/tests"""
import importlib.util
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "scripts"))
from effects import at_place  # noqa: E402

# by its path, because the helpers of study 01 bring their own score_study
spec = importlib.util.spec_from_file_location("score_study_03", STUDY / "score_study.py")
scorer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scorer)
score = scorer.score

DOCS = {"tea/kettle.md": "# Kettle\n\nThe kettle boils for\nthree minutes.\n\nIt is made of steel.\n"}
PLACES = [{"file": "tea/kettle.md", "lines": [[3, 4]]}]
TASKS = [{"id": "h1", "hard": True, "places": PLACES}, {"id": "h2", "hard": True, "places": PLACES}, {"id": "e", "hard": False, "places": PLACES}]
STUDY_JSON = {"schema_version": "0.1", "study_id": "x/01", "arms": ["a", "b"], "sessions": {"runs": 2}, "gates": {"min_right_runs_to_find": 2, "max_right_runs_to_miss": 0}}


def record(task: str, run: int, grade: str) -> dict:
    return {"id": f"{task}/{run}", "task": task, "run": run, "grade": grade, "answers": [{"file_found": "tea/kettle.md", "lines_found": [3]}],
            "had_the_place_on_screen": True, "usd": 0.5}


def scored(**other) -> dict:
    """Everything right, but for the grades given as model_task=(run 1, run 2)."""
    raw = {m: [record(t, n, g) for t in ("h1", "h2", "e") for n, g in enumerate(other.get(f"{m}_{t}", ("right", "right")), 1)] for m in "ab"}
    return score(STUDY_JSON, TASKS, {"arms": raw, "attempts_that_do_not_count": []})


class Effects(unittest.TestCase):
    def test_place(self):
        a = lambda n, q: at_place(DOCS, {"places": PLACES}, {"file": "docs/tea/kettle.md", "line": n, "quote": q})
        self.assertEqual(a(3, "boils for three minutes"), (True, "tea/kettle.md", [3, 4], True))
        self.assertFalse(a(3, "made of steel")[0])                      # the quote decides, not the line
        self.assertEqual(at_place(DOCS, {"places": PLACES}, {"file": "nowhere.md", "line": 3})[:2], (False, None))

    def test_verdict(self):
        v = lambda **o: (lambda s: (s["verdict"], s["derived_metrics"]["result"]))(scored(**o))
        self.assertEqual(v(), ("PASS", "no gap"))
        self.assertEqual(v(a_h1=("missed", "place only")), ("FALSIFIED", "gap"))        # a place without the reason is not found
        self.assertEqual(v(b_h2=("right", "missed")), ("INCONCLUSIVE", "undecided"))
        self.assertEqual(v(a_e=("right", "missed")), ("PASS", "no gap"))                # only a control missed twice stops the study
        self.assertEqual(v(a_h1=("missed", "missed"), b_e=("missed", "missed")), ("INCONCLUSIVE", "look at the setup first"))
        self.assertEqual(v(a_h1=("missed",)), ("INCONCLUSIVE", "not complete"))
        self.assertEqual(v(a_h1=("missed", "saw the repair")), ("INCONCLUSIVE", "not complete"))

    def test_numbers(self):
        a = scored(a_h1=("missed", "place only"))["arms"]["a"]
        self.assertEqual((a["n_items"], a["primary_score"], a["missed"], a["place_only"], a["not_right_but_on_screen"]), (4, 0.5, 1, 1, 2))

    def test_records_that_contradict_themselves(self):
        raw = lambda r: {"arms": {"a": r, "b": []}, "attempts_that_do_not_count": []}
        for bad in ([record("h1", 1, "right") | {"answers": []}], [record("h1", 1, "fine")], [record("h1", 3, "right")], [record("h1", 1, "right")] * 2):
            with self.assertRaises(ValueError):
                score(STUDY_JSON, TASKS, raw(bad))


if __name__ == "__main__":
    unittest.main()
