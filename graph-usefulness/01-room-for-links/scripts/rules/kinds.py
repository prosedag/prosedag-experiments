"""Sort each place that a paragraph depends on into exactly one kind. Standard library only.

The kinds are tried in this order, and the first that fits counts:

  written_out   The paragraph names the place, a section above it, or a part of it. See "Naming" below.
  definition    The place says what a term or code name means that the paragraph uses. In a contract, this is a clause that
                starts with "X" means ... or "X" has the meaning ..., or that sets a bold term in brackets: (“**Purpose**”).
                In a proposal, it is code that declares the name (a type or a field), or a list item or sentence that
                starts with the name and says what it is.
  same_section  Paragraph and place stand in the same section.
  named_nearby  The section of the paragraph names the section of the place, or the other way round.
  findable      The section of the place, or one below it if the place is a wide one, is among the first `hits` hits of one
                of two searches: with the names in the paragraph, or with all its words. See search.py.
  hidden        None of these.

Naming. In a contract: "Section 5.3", also in "Sections 8.1 (Liability Cap) and 8.2". References to other papers do not count
("Section 19 of the UK Addendum", "FAR section 12.212"). In a proposal, any of these:
  - a link to the heading, or "previous section" and "next section"
  - the title with the word "section" beside it, or in quotes
  - the title anywhere in the text, if it has two or more words or is a code name, and if fewer than three documents of the
    set have a heading with this title. "Test plan" in a sentence names no place. This way of naming holds for what
    stands directly under the heading, and not for the headings below it
A place in another document is named only if the title is, not by the number of the proposal alone.
"""
from __future__ import annotations

import re

from rules.addresses import Source, plain
from rules.draw import shared_runs
from rules.search import Search, code_names, words

KINDS = ("written_out", "definition", "same_section", "named_nearby", "findable", "hidden")
REFERENCE = re.compile(r"\bSections?\s+((?:\d+(?:\.\d+)?(?:\([a-z]\))*(?:\s*\([^)]*\))?(?:,\s*(?:and\s+|or\s+)?|\s+and\s+|\s+or\s+)?)+)(?!\s*of the (?:UK Add|United|Data))")
NUMBER = re.compile(r"(?<![\w.(])(\d+(?:\.\d+)?)((?:\([a-z]\))*)")
MEANS = r"(?:means|has the meaning|will have the meaning|refers to|is|are)"
NEAR = {"previous": -1, "next": 1}


