"""Tests without a model and without the held-back cases. Run: python3 -m unittest discover -s graph-usefulness/trial-judge-a-moment/tests"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import judge as J  # noqa: E402

CASE = {"place": "A bakery", "old": "On at 5:00.", "new": "On at 6:30.", "why_wrong": "w", "why_holds": "h", "reason_must_say": "m",
        "rules": [["other", "a"], ["target", "b"], ["holds", "c"], ["other", "d"]]}
CASES = {c: CASE for c in "ABCDEF"}


def answer(target="yes", holds="no", other="no"):
    said = {"R1": other, "R2": target, "R3": holds, "R4": "no"}
    return {r: {"depends": "yes", "wrong": w, "why": "x"} for r, w in said.items()}


def outcome(change=None, bad_reason=()):
    """Score and next step if every session is right, except for the slots in `change`."""
    answers = {s: answer(**(change or {}).get(s, {})) for s in J.slots()}
    s = J.score(CASES, answers, {J.sheet_id(x): x not in bad_reason for x in answers})
    return s, J.what_follows(s)


def both(model, case, **a):
    return {(model, case, n): a for n in (1, 2)}


class Judge(unittest.TestCase):
    def test_24_sessions_and_no_id_twice(self):
        self.assertEqual(len(J.slots()), 24)
        self.assertEqual(len({J.sheet_id(s) for s in J.slots()}), 24)

    def test_all_right_drops_the_problem(self):
        s, then = outcome()
        self.assertEqual((s[J.HAIKU]["right"], s[J.SONNET]["right"], then), (12, 12, "drop problem 1"))

    def test_a_case_is_hard_only_if_both_sessions_miss_it(self):
        self.assertEqual(outcome({(J.SONNET, "D", 1): {"target": "no"}})[0][J.SONNET]["hard"], [])
        s, then = outcome(both(J.SONNET, "D", target="no"))
        self.assertEqual(s[J.SONNET]["hard"], ["D"])
        self.assertTrue(then.startswith("problem 1 stands"))

    def test_only_haiku_fails(self):
        self.assertTrue(outcome(both(J.HAIKU, "D", target="no"))[1].startswith("use the larger model"))

    def test_unsure_and_a_wrong_reason_are_not_right(self):
        s, _ = outcome(both(J.HAIKU, "D", target="unsure"), bad_reason=[(J.SONNET, "A", 1)])
        self.assertEqual((s[J.HAIKU]["right"], s[J.HAIKU]["unsure"], s[J.HAIKU]["hard"], s[J.SONNET]["right"]), (10, 2, ["D"], 11))

    def test_false_alarms_come_first_and_count_once_for_a_session(self):
        three = {(J.HAIKU, c, 1): {"holds": "yes", "other": "yes"} for c in "ABC"}
        self.assertEqual(outcome(three)[0][J.HAIKU]["sessions_with_false_alarm"], 3)
        self.assertEqual(outcome(three)[1], "drop problem 1")
        four = three | {(J.HAIKU, "D", 1): {"holds": "yes"}} | both(J.SONNET, "E", target="no")
        self.assertTrue(outcome(four)[1].startswith("repair the request"))

    def test_scattered_misses(self):
        self.assertTrue(outcome({(J.HAIKU, c, 1): {"target": "no"} for c in "ABC"})[1].startswith("the misses are scattered"))

    def test_a_missing_session_leaves_the_decision_open(self):
        answers = {s: answer() for s in J.slots()[1:]}
        s = J.score(CASES, answers, {J.sheet_id(x): True for x in answers})
        self.assertIn("missing", J.what_follows(s))

    def test_the_form_of_an_answer(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t, "task/answers.json")
            f.parent.mkdir()
            for a, ok in ((answer(), True), (answer(target="maybe"), False), ({"R1": answer()["R1"]}, False), ([], False)):
                f.write_text(json.dumps(a), encoding="utf-8")
                self.assertEqual(J.read_answer(Path(t)) is not None, ok)
            f.write_text("no JSON", encoding="utf-8")
            self.assertIsNone(J.read_answer(Path(t)))

    def test_the_request_holds_no_role(self):
        text = J.C.request(CASE)
        self.assertNotIn("target", text)
        self.assertIn("- **R2:** b", text)


if __name__ == "__main__":
    unittest.main()
