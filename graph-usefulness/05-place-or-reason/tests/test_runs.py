"""Tests without a model. Run: python3 -m unittest discover -s graph-usefulness/05-place-or-reason/tests"""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "scripts"))
import runs  # noqa: E402

# by its path, because the helpers of study 01 bring their own score_study
spec = importlib.util.spec_from_file_location("score_study_05", STUDY / "score_study.py")
scorer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scorer)

PLAN = json.loads((STUDY / "study.json").read_text(encoding="utf-8"))
MODELS = PLAN["sessions"]["models"]
RULE = [{"file": "tea.md", "lines": [[3, 4]]}]


def record(n: int, grade: str, lines=(3,), on_the_list=14) -> dict:
    m, run = MODELS[(n - 1) % 2], (n + 1) // 2
    return {"id": f"{m}/{run}", "model": m, "run": run, "grade": grade, "had_the_place_on_screen": True, "usd": 0.5,
            "answers": [{"file_found": "tea.md", "lines_found": list(lines), "on_the_list": on_the_list}]}


def scored(places: int, reasons: int, missing: int = 0) -> dict:
    """The score if so many of the four sessions of each arm are right."""
    arm = lambda right: [record(n, "right" if n <= right else "missed") for n in range(1, 5)]
    raw = {"places_only": arm(places), "places_with_reasons": arm(reasons)[missing:]}
    return scorer.score(PLAN, RULE, {"arms": raw, "attempts_that_do_not_count": []})


class Scorer(unittest.TestCase):
    def test_every_result(self):
        """The table of STUDY.md, for all 25 results."""
        for p in range(5):
            for r in range(5):
                want = "PARTIAL" if p >= 3 else "INCONCLUSIVE" if p == 2 or r == 2 else "PASS" if r >= 3 else "FALSIFIED"
                self.assertEqual(scored(p, r)["verdict"], want, (p, r))

    def test_a_missing_session_comes_first(self):
        s = scored(4, 4, missing=1)
        self.assertEqual((s["verdict"], s["derived_metrics"]["result"]), ("INCONCLUSIVE", "not complete"))

    def test_the_place_without_the_reason_is_not_right(self):
        raw = {a: [record(n, "place only") for n in range(1, 5)] for a in PLAN["arms"]}
        s = scorer.score(PLAN, RULE, {"arms": raw, "attempts_that_do_not_count": []})
        self.assertEqual((s["verdict"], s["arms"]["places_only"]["sessions_that_name_the_overlooked_rule"]), ("FALSIFIED", 4))

    def test_answers_at_other_places_of_the_list(self):
        rs = [record(1, "missed", (9,), 2), record(2, "missed", (9,), None), record(3, "right"), record(4, "missed")]
        s = scorer.score(PLAN, RULE, {"arms": {a: rs for a in PLAN["arms"]}, "attempts_that_do_not_count": []})
        self.assertEqual(s["arms"]["places_only"]["answers_at_another_place_of_the_list"], 1)

    def test_records_that_contradict_themselves(self):
        ok = [record(n, "missed") for n in range(1, 5)]
        for bad in ([ok[0] | {"answers": [], "grade": "right"}], [ok[0] | {"grade": "saw the repair"}], [ok[0], ok[0]], [ok[0] | {"id": "other/1"}]):
            with self.assertRaises(ValueError):
                scorer.score(PLAN, RULE, {"arms": {"places_only": bad, "places_with_reasons": ok}, "attempts_that_do_not_count": []})


class Runner(unittest.TestCase):
    def test_the_sessions(self):
        got = [(arm, k, n) for arm, k, n, _ in runs.sessions(Path("w"))]
        self.assertEqual((len(got), len(set(got))), (8, 8))
        self.assertEqual({arm for arm, _, _ in got[:4]}, set(PLAN["arms"]))         # both arms run side by side

    def test_the_lists(self):
        """The lists differ only in the notes, and the overlooked rule is one of 17."""
        text = {a: (STUDY / f"inputs/prompts/{a}.md").read_text(encoding="utf-8") for a in PLAN["arms"]}
        without = "".join(b + "\n\n" for b in text["places_with_reasons"].strip().split("\n\n") if not b.startswith("   *Note*: "))
        self.assertEqual(without.strip(), text["places_only"].strip())
        self.assertEqual(text["places_with_reasons"].count("   *Note*: "), 17)
        _, x = runs.load_task()
        p = x["places"][0]
        self.assertEqual(runs.number_on_the_list(runs.the_list(), p["file"], [p["lines"][0][0]]), 14)
        self.assertIsNone(runs.number_on_the_list(runs.the_list(), p["file"], [1]))

    def test_the_key_is_the_one_of_study_03(self):
        self.assertEqual((STUDY / "inputs/key_of_study_03.json").read_bytes(), (runs.THREE / "inputs/held_back/tasks.json").read_bytes())

    def test_a_session_that_saw_the_repair_does_not_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            work, old = Path(tmp), runs.attempt
            d = work / "main/places_only/x_1/attempt_1"
            runs.attempt = lambda d, k: ({}, [])
            try:
                self.assertEqual(runs.why_not(work, d, "x", {}), [])
                self.assertEqual(runs.why_not(work, d, "x", {runs.sheet(work, d): "saw the repair"}), ["saw the repair"])
            finally:
                runs.attempt = old


if __name__ == "__main__":
    unittest.main()
