"""When a word of the source counts as changed. Standard library only.

The copy without its annotations (what `export --format markdown --headers drop` gives) is
compared with the source, word by word. `changed` holds real differences, `marks` those in Markdown
signs only (`bare_words`), `leftover` annotation syntax that is still in the clean copy, `added_breaks` the number
of added paragraph breaks.
"""
from __future__ import annotations

import collections
import difflib
import re

LEFTOVER = re.compile(
    r"\*{1,3}(?:Definition|Rule|Exception)\b[^*\n]{0,160}\*{1,3}:?"      # a header that gives no node
    r"|\[(?:->|→)[^\]\n]*\]?|\[ref:[^\]\n]*\]?"                          # a citation
    r"|^\s*>\s*\[(?:edge|meta)\b.*$|^\s*>\s*$"                           # a block line
    r"|\(?@(?:definition|rule|exception):[a-z0-9-]+\)?", re.M)


LEADING = re.compile(r"[#>*+-]+")                       # signs that begin a heading, a quote or a list item
RULED = re.compile(r"\*{3,}|-{3,}|_{3,}")                # a line across the page


def bare_words(tokens: list[tuple[str, bool]]) -> list[str]:
    """The words without Markdown signs. A token is (word, only signs stand before it on its line).

    Only what is surely a sign goes: `*` and backticks in a word, `_` at its edges, a backslash before a
    sign, and #, >, -, * or + at the start of a line. Words are never joined, and a hyphen or a ">" within
    a line stays.
    """
    out = []
    for w, leading in tokens:
        if leading and (LEADING.fullmatch(w) or RULED.fullmatch(w)):
            continue
        if re.search(r"[^*`_]", w):
            w = re.sub(r"\\(?=[^\w\s])", "", w)
            w = re.sub(r"[*`]|(?<![A-Za-z0-9])_+|_+(?![A-Za-z0-9])", "", w)
        out.append(w)
    return [w for w in out if w]


def words(source: str, clean: str) -> tuple[dict, dict[int, int]]:
    """Every difference of the clean copy from the source, and clean line -> source line."""
    left = [m.group(0).strip() for m in LEFTOVER.finditer(clean) if m.group(0).strip() not in (">", "")]
    bare = LEFTOVER.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), clean)

    def tokens(t: str):
        """(word, line number, do only signs stand before it on the line) for each word."""
        out = []
        for n, l in enumerate(t.split("\n"), 1):
            leading = True
            for w in l.split():
                out.append((w, n, leading))
                leading = leading and bool(LEADING.fullmatch(w))
        return out

    a, b = tokens(source), tokens(bare)
    wa, wb = [x[0] for x in a], [x[0] for x in b]
    changed, marks, lines = [], [], collections.defaultdict(collections.Counter)
    ops = [("equal", 0, len(wa), 0, len(wb))] if wa == wb else \
        difflib.SequenceMatcher(None, wa, wb, autojunk=False).get_opcodes()
    for op, i1, i2, j1, j2 in ops:
        if op == "equal":
            for i, j in zip(range(i1, i2), range(j1, j2)):
                lines[b[j][1]][a[i][1]] += 1
            continue
        was, now = " ".join(wa[i1:i2]), " ".join(wb[j1:j2])
        rec = {"source_line": a[min(i1, len(a) - 1)][1], "was": was, "now": now, "before": " ".join(wa[max(0, i1 - 5):i1])}
        (marks if bare_words([(w, s) for w, _, s in a[i1:i2]]) == bare_words([(w, s) for w, _, s in b[j1:j2]]) else changed).append(rec)
    to_source = {n: c.most_common(1)[0][0] for n, c in lines.items()}
    pieces = collections.Counter(to_source.values())
    return ({"changed": changed, "marks": marks, "leftover": left,
             "added_breaks": sum(v - 1 for v in pieces.values()),
             "blank_lines_only": source != clean and not changed and not marks and not left}, to_source)


def regex_clean(text: str) -> str:
    """Only for a file that the tool cannot export."""
    return LEFTOVER.sub("", text)
