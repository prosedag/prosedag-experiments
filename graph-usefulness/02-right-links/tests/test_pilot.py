"""Tests with invented documents. Run: python3 -m unittest discover -s graph-usefulness/02-right-links/tests"""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pilot  # noqa: E402
from links import show  # noqa: E402
from pilot import PLAN, attempts, change, cost, grade, link_data, to_read, verdict, where, with_a_gap  # noqa: E402
from rules.addresses import Source, read_set  # noqa: E402
from working import kinds, share_read, way_of_working  # noqa: E402

C, K = "common-paper", "kubernetes-keps-auth"
CSA = """# Tea contract

1. <span class="header_2" id="1">Tea</span>
    1. <span class="header_3" id="1.1">Use.</span>  The guest may drink tea at any time of the day.
    2. <span class="header_3" id="1.2">Hours.</span>  The kitchen is closed on every public holiday.
        a. Nobody may enter the kitchen after eight in the evening.
2. <span class="header_2" id="2">Payment</span>
    1. <span class="header_3" id="2.1">Price.</span>  A cup costs two coins, to be paid at once.
"""
KEP = """# Tea proposal

## Kettle

- First, the kettle is filled with water.

  It has to be cold water.
- Second, the kettle boils for three minutes.

## Cups

Cups are washed after each use.
"""


def log(*calls):
    """A log with these (tool, input, output)."""
    ev = []
    for n, (tool, given, out) in enumerate(calls):
        ev += [{"message": {"content": [{"type": "tool_use", "id": str(n), "name": tool, "input": given}]}},
               {"message": {"content": [{"type": "tool_result", "tool_use_id": str(n), "content": out}]}}]
    return "\n".join(["no json", json.dumps({"type": "system"}), *map(json.dumps, ev)])


bash = lambda cmd, out="": ("Bash", {"command": cmd}, out)
read = lambda f, out: ("Read", {"file_path": f}, "\n".join(f"{n}\t{l}" for n, l in enumerate(out.split("\n"), 1)))


class Changes(unittest.TestCase):
    def test_contract_changes_one_line_only(self):
        par = Source(read_set("contract", {"CSA": CSA})).at["CSA 1.1"]
        new = change(C, CSA, par, "Use.  The guest may drink tea in the morning.")
        self.assertEqual([n for n, (a, b) in enumerate(zip(CSA.split("\n"), new.split("\n"))) if a != b], [3])
        self.assertEqual(Source(read_set("contract", {"CSA": new})).at["CSA 1.1"]["text"], "Use.  The guest may drink tea in the morning.")

    def test_proposal_keeps_the_blank_line_in_an_item(self):
        par = Source(read_set("proposal", {"KEP-127": KEP})).at["KEP-127#kettle:1"]
        self.assertNotIn("\n\n", par["text"])
        new = change(K, KEP, par, par["text"].replace("cold water.", "warm water.\n  Rain water will do."))
        self.assertEqual(new, KEP.replace("cold water.", "warm water.\n  Rain water will do."))
        new = change(K, KEP, par, par["text"] + "\n  And clean.")
        self.assertEqual(new, KEP.replace("cold water.", "cold water.\n  And clean."))

    def test_a_paragraph_that_is_not_there(self):
        par = Source(read_set("proposal", {"KEP-127": KEP})).at["KEP-127#kettle:1"]
        with self.assertRaises(ValueError):
            change(K, "x\n" + KEP, par, "new")


class Links(unittest.TestCase):
    def setUp(self):
        self.source = Source(read_set("contract", {"CSA": CSA}))
        self.data = link_data({"set": C}, self.source, [["CSA 1.1", "CSA 1.2"], ["CSA 2.1", "CSA 1.1"]], {"CSA 1.1", "CSA 1.2", "CSA 2.1"})
        self.file = pilot.path_of(C, "CSA")

    def test_both_directions(self):
        out = show(self.data, self.file, 4)
        needs, needed_by = out.split("THESE DEPEND ON IT")
        self.assertIn("closed on every public holiday", needs)
        self.assertIn("A cup costs two coins", needed_by)
        self.assertIn(f"docs/{self.file}:8", needed_by)

    def test_a_linked_section_holds_its_items(self):
        self.assertIn("drink tea", show(self.data, self.file, 6))

    def test_nothing_there(self):
        self.assertIn("IT DEPENDS ON: no links", show(self.data, self.file, 5))
        self.assertIn("IT DEPENDS ON: not known", show(self.data, self.file, 7))
        self.assertIn("THESE DEPEND ON IT: none known", show(self.data, self.file, 7))
        self.assertIn("no passage", show(self.data, "other.md", 7))


