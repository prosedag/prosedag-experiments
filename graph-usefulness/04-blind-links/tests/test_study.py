"""Tests with invented texts and graphs. Run: python3 -m unittest discover -s graph-usefulness/04-blind-links/tests"""
import importlib.util
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
STUDY = Path(__file__).resolve().parents[1]


def module(name: str, path: Path):
    """By its path, because the other studies have files of the same names."""
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sc = module("score_study_04", STUDY / "score_study.py")
mc = module("make_case_04", STUDY / "scripts/make_case.py")


def sec(n: int, changed: bool = False) -> dict:
    """Section n holds the lines 10n to 10n+9."""
    return {"file": "a.md", "heading": f"s{n}", "first": 10 * n, "last": 10 * n + 9, "bytes": 1000, "changed": changed}


# section 1 is changed at line 12. The place is line 55 in section 5
CASE = {"before": {"sections": [sec(n, n == 1) for n in range(1, 9)], "changed_lines": [["a.md", 12]]},
        "after": {"sections": [sec(n, n == 1) for n in range(1, 9)], "uses": [[0, 1], [0, 2], [1, 4], [2, 3], [4, 5]]},
        "places": {"network_check": {"before": {"file": "a.md", "lines": [55, 56]}, "after": {"file": "a.md", "lines": [55, 56]}}}}
GATES = {"max_sections": 2, "max_kb": 2, "min_graphs_to_pass": 2}
PLACE = "network_check"


def graph(edges: list, parents: dict | None = None, **lines) -> dict:
    lines = {"start": [12], "place": [55, 56]} | lines
    return {"nodes": {n: {"parent": (parents or {}).get(n), "holds": [["a.md", x] for x in l]} for n, l in lines.items()}, "edges": edges}


def follow(*a, **k) -> dict:
    return sc.follow(CASE, graph(*a, **k), PLACE)


class Names(unittest.TestCase):
    def test_list(self):
        self.assertEqual(sc.list_by_names(CASE, PLACE), {"steps": 2, "sections": 4, "kb": 4.0})     # 2, 3, 4 and 5, not 1 and not 6
        self.assertEqual(sc.limits(CASE), {"max_sections": 2, "max_kb": 2})


class Links(unittest.TestCase):
    def test_direct(self):
        f = follow([["place", "start", "depends_on"]])
        self.assertEqual((f["found"], f["steps"], f["sections"], f["paths"]), ("the lines", 1, 1, [["start", "place"]]))

    def test_direction(self):
        f = follow([["start", "place", "depends_on"]])
        self.assertEqual((f["found"], f["why"], f["both_ways"]["steps"]), ("nothing", "only against the direction", 1))

    def test_exception_leads_to_its_rule(self):
        self.assertEqual(follow([["start", "place", "qualifies"]])["steps"], 1)
        self.assertEqual(follow([["place", "start", "qualifies"]])["steps"], 1)

    def test_nesting(self):
        self.assertEqual(follow([], {"start": "place"})["steps"], 1)                    # up to the node that holds it
        self.assertEqual(follow([], {"place": "start"})["found"], "nothing")            # and not down

    def test_near_and_ties_count(self):
        f = follow([["place", "start", "depends_on"], ["x", "start", "depends_on"], ["y", "x", "depends_on"]], x=[25], y=[35])
        self.assertEqual((f["steps"], f["sections"]), (1, 2))                           # y is farther away

    def test_a_node_over_many_sections_counts_as_all(self):
        self.assertEqual(follow([["big", "start", "depends_on"], ["place", "big", "depends_on"]], big=[21, 31, 41])["sections"], 4)

    def test_gap(self):
        f = follow([], start=[25])
        self.assertEqual((f["found"], f["why"], f["changed_sections_without_a_node"]), ("nothing", "no path", 1))
        case = CASE | {"before": CASE["before"] | {"sections": [sec(n, n in (1, 8)) for n in range(1, 9)]}}
        self.assertEqual(sc.follow(case, graph([["place", "start", "depends_on"]]), PLACE)["sections"], 2)

    def test_only_the_section(self):
        f = follow([["above", "start", "depends_on"]], {"place": "above"}, above=[50])
        self.assertEqual((f["found"], f["steps"], f["sections"]), ("only the section", 1, 1))

    def test_no_node_and_one_node(self):
        self.assertEqual(follow([], place=[70])["why"], "no node holds the lines")
        self.assertEqual(follow([], start=[12, 55], place=[70])["why"], "the change and the place are in one node")

    def test_paths(self):
        edges = [[b, "start", "depends_on"] for b in "abc"] + [["place", b, "depends_on"] for b in "abc"]
        g = graph(edges, a=[21], b=[22], c=[23])
        self.assertEqual(sc.follow(CASE, g, PLACE, 2)["paths"], [["start", "a", "place"], ["start", "b", "place"]])
        self.assertEqual(sc.follow(CASE, g, PLACE, 2)["number_of_paths"], 3)

    def test_circle_and_missing_target(self):
        self.assertEqual(follow([["a", "start", "depends_on"], ["start", "a", "depends_on"], ["place", "gone", "depends_on"]], a=[21])["found"], "nothing")


