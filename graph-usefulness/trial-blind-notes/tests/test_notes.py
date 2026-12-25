"""Tests without a model. Run: python3 -m unittest discover -s graph-usefulness/trial-blind-notes/tests"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import notes  # noqa: E402

DOCS = {"specs/tea.md": "# Tea\n\nPour the water at once.\nServe every guest a cup.\n", "specs/kettle.md": "# Kettle\n\nThe water boils before it is poured.\n"}
CASE = {"file": "specs/tea.md", "lines": [[3, 3]]}
NOTE = {"line": 3, "quote": "Pour the water at once", "relies_on": "The water has to be hot.", "ensured_by": {"file": "docs/specs/kettle.md", "line": 3, "quote": "The water boils before"}}


class Notes(unittest.TestCase):
    def sheet(self, content: str):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "answers.json").write_text(content, encoding="utf-8")
            return notes.read_notes(Path(d))

    def test_the_form_of_an_answer(self):
        self.assertEqual(self.sheet(json.dumps({"notes": [NOTE, NOTE | {"ensured_by": None}]})), [NOTE, NOTE | {"ensured_by": None}])
        self.assertEqual(self.sheet('{"notes": []}'), [])
        for bad in ("", "[]", '{"places": []}', '{"notes": {}}', '{"notes": ["x"]}', '{"notes": [{"line": 3}]}', json.dumps({"notes": [NOTE | {"ensured_by": "kettle"}]})):
            self.assertIsNone(self.sheet(bad), bad)

    def test_where_a_note_points(self):
        r = notes.located(DOCS, CASE, [NOTE])[0]
        self.assertEqual((r["lines"], r["quote_is_there"], r["near_the_place_of_the_key"]), ([3], True, True))
        self.assertEqual(r["ensured_by"], {"file": "specs/kettle.md", "lines": [3], "quote_is_there": True})

    def test_a_wrong_line_does_not_matter_if_the_quote_is_there(self):
        self.assertEqual(notes.located(DOCS, CASE, [NOTE | {"line": 99}])[0]["lines"], [3])

    def test_a_note_elsewhere_or_with_a_made_up_quote(self):
        r = notes.located(DOCS, CASE, [NOTE | {"line": 4, "quote": "Serve every guest"}, NOTE | {"quote": "never said anywhere"}])
        self.assertEqual([(x["near_the_place_of_the_key"], x["quote_is_there"]) for x in r], [(False, True), (True, False)])

    def test_the_limit_of_thirty(self):
        r = notes.located(DOCS, CASE, [NOTE] * 32)
        self.assertEqual([x["n"] for x in r if x["over_the_limit"]], [31, 32])

    def test_a_key_that_was_changed_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            for name in notes.PLAN["sha256"]:
                Path(d, name).write_text("[]", encoding="utf-8")
            with self.assertRaises(SystemExit):
                notes.load_cases(Path(d))

    def test_the_request(self):
        t = (notes.TRIAL / "task.md").read_text(encoding="utf-8")
        self.assertEqual(t.count("$"), 1)
        self.assertIn(f"at most {notes.PLAN['max_notes']} notes", t)


if __name__ == "__main__":
    unittest.main()
