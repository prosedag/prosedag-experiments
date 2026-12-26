"""Tests without a model. Run: python3 -m unittest discover -s graph-usefulness/trial-unasked-edit/tests"""
import argparse
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import edit  # noqa: E402

OLD = {"tea.md": "# Tea\n\nServe it hot.\n", "cups.md": "# Cups\n\nEvery cup stands heat.\n"}
CASE = {"id": "D", "repo": "r", "folder": ".", "cause": "c1c1c1", "repair": "r2r2r2", "pulls": [], "after": "zzz", "text": "Every cup stands heat", "places": [{"file": "cups.md", "lines": [[3, 3]]}]}
LOG = [{"type": "system", "subtype": "init", "claude_code_version": "x"},
       {"type": "assistant", "message": {"model": edit.PLAN["model"], "content": [{"type": "tool_use", "id": "1", "name": "Bash", "input": {"command": "cat docs/cups.md"}}]}},
       {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "1", "content": "Every cup stands heat."}]}},
       {"type": "rate_limit_event", "utilization": 0.5},
       {"type": "result", "subtype": "success", "is_error": False, "result": "The tea is cold now.", "total_cost_usd": 0.1, "modelUsage": {}}]


class Edit(unittest.TestCase):
    def test_the_reminder_is_the_only_difference_between_the_arms(self):
        for case in "ABCDE":
            one, two = (edit.request(case, arm) for arm in edit.ARMS)
            self.assertEqual(two, one + "\n" + (edit.TRIAL / "requests/reminder.md").read_text(encoding="utf-8"))
            self.assertNotIn("other places", one)
            self.assertTrue(edit.asked(case))

    def test_a_hint_at_the_overlooked_file_is_seen(self):
        self.assertEqual(edit.hints("Change `docs/new/net.md`.", ["new/net.md"], ["old/net.md"]), [])
        self.assertEqual(edit.hints("Change `docs/new/net.md` and look at net.md.", ["new/net.md"], ["old/net.md"]), ["old/net.md"])

    def test_the_edit_shows_changed_new_and_deleted_files(self):
        files, diff = edit.edit(OLD, {"tea.md": "# Tea\n\nServe it cold.\n", "ice.md": "# Ice\n"})
        self.assertEqual(files, ["cups.md", "ice.md", "tea.md"])
        for part in ("-Serve it hot.", "+Serve it cold.", "--- /dev/null\n+++ docs/ice.md", "--- docs/cups.md\n+++ /dev/null"):
            self.assertIn(part, diff)
        self.assertEqual(edit.edit(OLD, dict(OLD))[0], [])

    def test_links_that_the_agent_made_are_not_followed(self):
        with tempfile.TemporaryDirectory() as d:
            docs, out = Path(d, "docs"), Path(d, "out")
            docs.mkdir(), out.mkdir()
            (out / "secret.md").write_text("secret", encoding="utf-8")
            (docs / "tea.md").write_text("tea", encoding="utf-8")
            (docs / "file.md").symlink_to(out / "secret.md")
            (docs / "folder").symlink_to(out)
            self.assertEqual(edit.after(docs), {"tea.md": "tea"})

    def test_the_second_arm_waits_for_the_grades_of_the_first(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(edit, "TRIAL", Path(d)):
            f = Path(d, "outputs/grades.json")
            f.parent.mkdir()
            self.assertIn("no grades", edit.second_arm_may_run(list("ABCDE")))
            say = lambda *g: (f.write_text(json.dumps({"edit_only": dict(zip("ABCDE", g))}), encoding="utf-8"), edit.second_arm_may_run(list("ABCDE")))[1]
            self.assertIn("one known grade", say("repaired", "missed"))
            self.assertIn("one known grade", say("repaired", "missed", "missed", "missed", "good"))
            self.assertIn("stops here", say("repaired", "reported", "repaired", "reported", "missed"))
            self.assertIsNone(say("repaired", "reported", "repaired", "missed", "left out"))

    def collected(self, new: dict, log: list, token: str = "very-secret", excluded: dict | None = None) -> tuple:
        """What `collect` makes of one session, with invented documents."""
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(edit, "TRIAL", Path(tmp, "trial")), mock.patch.object(edit, "ROOT", Path(tmp)), \
                mock.patch.object(edit, "load_cases", lambda k: [CASE]), mock.patch.object(edit, "before", lambda *a: OLD), \
                mock.patch.object(edit, "asked", lambda c: ["tea.md"]), contextlib.redirect_stdout(io.StringIO()):
            d = Path(tmp, "work/main/edit_only/D/attempt_1")
            (d / "out").mkdir(parents=True), (d / "task/docs").mkdir(parents=True), Path(tmp, "token").write_text(token + "\n", encoding="utf-8")
            for name, text in new.items():
                (d / "task/docs" / name).write_text(text, encoding="utf-8")
            (d / "out/log.jsonl").write_text("".join(json.dumps(e) + "\n" for e in log), encoding="utf-8")
            (d / "out/session.json").write_text(json.dumps({"exit": 0, "seconds": 1, "model": edit.PLAN["model"]}), encoding="utf-8")
            if excluded:
                Path(tmp, "trial/outputs").mkdir(parents=True)
                Path(tmp, "trial/outputs/excluded.json").write_text(json.dumps(excluded), encoding="utf-8")
            row = edit.step_collect(argparse.Namespace(work=Path(tmp, "work"), clones=Path(tmp), token_file=Path(tmp, "token")))[0]
            files = {f.name: f.read_text(encoding="utf-8") for f in Path(tmp, "trial/outputs/main/edit_only/D/attempt_1").iterdir()}
            return row, files

    def test_a_session_that_did_what_was_asked(self):
        row, files = self.collected(OLD | {"tea.md": "# Tea\n\nServe it cold.\n", "milk.md": "# Milk\n"}, LOG)
        self.assertNotIn("does_not_count", row)
        self.assertEqual(row["changed"], {"asked_for": ["tea.md"], "file_of_the_key": [], "others": ["milk.md"]})
        self.assertEqual((row["last_message"], row["had_the_rule_on_screen"], row["the_rule_still_stands_word_for_word"]), ("The tea is cold now.", True, True))
        self.assertIn("+Serve it cold.", files["edit.diff"])
        self.assertNotIn("rate_limit_event", files["log.jsonl"])

    def test_a_repair_is_seen(self):
        row, _ = self.collected({"tea.md": "# Tea\n\nServe it cold.\n", "cups.md": "# Cups\n\nAny cup will do.\n"}, LOG)
        self.assertEqual((row["changed"]["file_of_the_key"], row["the_rule_still_stands_word_for_word"]), (["cups.md"], False))

    def test_a_session_without_the_requested_edit_does_not_count(self):
        row, files = self.collected(OLD, LOG)
        self.assertEqual(row["does_not_count"], ["the requested edit was not made in tea.md"])
        self.assertEqual(list(files), ["log.jsonl"])

    def test_a_session_that_people_left_out_does_not_count(self):
        good = OLD | {"tea.md": "cold"}
        self.assertEqual(self.collected(good, LOG, excluded={"edit_only/D/attempt_1": "it read the repair"})[0]["does_not_count"], ["it read the repair"])
        self.assertNotIn("does_not_count", self.collected(good, LOG, excluded={"reminder/D/attempt_1": "it read the repair"})[0])

    def test_nothing_with_a_login_is_published(self):
        with self.assertRaises(ValueError):
            self.collected(OLD | {"tea.md": "very-secret"}, LOG)
        with self.assertRaises(ValueError):
            self.collected(OLD | {"tea.md": "cold"}, LOG[:-1] + [LOG[-1] | {"result": "very-secret"}])


if __name__ == "__main__":
    unittest.main()
