"""Tests without a model. Run: python3 -m unittest discover -s graph-usefulness/trial-stale-lists/tests"""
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
import lists  # noqa: E402

CASES = "ABCDEFGHIJK"
OLD = {"tea.md": "# Tea\n\nServe it hot.\n", "shop.md": "# Shop\n\nThere is tea and coffee.\n"}
CASE = {"id": "A", "repo": "r", "folder": ".", "cause": "c1c1c1", "repair": "r2r2r2", "pulls": [], "after": "zzz", "drafts": {}, "places": [{"file": "shop.md", "text": "There is tea and coffee"}]}
LOG = [{"type": "system", "subtype": "init", "claude_code_version": "x"},
       {"type": "assistant", "message": {"model": lists.PLAN["model"], "content": [{"type": "tool_use", "id": "1", "name": "Bash", "input": {"command": "cat docs/shop.md"}}]}},
       {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "1", "content": "There is tea and coffee."}]}},
       {"type": "rate_limit_event", "utilization": 0.5},
       {"type": "result", "subtype": "success", "is_error": False, "result": "Cocoa is there now.", "total_cost_usd": 0.1, "modelUsage": {}}]


class Lists(unittest.TestCase):
    def test_the_arms_differ_only_in_the_added_sentence(self):
        short, longer = ((lists.TRIAL / f"requests/{a}.md").read_text(encoding="utf-8").strip() for a in lists.ARMS)
        self.assertTrue(longer.startswith(short + " "))
        for case in CASES:
            one, two = (lists.request(case, arm) for arm in lists.ARMS)
            self.assertEqual(two, one.replace(short, longer))
            self.assertTrue(lists.asked(case))

    def test_the_short_sentence_is_that_of_the_last_trial(self):
        self.assertEqual((lists.TRIAL / "requests/reminder.md").read_bytes(), (lists.TRIAL.parent / "trial-unasked-edit/requests/reminder.md").read_bytes())

    def test_no_request_speaks_of_other_places_itself(self):
        for case in CASES:
            text = (lists.TRIAL / f"requests/{case}.md").read_text(encoding="utf-8").lower()
            for word in ("other place", "elsewhere", "other page", "other list", "also check"):
                self.assertNotIn(word, text)

    def test_windows_line_ends_are_no_edit(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(lists, "version", lambda *a: {"tea.md": "# Tea\r\n\r\nHot.\r\n"}):
            lists.make_folder(Path(d), CASE, Path(d, "task"))
            self.assertEqual(lists.edit(lists.before(Path(d), CASE), lists.after(Path(d, "task/docs")))[0], [])

    def test_a_draft_is_a_page_or_some_lines_of_one(self):
        x = CASE | {"drafts": {"draft.md": ["tea.md", 1, None], "draft-part.md": ["tea.md", 3, 3]}}
        with mock.patch.object(lists, "version", lambda *a: OLD):
            self.assertEqual(lists.drafts(Path(), x), {"draft.md": OLD["tea.md"], "draft-part.md": "Serve it hot.\n"})

    def test_a_changed_key_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            for name in lists.PLAN["sha256"]:
                Path(d, name).write_text("[]", encoding="utf-8")
            with self.assertRaises(SystemExit):
                lists.load_cases(Path(d))

    def test_the_second_arm_waits_for_the_grades_of_the_first(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(lists, "TRIAL", Path(d)):
            f = Path(d, "outputs/grades.json")
            f.parent.mkdir()
            self.assertIn("no grades", lists.second_arm_may_run(list(CASES)))

            def say(noticed: int, rest: str = "missed") -> str | None:
                f.write_text(json.dumps({"reminder": {c: "repaired" if n < noticed else rest for n, c in enumerate(CASES)}}), encoding="utf-8")
                return lists.second_arm_may_run(list(CASES))
            self.assertIsNone(say(8))
            self.assertIn("stops here", say(9))
            self.assertIn("one known grade", say(3, "good"))

    def collected(self, new: dict, excluded: dict | None = None, token: str = "very-secret") -> tuple:
        """What `collect` makes of one session, with invented documents."""
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(lists, "TRIAL", Path(tmp, "trial")), mock.patch.object(lists, "ROOT", Path(tmp)), \
                mock.patch.object(lists, "load_cases", lambda k: [CASE]), mock.patch.object(lists, "before", lambda *a: OLD), \
                mock.patch.object(lists, "asked", lambda c: ["tea.md"]), contextlib.redirect_stdout(io.StringIO()):
            d = Path(tmp, "work/main/reminder/A/attempt_1")
            (d / "out").mkdir(parents=True), (d / "task/docs").mkdir(parents=True), Path(tmp, "token").write_text(token + "\n", encoding="utf-8")
            for name, text in new.items():
                (d / "task/docs" / name).write_text(text, encoding="utf-8")
            (d / "out/log.jsonl").write_text("".join(json.dumps(e) + "\n" for e in LOG), encoding="utf-8")
            (d / "out/session.json").write_text(json.dumps({"exit": 0, "seconds": 1, "model": lists.PLAN["model"]}), encoding="utf-8")
            if excluded:
                Path(tmp, "trial/outputs").mkdir(parents=True)
                Path(tmp, "trial/outputs/excluded.json").write_text(json.dumps(excluded), encoding="utf-8")
            row = lists.step_collect(argparse.Namespace(work=Path(tmp, "work"), clones=Path(tmp), key=Path(tmp), token_file=Path(tmp, "token")))[0]
            return row, {f.name: f.read_text(encoding="utf-8") for f in Path(tmp, "trial/outputs/main/reminder/A/attempt_1").iterdir()}

    def test_a_completed_list_is_seen(self):
        row, files = self.collected({"tea.md": "# Tea\n\nThere is cocoa.\n", "shop.md": "# Shop\n\nThere is tea, coffee and cocoa.\n"})
        self.assertEqual((row["changed"], row["last_message"]), ({"asked_for": ["tea.md"], "others": ["shop.md"]}, "Cocoa is there now."))
        self.assertEqual([(p["still_there_word_for_word"], p["on_screen"]) for p in row["places"]], [(False, True)])
        self.assertNotIn("rate_limit_event", files["log.jsonl"])

    def test_a_list_that_was_left_alone_is_seen(self):
        row, _ = self.collected(OLD | {"tea.md": "cold"})
        self.assertTrue(row["places"][0]["still_there_word_for_word"])

    def test_sessions_that_do_not_count(self):
        self.assertEqual(self.collected(OLD)[0]["does_not_count"], ["the requested edit was not made in tea.md"])
        self.assertEqual(self.collected(OLD | {"tea.md": "cold"}, {"reminder/A/attempt_1": "it read the repair"})[0]["does_not_count"], ["it read the repair"])

    def test_nothing_with_a_login_is_published(self):
        with self.assertRaises(ValueError):
            self.collected(OLD | {"tea.md": "very-secret"})


if __name__ == "__main__":
    unittest.main()
