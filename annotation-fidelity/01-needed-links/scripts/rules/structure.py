"""Address of each paragraph of a CFR part in Markdown: section, label path, term.

Every block of the source is one line. Labels such as (a), (1), (i), (A) are plain
text at its start. Nothing here says what depends on what.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

SECTION = re.compile(r"^## § (\d+\.\d+)\s*(.*)$")
LABELS = re.compile(r"^((?:\$?\([A-Za-z0-9]{1,5}\)\s?)+)")
# A first label after a run-in title: "(c) Investigation. (1) The Secretary will ..."
INLINE = re.compile(r"^.{0,220}?[.:;—]\s?\((1|i|A)\)\s")
ROMAN = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii", "xiii",
         "xiv", "xv", "xvi", "xvii", "xviii", "xix", "xx"]


@dataclass
class Par:
    """One block of the source and its address."""

    file: str
    line: int                 # 1-based line in the source file
    section: str              # "164.404"; "" outside a section
    path: tuple[str, ...]     # ("b", "1", "ii"); () for text without a label
    term: str                 # the defined term above an unlabelled definition
    kind: str                 # heading | par | table | subpart
    text: str
    under: list[int] = field(default_factory=list)  # lines of the paragraphs above it

    @property
    def address(self) -> str:
        """The address as the key writes it: "§ 160.103[Term](1)(ii)"."""
        t = f"[{self.term}]" if self.term else ""
        return f"§ {self.section}{t}" + "".join(f"({p})" for p in self.path)


def _kinds(label: str) -> list[str]:
    """The numberings a label can belong to: "1", "i", "a" or "A". "(i)" can be two of them."""
    out = []
    if label.isdigit():
        out.append("1")
    if label in ROMAN:
        out.append("i")
    if len(label) == 1 and label.islower():
        out.append("a")
    if len(label) == 1 and label.isupper():
        out.append("A")
    return out


def _next(kind: str, label: str) -> str | None:
    """The label that follows this one in its numbering; None at the end of ROMAN."""
    if kind == "1":
        return str(int(label) + 1)
    if kind == "i":
        i = ROMAN.index(label) + 1
        return ROMAN[i] if i < len(ROMAN) else None
    return chr(ord(label) + 1)


def _run_in(rest: str) -> list[str]:
    """Labels that open inside the line, as in "(c) Investigation. (1) The Secretary will ..."."""
    out: list[str] = []
    while x := INLINE.match(rest):
        k = "1" if x[1] == "1" else x[1]
        if _next(k, x[1]) in re.findall(r"(?<=[\s;,—])\((\w+)\)", rest):
            break                                  # a list inside the sentence
        out.append(x[1])
        rest = rest[x.end():]
    return out


def _place(stack: list[tuple[str, str, int]], label: str, notes: list[str], where: str,
           fresh: bool) -> int:
    """The depth at which `label` goes. `fresh`: a label right after another one."""
    follow = [d for d, (k, lab, _) in enumerate(stack)
              if k in _kinds(label) and _next(k, lab) == label]
    first = [k for k in _kinds(label) if label in ("a", "1", "i", "A")]
    if fresh and first:
        return len(stack)
    if follow and first and label == "i":
        notes.append(f"{where}: ({label}) can continue depth {follow[-1]} or open a new one")
    if follow and not (label == "i" and stack[-1][0] == "1"):
        return follow[-1]
    if first:
        return len(stack)
    if follow:
        return follow[-1]
    notes.append(f"{where}: ({label}) follows nothing in {[s[1] for s in stack]}")
    for d, (k, _, _) in reversed(list(enumerate(stack))):
        if k in _kinds(label):
            return d
    return len(stack)


def read(docs: Path) -> tuple[list[Par], list[str]]:
    """All blocks of the .md files in `docs`, and notes on labels whose depth is not certain."""
    pars: list[Par] = []
    notes: list[str] = []
    for f in sorted(docs.glob("*.md")):
        section, term, term_line, intro = "", "", 0, 0
        stack: list[tuple[str, str, int]] = []
        for n, raw in enumerate(f.read_text(encoding="utf-8").split("\n"), 1):
            t = raw.strip()
            if not t:
                continue
            m = SECTION.match(t)
            if t.startswith("#"):
                section, term, term_line, intro, stack = (m[1] if m else ""), "", 0, 0, []
                kind = "heading" if m else "subpart"
                pars.append(Par(f.name, n, section, (), "", kind, t))
                continue
            if t.startswith("|"):
                pars.append(Par(f.name, n, section, (), "", "table", t))
                continue
            m = LABELS.match(t)
            if not m:
                # Unlabelled text ends the labels only in a list of definitions.
                d = re.match(r"^(.{2,80}?)(?:,|:| \(| (?:means|includes|has|refers|stands|is|are|exists|encompass|shall)\b)", t)
                heading = next(p for p in reversed(pars) if p.kind in ("heading", "subpart"))
                if "Definition" in heading.text and d and not d[1].startswith(("As used", "For purposes")):
                    term, term_line, stack = d[1].strip("“” "), n, []
                if pars[-1].kind == "heading":
                    intro = n                      # "An IRB may approve ... if:" above (a), (b)
                if d and term_line == n:
                    for label in _run_in(t[d.end() - 1:]):
                        stack.append((_kinds(label)[0], label, n))
                pars.append(Par(f.name, n, section, tuple(s[1] for s in stack), term, "par", t,
                                [s[2] for s in stack if s[2] != n] + ([term_line] if term_line and term_line != n else [])))
                continue
            labels = re.findall(r"\(([^)]+)\)", m[1]) + _run_in(t[m.end():])
            for i, label in enumerate(labels):
                if not _kinds(label):
                    break
                d = _place(stack, label, notes, f"{f.name}:{n}", i > 0)
                kinds = _kinds(label)
                kind = (stack[d][0] if d < len(stack) and stack[d][0] in kinds
                        else "i" if "i" in kinds and (stack and stack[-1][0] == "1") else
                        "a" if "a" in kinds and not stack else kinds[-1] if not stack else kinds[0])
                del stack[d:]
                stack.append((kind, label, n))
            above = [s[2] for s in stack if s[2] != n] + ([term_line] if term_line else [])
            if intro and intro not in above:
                above.append(intro)
            pars.append(Par(f.name, n, section, tuple(s[1] for s in stack), term, "par", t, above))
    return pars, notes


if __name__ == "__main__":
    import sys

    P, N = read(Path(sys.argv[1]))
    for p in P:
        print(f"{p.file}\t{p.line}\t{p.kind}\t{p.address}\t{p.text[:70]}")
    print("\n".join(N), file=sys.stderr)
