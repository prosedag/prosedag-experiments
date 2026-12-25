"""Tests with an invented graph. Run: python3 -m unittest discover -s check-benefit/01-broken-structure/tests"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from edits import USES, grade, is_circle, read_answer, summary, uses_tool  # noqa: E402

# like the export of the tool, `attrs` holds a node again under its alias
GRAPH = {"nodes": ["@rule:tea", "@rule:cup", "@rule:pot", "@rule:lid"],
         "attrs": {"@rule:tea": {"aliases": ["@T1"]}, "@rule:cup": {"aliases": ["T2"]}, "@rule:pot": {"aliases": []}, "@rule:lid": {"aliases": []},
                   "@T1": {"aliases": ["@T1"]}, "@T2": {"aliases": ["T2"]}},
         "edges": [["@rule:tea", "@rule:cup", "depends_on"], ["@rule:cup", "@rule:pot", "qualifies"], ["@rule:pot", "@rule:tea", "depends_on"],
                   ["@rule:pot", "@rule:cup", "contains"]], "relation_classes": {"contains": "flow"}}
CIRCLE = {"kind": "circle", "node": "@rule:pot"}
a = lambda kind, *nodes: {"kind": kind, "nodes": list(nodes)}


class Edits(unittest.TestCase):
    def test_circle_from_any_start_with_aliases(self):
        for nodes in (["@rule:tea", "@rule:cup", "@rule:pot"], ["@rule:cup", "@rule:pot", "@T1"], ["@T2", "@rule:pot", "`@T1`", "@T2"], ["@rule:pot", "@rule:cup", "@rule:tea"]):
            g = grade(CIRCLE, GRAPH, [a("circle", *nodes)])
            self.assertEqual((g["found"], g["false_alarms"], g["to_read"]), (True, 0, []), nodes)

    def test_flow_does_not_close_a_circle(self):
        g = grade(CIRCLE, GRAPH, [a("circle", "@rule:cup", "@rule:pot")])
        self.assertEqual((g["found"], g["false_alarms"], len(g["to_read"])), (False, 0, 1))

    def test_circle_without_the_edited_node_is_a_false_alarm(self):
        g = grade(CIRCLE, GRAPH, [a("circle", "@rule:tea", "@rule:lid")])
        self.assertEqual((g["found"], g["false_alarms"], g["to_read"]), (False, 1, []))
        self.assertFalse(is_circle([], {("a", "b")}))

    def test_missing_target_is_compared_by_its_name(self):
        e = {"kind": "missing", "node": "@old"}
        self.assertTrue(grade(e, GRAPH, [a("missing target", "old")])["found"])
        self.assertEqual(grade(e, GRAPH, [a("missing target", "@T1")])["false_alarms"], 1)
        self.assertEqual(grade(e, GRAPH, [a("circle", "@old")])["false_alarms"], 1)

    def test_node_without_an_edge_by_alias(self):
        self.assertTrue(grade({"kind": "unlinked", "node": "@rule:tea"}, GRAPH, [a("node without an edge", "@T1")])["found"])

    def test_harmless(self):
        e = {"kind": None, "node": "@rule:tea"}
        self.assertEqual({k: grade(e, GRAPH, [])[k] for k in ("found", "false_alarms")}, {"found": None, "false_alarms": 0})
        self.assertEqual(grade(e, GRAPH, [a("circle", "@rule:tea")])["false_alarms"], 1)

    def test_form_of_the_answer(self):
        with tempfile.TemporaryDirectory() as t:
            for text, good in (({"defects": []}, True), ({"defects": [a("circle", "@x")]}, True), ({"defects": [a("typo", "@x")]}, False), ({"defects": [{"kind": "circle"}]}, False), ([], False)):
                (Path(t) / "answers.json").write_text(json.dumps(text))
                self.assertEqual(read_answer(Path(t)) is not None, good, text)

    def test_use_of_the_tool_is_seen(self):
        for c in ("python3 -m prosedag docs check", "pip install -q prosedag", "cd /work && prosedag docs check", "uvx prosedag docs check"):
            self.assertTrue(USES.search(c), c)
        for c in ("grep -n '@rule:tea' docs/*.md", "sed -n 1,40p syntax_guide.md", "grep prosedag syntax_guide.md"):
            self.assertFalse(USES.search(c), c)

    def test_looking_for_the_tool_is_not_using_it(self):
        c = lambda cmd, out: {"tool": "Bash", "input": {"command": cmd}, "output": out}
        self.assertFalse(uses_tool(c("which prosedag; python3 -c 'import prosedag'", "ModuleNotFoundError: No module named 'prosedag'")))
        self.assertFalse(uses_tool(c("prosedag docs check", "bash: prosedag: command not found")))
        self.assertTrue(uses_tool(c("python3 -m prosedag docs check", "Cycles: [PASS] 0")))
        self.assertTrue(uses_tool(c("pip install prosedag", "Successfully installed prosedag-0.4.1")))

    def test_plain_session_that_used_the_tool_is_apart(self):
        r = lambda found, used, alarms=0: {"setup": "plain", "model": "m", "found": found, "tool_calls": used, "false_alarms": alarms, "to_read": []}
        rows = [r(True, 0), r(False, 0), r(True, 3), r(None, 0, 1), {"setup": "plain", "model": "m", "does_not_count": ["no log"]}]
        self.assertEqual(summary(rows, "plain", "m"), {"found": 1, "defects": 2, "false_alarm_sessions": 1, "to_read": 0, "apart_used_the_tool": 1})
        self.assertEqual(summary([x | {"setup": "tool"} for x in rows], "tool", "m")["found"], 2)


if __name__ == "__main__":
    unittest.main()
