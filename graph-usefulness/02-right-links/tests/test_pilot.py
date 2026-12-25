"""Tests with invented documents. Run: python3 -m unittest discover -s graph-usefulness/02-right-links/tests"""
import json
import re
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pilot  # noqa: E402
from links import show  # noqa: E402
from pilot import PLAN, change, grade, link_data, where, with_a_gap  # noqa: E402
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

    def test_same_section_counts(self):
        ask = {}
        got = grade(self.source, self.task, ["CSA 1.2:a", "CSA 1.1"], {}, ask)
        self.assertEqual((got["found"], got["named"], got["right"], ask), (True, 1, 1, {}))

    def test_an_unknown_place_is_judged_without_its_setup(self):
        ask = {}
        got = grade(self.source, self.task, ["CSA 2.1"], {}, ask)
        self.assertEqual((got["found"], got["wrong_or_open"], got["open"]), (False, 1, 1))
        (i, x), = ask.items()
        self.assertEqual(set(x), {"changed", "place"})
        for judged, found, right in (({"right": "no"}, False, 0), ({"right": "yes"}, False, 1), ({"right": "yes", "same_rule": True}, True, 1)):
            got = grade(self.source, self.task, ["CSA 2.1"], {i: judged}, {})
            self.assertEqual((got["found"], got["right"], got["open"]), (found, right, 0))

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
        return {f"plain / {k}": {"of": PLAN["hidden"], "of_harmless": PLAN["harmless"], "found": n, "still_to_judge": 0} | other for k, n in zip(PLAN["models"], found)}

    def test_each_model_for_itself(self):
        small, large = PLAN["models"]
        self.assertEqual(with_a_gap(self.table(6, 12)), [small])
        self.assertEqual(with_a_gap(self.table(11, 10)), [large])
        self.assertEqual(with_a_gap(self.table(10, 10)), [small, large])
        self.assertEqual(with_a_gap(self.table(11, 12)), [])

    def test_not_before_everything_is_there_and_judged(self):
        for t in (self.table(10, 12, still_to_judge=1), self.table(10, 12, of=11), self.table(10), {}):
            with self.assertRaises(SystemExit):
                with_a_gap(t)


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

    def test_what_a_search_prints_is_not_read(self):
        self.assertEqual(way_of_working(log(bash(f"grep -n '' {self.f}", CSA)), CSA)["read_share"], 0)
        self.assertGreater(share_read(CSA, [CSA]), 0.99)

    def test_tags_and_comments_do_not_count(self):
        self.assertEqual(share_read(CSA + "<!-- a long remark for authors\nwith two lines -->\n", [re.sub(r"</?span[^>]*>", "", CSA)]), 1)


if __name__ == "__main__":
    unittest.main()