class Answers(unittest.TestCase):
    def setUp(self):
        self.source = Source(read_set("contract", {"CSA": CSA}))
        self.task = {"id": "T1", "paragraph": "CSA 1.1", "paragraph_text": "old", "changed": "new", "key": ["CSA 1.2"]}

    def test_quote_before_line(self):
        self.assertEqual(where(self.source, "CSA", 8, "closed on every *public* holiday"), "CSA 1.2")
        self.assertEqual(where(self.source, "CSA", 8, "words that stand nowhere"), "CSA 2.1")
        self.assertIsNone(where(self.source, "CSA", None, "words that stand nowhere"))
        self.assertIsNone(where(self.source, "CSA", 0, ""))

    def test_other_forms_of_an_answer(self):
        for line in ("8", "8-9", [8, 9], "line 8"):
            self.assertEqual(where(self.source, "CSA", line, "words that stand nowhere"), "CSA 2.1", line)
        self.assertIsNone(where(self.source, "CSA", True, "words that stand nowhere"))
        self.assertEqual(where(self.source, "CSA", None, '<span class="header_3" id="1.2">Hours.</span>  The kitchen is'), "CSA 1.2")
        self.assertEqual(where(self.source, "CSA", None, "The kitchen ... on every public holiday."), "CSA 1.2")

    def test_a_quote_from_the_changed_paragraph(self):
        quote = "The guest may drink tea at any time"
        self.assertEqual(where(self.source, "CSA", 5, quote, "CSA 1.1"), "CSA 1.2")
        self.assertEqual(where(self.source, "CSA", 4, quote, "CSA 1.1"), "CSA 1.1")
        self.assertEqual(where(self.source, "CSA", None, quote, "CSA 1.1"), "CSA 1.1")

    def test_same_section_counts(self):
        ask = {}
        got = grade(self.source, self.task, ["CSA 1.2:a", "CSA 1.1"], {}, ask)
        self.assertEqual((got["found"], got["named"], got["right"], ask), (True, 1, 1, {}))
        got = grade(self.source, self.task, ["CSA 1.2:a", "CSA 1.2"], {}, ask)
        self.assertEqual((got["named"], got["right"]), (1, 1), "two answers for one place")

    def test_a_heading_above_the_place_is_judged(self):
        ask = {}
        got = grade(self.source, self.task, ["CSA 1"], {}, ask)
        self.assertEqual((got["found"], got["open"], len(ask)), (False, 1, 1))

    def test_an_answer_without_an_address_is_not_lost(self):
        for task in (self.task, self.task | {"key": []}):
            ask, answer = {}, {"line": None, "quote": "nowhere"}
            self.assertEqual(grade(self.source, task, [answer], {}, ask)["open"], 1)
            (i, x), = ask.items()
            self.assertEqual(x["answer"], answer)
            self.assertEqual(grade(self.source, task, [answer], {i: {"right": "no"}}, {})["open"], 0)

    def test_an_unknown_place_is_judged_without_its_setup(self):
        ask = {}
        got = grade(self.source, self.task, ["CSA 2.1"], {}, ask)
        self.assertEqual((got["found"], got["wrong_or_open"], got["open"]), (False, 1, 1))
        (i, x), = ask.items()
        self.assertEqual(set(x), {"task", "changed", "place"})
        for judged, want in (({"right": "no"}, (False, 0, 0)), ({"right": "unsure"}, (False, 0, 0)), ({"right": "yes", "same_rule": "no"}, (False, 1, 0)),
                             ({"right": "yes", "same_rule": "yes"}, (True, 1, 0)), ({"right": "yes"}, (False, 0, 1))):
            got = grade(self.source, self.task, ["CSA 2.1"], {i: judged}, {})
            self.assertEqual((got["found"], got["right"], got["open"]), want, judged)

    def test_verdict_of_the_judge(self):
        said = lambda new, old: {"new": {"conflict": new, "why": ""}, "old": {"conflict": old}}
        for new, old, right in (("yes", "no", "yes"), ("yes", "yes", "no"), ("no", "no", "no"), ("unsure", "no", "unsure"), ("yes", "unsure", "unsure")):
            self.assertEqual(verdict(said(new, old))["right"], right)
        self.assertEqual(verdict(said("yes", "no") | {"same_rule": {"same_rule": "yes"}})["same_rule"], "yes")

    def test_harmless(self):
        t = self.task | {"key": []}
        self.assertEqual(grade(self.source, t, [], {}, {})["named"], 0)
        self.assertEqual(grade(self.source, t, ["CSA 2.1", None], {}, {})["named"], 2)
        self.assertIsNone(grade(self.source, t, [], {}, {})["found"])

    def test_a_harmless_change_can_conflict_after_all(self):
        t, ask = self.task | {"key": []}, {}
        self.assertEqual(grade(self.source, t, ["CSA 2.1"], {}, ask)["wrong_or_open"], 1)
        for verdict, wrong, unsure in (("yes", 0, 0), ("unsure", 0, 1), ("no", 1, 0)):
            got = grade(self.source, t, ["CSA 2.1"], {next(iter(ask)): {"right": verdict}}, {})
            self.assertEqual((got["wrong_or_open"], got["unsure"], got["open"], got["named"]), (wrong, unsure, 0, 1))


