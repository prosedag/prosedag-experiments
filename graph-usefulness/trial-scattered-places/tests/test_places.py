"""Run: python3 -m unittest discover -s graph-usefulness/trial-scattered-places/tests. The key and all texts are invented."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import places as P  # noqa: E402

# eight sections that count: 99.1 holds two places. 99.9 is arguable
KEY = {"places": [{"id": "P1b", "section": "99.1", "needed_by_the_request": "yes"}] + [{"id": f"P{n}", "section": f"99.{n}", "needed_by_the_request": "yes" if n < 9 else "arguable"} for n in range(1, 10)],
       "looked_at_beforehand": [{"id": f"X{n}", "grade": "not needed" if n < 5 else "open"} for n in range(1, 8)]}
ALL = {f"P{n}" for n in range(1, 9)}


def row(found, extra=None):
    return P.result(KEY, found, extra or [[] for _ in found])["row"]


class Places(unittest.TestCase):
    def test_everything_found(self):
        self.assertIn("enough", row([ALL, ALL - {"P2"}]))

    def test_one_place_of_a_section_is_enough_for_it(self):
        self.assertIn("enough", row([ALL - {"P1"} | {"P1b"}, ALL]))

    def test_the_arguable_place_decides_nothing(self):
        r = P.result(KEY, [ALL, ALL], [[], []])
        self.assertEqual((r["of_sections"], r["missed_in_all"]), (8, []))

    def test_missed_twice_asks_for_two_more(self):
        self.assertEqual(row([ALL - {"P3"}] * 2), "run two more sessions")
        self.assertIn("all four", row([ALL - {"P3"}] * 4))
        self.assertIn("change", row([ALL - {"P3", "P4"}] * 3 + [ALL]))

    def test_changing_misses(self):
        self.assertIn("change", row([ALL - {"P3", "P4"}, ALL - {"P5"}]))

    def test_naming_everything_comes_first_and_open_places_do_not_count(self):
        self.assertIn("does not judge", row([ALL, ALL], [["X1", "X2", "X3"], ["X2", "X3", "X4"]]))
        self.assertIn("enough", row([ALL, ALL], [["X1", "X2", "X3"], ["X1", "X5", "X6", "X7"]]))

    def test_quotes(self):
        text = "The baker\n  comes at six, and the oven is on."
        for q, ok in (("baker comes at six", True), ("The baker ... oven is on", True), ("“the oven is on”", True), ("oven is off", False), ("", False), ("...", False)):
            self.assertEqual(P.quoted(q, text), ok, q)

    def test_an_answer_needs_its_fields(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t, "task/answers.json")
            f.parent.mkdir()
            e = {k: "x" for k in P.FIELDS["places"]}
            for a, ok in (({"places": [e], "left_out": []}, True), ({"places": [e]}, False), ({"places": [{"file": "x"}], "left_out": []}, False)):
                f.write_text(json.dumps(a), encoding="utf-8")
                self.assertEqual(P.answer(Path(t)) is not None, ok)


if __name__ == "__main__":
    unittest.main()
