"""Tests without a model. Run: python3 -m unittest discover -s graph-usefulness/trial-plain-agent/tests"""
import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import find  # noqa: E402

DOCS = {"tea.md": "# Tea\n\nPour the water at once.\nServe every guest a cup.\n", "extra/kettle.md": "# Kettle\n\nThe water boils before it is poured.\n"}
CASE = {"places": [{"file": "tea.md", "lines": [[3, 3]]}, {"file": "extra/kettle.md", "lines": [[1, 1], [3, 3]]}]}


class Find(unittest.TestCase):
    def at(self, **y) -> tuple:
        r = find.answers(DOCS, CASE, [y])[0]
        return r["file"], r["lines"], r["at_a_place_of_the_key"]

    def test_each_place_of_the_key_counts(self):
        self.assertEqual(self.at(file="docs/tea.md", line=3, quote="Pour the water at once"), ("tea.md", [3], True))
        self.assertEqual(self.at(file="docs/extra/kettle.md", line=3, quote="The water boils"), ("extra/kettle.md", [3], True))

    def test_the_quote_decides_and_not_the_line(self):
        self.assertEqual(self.at(file="docs/tea.md", line=3, quote="Serve every guest"), ("tea.md", [4], False))

    def test_an_unknown_file(self):
        self.assertEqual(self.at(file="docs/coffee.md", line=3, quote="Pour the water at once"), (None, [], False))

    def test_a_key_that_was_changed_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            for name in find.PLAN["sha256"]:
                Path(d, name).write_text("[]", encoding="utf-8")
            with self.assertRaises(SystemExit):
                find.load_cases(Path(d))

    def test_published_logs_hold_no_subscription_use_and_no_login(self):
        """The trial before this one had published such lines."""
        x = {"id": "T", "repo": "r", "folder": ".", "cause": "c", "repair": "r", "pulls": [], "after": "z", "text": "Pour", **CASE}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(find, "TRIAL", Path(tmp, "trial")), mock.patch.object(find, "ROOT", Path(tmp)), \
                mock.patch.object(find, "load_cases", lambda k: [x]), mock.patch.object(find, "version", lambda *a: DOCS):
            out, token = Path(tmp, "work/main/T/attempt_1/out"), Path(tmp, "token")
            out.mkdir(parents=True)
            token.write_text("very-secret\n", encoding="utf-8")
            a = argparse.Namespace(work=Path(tmp, "work"), clones=Path(tmp), key=Path(tmp), token_file=token)
            (out / "log.jsonl").write_text('{"type": "assistant"}\n{"type": "rate_limit_event", "utilization": 0.5}\n', encoding="utf-8")
            self.assertTrue(find.step_collect(a)[0]["does_not_count"])
            self.assertEqual(Path(tmp, "trial/outputs/main/T/attempt_1/log.jsonl").read_text(encoding="utf-8"), '{"type": "assistant"}\n')
            (out / "log.jsonl").write_text('{"type": "assistant", "text": "very-secret"}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                find.step_collect(a)


if __name__ == "__main__":
    unittest.main()