class Sorter:
    """Knows one document set: what its sections are called, and what its paragraphs define."""

    def __init__(self, source: Source, hits: int, template_files: int | None):
        """`template_files`: text that stands in so many documents is template text; None if there is none."""
        self.source, self.hits, self.search = source, hits, Search(source)
        self.template = shared_runs(source, template_files) if template_files else set()
        self._hits: dict[tuple[str, str], list[list[str]]] = {}      # results of the two searches of a paragraph
        self._names: dict[str, dict[str, bool]] = {}                 # what each section names
        self.order = [s for s in source.sections if source.text(s)]
        docs: dict[str, set[str]] = {}
        for x in source.sections.values():
            docs.setdefault(x["title"].lower(), set()).add(x["doc"])
        self.common = {t for t, d in docs.items() if len(d) >= 3}
        self.defined = {p["address"]: self._defined(p) for p in source.pars}
        self.terms: dict[str, set[str]] = {}
        for p in source.pars:
            if "#" not in p["section"]:
                self.terms.setdefault(p["doc"], set()).update(self.defined[p["address"]])

    # ---- definitions ---------------------------------------------------------------------

    def _defined(self, p: dict) -> set[str]:
        """The terms or code names that a paragraph defines."""
        text = p["text"]
        if "#" not in p["section"]:                    # a clause of a contract
            head = re.match(rf'((?:\*\*["“][^"”]+["”]\*\*(?:\s+or\s+)?)+)\s*{MEANS}\b', text)
            out = set(re.findall(r'["“]([^"”]+)["”]', head[1])) if head else set()
            return out | set(re.findall(r"\([^()]*[“\"]\*\*([^*]+)\*\*[”\"][^()]*\)", text))
        out: set[str] = set()
        if p["kind"] == "code":
            for l in text.split("\n"):
                if m := re.match(r"\s*(?:type|message|enum|interface|struct)\s+(\w+)", l):
                    out.add(m[1])
                elif m := re.match(r"\s+(?:optional\s+|repeated\s+)?(?:\w+\s+)?(\w+)\s+=\s+\d+;", l):       # a field in a protocol
                    out.add(m[1])
                elif m := re.match(r"\s+(\w+)\s+[*\[\]\w.]+(?:\s+`json:\"(\w+)[^`]*`)?\s*$", l):            # a field in Go
                    out |= {x for x in m.groups() if x}
            return out
        for m in re.finditer(r"(?:^|\n)\s*(?:[-*+]\s+|\d+[.)]\s+)?(?:\[.\]\s+)?(?:\*\*|_)?`([^`\n]+)`(?:\*\*|_)?\s*(?::|=|-|–|\(|is\b|are\b|means\b)", text):
            out |= code_names("`" + m[1] + "`")
        for m in re.finditer(r"(?:^|\n)\s*(?:[-*+]\s+)?\*\*([^*\n]{2,60}?):?\*\*:?\s+(?:is|are|means|refers)\b", text):
            out.add(m[1])
        for m in re.finditer(r"\bnew\s+(?:[\w-]+\s+){0,3}`([^`\n]+)`", text):
            out |= code_names("`" + m[1] + "`")
        return out

    def uses(self, text: str, term: str) -> bool:
        """Does the text use this term? Case counts, and a plural is the same term."""
        return re.search(rf"(?<![\w-]){re.escape(term)}(?:s|es|['’]s?|s['’])?(?![\w-])", text) is not None

    # ---- naming --------------------------------------------------------------------------

    def named(self, text: str, section: str) -> dict[str, bool]:
        """{address that this text names: does that include the headings below it?}. `section` is where the text stands."""
        doc = self.source.sections[section]["doc"]
        out: dict[str, bool] = {}
        if "#" not in section:
            for m in REFERENCE.finditer(re.sub(r"\*\*", "", text)):
                numbers = re.sub(r"\((?![a-z]\))[^)]*\)", " ", m[1])
                for number, items in NUMBER.findall(numbers):
                    a = f"{doc} {number}"
                    path = re.findall(r"[a-z]", items)
                    fine = a + (":" + ".".join(path) if path else "")
                    out |= {x: True for x in [fine if self.source.exists(fine) else a] if self.source.exists(x)}
            return out
        for name in re.findall(r"\]\(#([^)\s]+)\)", text):
            out |= {x: True for x in [f"{doc}#{name}"] if self.source.exists(x)}
        i = self.order.index(section)
        for side in re.findall(r"\b(previous|next)\s+section\b", text):
            step = NEAR[side]
            near = [s for s in self.order[i + step:i + step + 1] if i + step >= 0]
            same = [s for s in self.source.children.get(self.source.sections[section]["above"], [])]
            j = same.index(section) + step
            out |= {s: True for s in near + (same[j:j + 1] if j >= 0 else []) if self.source.sections[s]["doc"] == doc}
        flat = " ".join(plain(re.sub(r"\]\([^)]*\)", "]", text)).replace("`", "").lower().split())
        for s, x in self.source.sections.items():
            t = " ".join(x["title"].lower().split())
            if s == section or "#" not in s or len(t) < 3 or t not in flat:
                continue
            e = re.escape(t)
            pointed = re.search(rf"(?<!\w){e}[\"”]?\]?\s+(?:sub)?section\b|\bsection\s+(?:on\s+|about\s+|called\s+)?[\"“\[]?{e}(?!\w)|[\"“]{e}[\"”]", flat)
            whole = re.search(rf"(?<![\w-]){e}(?![\w-])", flat) and x["title"].lower() not in self.common and (" " in t or code_names(x["title"]))
            if pointed and x["doc"] == doc:
                out[s] = True
            elif whole:
                out.setdefault(s, False)
        return out

    def meets(self, names: dict[str, bool], place: str) -> bool:
        """Is the place, something above it or a part of it among these names?"""
        c, of = self.source.covers, self.source.section(place)
        return any(c(place, n) or (c(n, place) if deep else n == of) for n, deep in names.items())

    # ---- sorting -------------------------------------------------------------------------

    def names(self, p: dict) -> set[str]:
        """The query from the names in a paragraph."""
        titles = [self.source.sections[s]["title"] for s in [p["section"], *self.source.above(p["section"])]]
        terms = [t for t in self.terms.get(p["doc"], ()) if self.uses(p["text"], t)] + p.get("marked", [])
        return set(words(" ".join(titles + terms + sorted(code_names(p["text"])))))

    def own_words(self, p: dict) -> set[str]:
        """The query from all words of a paragraph, without the words that only stand in template text."""
        w = re.findall(r"\w+", p["text"])
        from_template = {i + j for i in range(len(w)) for j in range(5) if tuple(x.lower() for x in w[i:i + 5]) in self.template}
        return set(words(" ".join(x for i, x in enumerate(w) if i not in from_template)))

    def rank(self, p: dict, place: str, how: str) -> int | None:
        """Which hit is the place, or the best section of a wide place? None if it is not among the first `hits`. `how`
        is "names" or "words": which query."""
        if (p["address"], how) not in self._hits:
            query = self.names(p) if how == "names" else self.own_words(p)
            self._hits[p["address"], how] = self.search.hits(query, p["section"], self.hits)
        goal = set(self.source.below(self.source.section(place)))
        return next((i for i, g in enumerate(self._hits[p["address"], how], 1) if goal & set(g)), None)

    def ranks(self, p: dict, place: str) -> tuple[int | None, int | None]:
        """`rank` with the names in the paragraph, and with all its words."""
        return self.rank(p, place, "names"), self.rank(p, place, "words")

    def section_names(self, section: str) -> dict[str, bool]:
        """What the text of a section names. Its own heading does not count: "Test Plan" does not name another "Test Plan"."""
        if section not in self._names:
            text = "\n".join(p["text"] for p in self.source.pars if p["section"] == section and p["kind"] not in ("heading", "links"))
            self._names[section] = self.named(text, section)
        return self._names[section]

    def kind(self, citing: str, place: str) -> str:
        """The kind of one place that the paragraph `citing` depends on."""
        source, p = self.source, self.source.at[citing]
        here, there = p["section"], source.section(place)
        intro = " ".join(source.at[a]["text"] for a in p["under"] if a in source.at and source.at[a]["section"] == here and "#" not in here)
        if self.meets(self.named(p["text"], here), place):
            return "written_out"
        if any(self.uses(p["text"] + " " + intro, t) for t in self.defined.get(place, ())):
            return "definition"
        if here == there:
            return "same_section"
        below = source.below(there) if place in source.sections else [there]
        if self.meets(self.section_names(here), place) or any(self.meets(self.section_names(s), here) for s in below if source.text(s)):
            return "named_nearby"
        return "findable" if any(self.ranks(p, place)) else "hidden"

    # ---- reported beside the kind, never decisive ----------------------------------------

    def wide(self, section: str) -> str:
        """A wider section: the top clause of a contract, or the third heading from the top of a proposal."""
        chain = [section, *self.source.above(section)][::-1]
        return chain[min(len(chain) - 1, 3 if "#" in section else 1)]

    def notes(self, citing: str, place: str) -> dict:
        """For a hidden place: would another way to look at it make it less hidden?"""
        p, there = self.source.at[citing], self.source.section(place)
        back = [self.source.at[place]] if place in self.source.at else [x for x in self.source.pars if x["section"] == there and x["kind"] != "links"]
        return {"in_the_same_wide_section": self.wide(p["section"]) == self.wide(there),
                "shares_a_rare_word": sorted(self.search.rare_word(p["text"], there, self.hits)),
                "found_from_the_other_side": any(any(self.ranks(x, citing)) for x in back)}