class Gate(unittest.TestCase):
    def table(self, *found, **other):
        return {f"plain / {k}": {"of": PLAN["hidden"], "of_harmless": PLAN["harmless"], "found": n, "still_to_judge": 0, "a_person_has_to_read": []} | other for k, n in zip(PLAN["models"], found)}

    def test_each_model_for_itself(self):
        small, large = PLAN["models"]
        self.assertEqual(with_a_gap(self.table(6, 12)), [small])
        self.assertEqual(with_a_gap(self.table(11, 10)), [large])
        self.assertEqual(with_a_gap(self.table(10, 10)), [small, large])
        self.assertEqual(with_a_gap(self.table(11, 12)), [])

    def test_not_before_everything_is_there_and_judged(self):
        for t in (self.table(10, 12, still_to_judge=1), self.table(10, 12, a_person_has_to_read=["x"]), self.table(10, 12, of=11), self.table(10), {}):
            with self.assertRaises(SystemExit):
                with_a_gap(t)


    def test_what_a_person_has_to_read(self):
        rows = lambda sure, others: [{"by_key": True, "others": ["z"]}] * sure + [{"by_key": False, "others": [i]} for i in others]
        self.assertEqual(to_read(rows(10, "a"), {}), ["a"])
        self.assertEqual(to_read(rows(10, "a"), {"a": {"right": "no", "person": True}}), [])
        self.assertEqual(to_read(rows(9, "a"), {}), [], "one place cannot lift it to 11")
        self.assertEqual(to_read(rows(11, "a"), {}), [])


class Sessions(unittest.TestCase):
    def test_no_price_is_not_zero(self):
        self.assertIsNone(cost(log(bash("ls"))))
        self.assertEqual(cost('{"total_cost_usd": 0.5}'), 0.5)

    def test_attempts_in_their_order(self):
        with tempfile.TemporaryDirectory() as d:
            for n in ("attempt_2", "attempt_1", "attempt_3.new"):
                (Path(d) / n).mkdir()
            self.assertEqual([x.name for x in attempts(Path(d))], ["attempt_1", "attempt_2"])