class Verdict(unittest.TestCase):
    PATHS = [["s", "x", "p"], ["s", "y", "p"]]

    def answers(self, paths: str, links: str) -> dict:
        w = {"y": "yes", "n": "no", "u": "unclear"}
        return {"paths": {f"p{i}": {"answer": w[c]} for i, c in enumerate(paths, 1)},
                "links": {k: {"answer": w[c]} for k, c in zip(("s | x", "x | p", "s | y", "y | p"), links)}}

    def test_path(self):
        r = lambda *a: sc.right_path(self.PATHS, self.answers(*a))
        self.assertTrue(r("ny", "nnyy"))
        self.assertFalse(r("yn", "ynyy"))                   # the right path has a link without support, the other path is not right
        self.assertFalse(r("uu", "yyyy"))
        self.assertIsNone(sc.right_path(self.PATHS, None))
        self.assertFalse(sc.right_path([], None))

    def test_grade(self):
        g = lambda found, n, kb, reason: sc.grade({"found": found, "sections": n, "kb": kb}, reason, GATES)
        self.assertEqual([g("the lines", 2, 2.0, True), g("the lines", 2, 2.0, False), g("the lines", 9, 2.0, True), g("the lines", 2, 2.001, False)], ["right", "near", "near", "nothing"])
        self.assertEqual([g("only the section", 2, 1.0, False), g("only the section", 3, 1.0, False), g("the lines", 9, 9.0, None)], ["near", "nothing", "not judged"])
        self.assertEqual(sc.grade({"found": "nothing"}, False, GATES), "nothing")

    def test_verdict(self):
        v = lambda *g: sc.verdict(list(g), 3, GATES)
        self.assertEqual(v("right", "right", "nothing"), "PASS")
        self.assertEqual(v("right", "right"), "PASS")                           # a third graph could not change it
        self.assertEqual(v("right", "nothing"), "INCONCLUSIVE")
        self.assertEqual(v("not judged", "right", "nothing"), "INCONCLUSIVE")
        self.assertEqual(v("right", "nothing", "nothing"), "PARTIAL")
        self.assertEqual(v("near", "near", "near"), "PARTIAL")
        self.assertEqual(v("nothing", "nothing", "nothing"), "FALSIFIED")

    def test_all(self):
        study = {"schema_version": "0.1", "study_id": "x/01", "gates": GATES, "sessions": {"repeats": 3}, "judging": {"max_paths": 10}}
        yes = {"paths": {"p1": {"answer": "yes"}}, "links": {"start | place": {"answer": "yes"}}}
        rec = lambda i, g, j=None: {"id": str(i), "graph": g, "judged": j}
        direct, none = graph([["place", "start", "depends_on"]]), graph([])
        raw = lambda *r: {"arms": {"graph": list(r)}, "attempts_that_do_not_count": []}
        s = sc.score(study, CASE, raw(rec(1, direct, yes), rec(2, direct, yes), rec(3, none)))
        self.assertEqual((s["verdict"], s["derived_metrics"]["grades"]), ("PASS", ["right", "right", "nothing"]))
        self.assertEqual(sc.score(study, CASE, raw(*(rec(i, none) for i in (1, 2, 3))))["verdict"], "FALSIFIED")
        with self.assertRaises(ValueError):
            sc.score(study, CASE, raw(rec(1, none), rec(1, none)))
        with self.assertRaises(ValueError):
            sc.score(study | {"gates": GATES | {"max_sections": 3}}, CASE, raw())


OLD = "# A\n\none\n\n## `tea`\n\nboil\nfive minutes\n\n```python\ndef cup():\n    # not a heading\n```\n\n## Last\n\nuse tea in a cup\n"


class Case(unittest.TestCase):
    def test_sections_and_uses(self):
        s = mc.sections({"a.md": OLD})
        self.assertEqual([(x["heading"], x["first"], x["last"]) for x in s], [("A", 1, 4), ("`tea`", 5, 14), ("Last", 15, 18)])
        self.assertEqual(mc.uses(s), [[1, 2]])

    def test_a_new_section_changes_no_other(self):
        new = OLD.replace("## Last", "## New\n\nnews\n\n## Last").replace("five", "six")
        a, b = mc.sections({"a.md": OLD}), mc.sections({"a.md": new})
        mc.mark_changed(a, b)
        mc.mark_changed(b, a)
        self.assertEqual([x["heading"] for x in a if x["changed"]], ["`tea`"])
        self.assertEqual([x["heading"] for x in b if x["changed"]], ["`tea`", "New"])
        start = f"--- a/{mc.DOCS['folder']}/a.md\n"
        self.assertEqual(mc.old_lines(start + "@@ -8 +8 @@\n@@ -16,0 +17,4 @@", {"a.md": OLD}, a), [["a.md", 8]])
        self.assertEqual(mc.old_lines(start + "@@ -9,0 +10 @@\n+more", {"a.md": OLD}, a), [["a.md", 8]])     # added after a blank line
        self.assertEqual(mc.old_lines(start + "@@ -14,0 +15,2 @@\n+## New\n+", {"a.md": OLD}, a), [])        # below a section that has changed


if __name__ == "__main__":
    unittest.main()