class Working(unittest.TestCase):
    f = "docs/CSA/CSA.md"
    part = "\n".join(CSA.split("\n")[3:5])

    def way(self, *calls):
        return way_of_working(log(*calls), CSA)["way"]

    def test_ways(self):
        self.assertEqual(self.way(bash("cat task.md"), read(self.f, CSA)), "read-through")
        self.assertEqual(self.way(bash(f"sed -n 1,5p {self.f}", "\n".join(CSA.split("\n")[:5])), bash(f"tail -n +6 {self.f}", "\n".join(CSA.split("\n")[5:]))), "read-through")
        self.assertEqual(self.way(bash(f"grep -n tea {self.f}", self.part), bash(f"sed -n 4,5p {self.f}", self.part)), "search and read")
        self.assertEqual(self.way(bash(f"grep -n tea {self.f}", self.part), read(self.f, CSA)), "mixed")
        self.assertEqual(self.way(bash(f"python3 links.py {self.f}:4", CSA), bash(f"grep -n tea {self.f}")), "links first")
        self.assertEqual(self.way(bash(f"grep -n tea {self.f}"), bash(f"python3 links.py {self.f}:4", CSA)), "mixed")
        self.assertEqual(self.way(bash(f"python3 links.py {self.f}:4", CSA), read(self.f, CSA)), "mixed")
        self.assertEqual(self.way(bash("ls")), "mixed")

    def test_kinds(self):
        k = lambda cmd: kinds({"tool": "Bash", "input": {"command": cmd}})
        self.assertEqual(k("cat x.md | grep -i tea"), {"search"})
        self.assertEqual(k("grep tea x.md; sed -n 3,9p x.md"), {"search", "read"})
        self.assertEqual(k("sed -n '/tea/p' x.md"), {"search"})
        self.assertEqual(k("sed -n '3,9p' x.md"), {"read"})
        self.assertEqual(k("sed -E 's/<[^>]*>//g' docs/x.md | head -c 900"), {"read"})
        self.assertEqual(k("cat > w.py <<'E'"), set())
        self.assertEqual(k("grep old notes.txt"), set())
        self.assertEqual(k("awk 'NR>=3' x.md | head"), {"read"})
        self.assertEqual(k("echo x > answers.json"), set())
        self.assertEqual(k("cat links.json"), {"link"})

    def test_the_links_command(self):
        look = bash("cat task.md; cat links.py", "import gzip")
        self.assertEqual(self.way(look, bash(f"grep -n tea {self.f}", self.part), bash(f"sed -n 4,5p {self.f}", self.part)), "search and read")
        self.assertEqual(self.way(look, read(self.f, CSA)), "read-through")
        got = way_of_working(log(bash(f"python3 links.py {self.f}:4; cat {self.f}", CSA)), CSA)
        self.assertEqual((got["way"], got["read_share"], got["links"], got["own_scripts"]), ("mixed", 1, 1, 0))
        got = way_of_working(log(bash(f"grep -n tea {self.f}; python3 links.py {self.f}:4", self.part)), CSA)
        self.assertEqual((got["way"], got["searches"], got["links"]), ("mixed", 1, 1))

    def test_scripts_of_the_agent(self):
        code = f"for l in open('{self.f}'):\n    if 'tea' in l:\n        print(l)"
        inline = bash(f"python3 - <<'E'\n{code}\nE", self.part)
        got = way_of_working(log(inline, bash(f"sed -n 4,5p {self.f}", self.part)), CSA)
        self.assertEqual((got["way"], got["searches"], got["own_scripts"]), ("search and read", 1, 1))
        for wrote in (("Write", {"file_path": "/work/s.py", "content": code}, ""), bash(f"cat > s.py <<'E'\n{code}\nE")):
            got = way_of_working(log(wrote, bash("python3 s.py", self.part)), CSA)
            self.assertEqual((got["searches"], got["own_scripts"]), (1, 1))
        self.assertEqual(self.way(("Write", {"file_path": "all.py", "content": f"print(open('{self.f}').read())"}, ""), bash("python3 all.py", CSA)), "read-through")

    def test_reading_that_looks_like_a_search(self):
        for cmd in (f"sed 's/<[^>]*>//g' {self.f} | grep -v '^$'", f"sed '/^$/d' {self.f}", f"cat -n {self.f}"):
            self.assertEqual(self.way(bash(cmd, CSA)), "read-through", cmd)
        self.assertEqual(kinds({"tool": "Bash", "input": {"command": "find docs -name '*.md' | grep -i csa"}}), set())

    def test_how_much_was_seen(self):
        self.assertEqual(way_of_working(log(bash(f"grep -n '' {self.f}", "\n".join(f"{n}:{l}" for n, l in enumerate(CSA.split("\n"), 1)))), CSA)["read_share"], 1)
        self.assertEqual(self.way(bash(f"grep -n tea {self.f}", self.part)), "mixed", "it only searched")
        self.assertGreater(share_read(CSA, [CSA]), 0.99)

    def test_tags_and_comments_do_not_count(self):
        self.assertEqual(share_read(CSA + "<!-- a long remark for authors\nwith two lines -->\n", [re.sub(r"</?span[^>]*>", "", CSA)]), 1)


if __name__ == "__main__":
    unittest.main()
