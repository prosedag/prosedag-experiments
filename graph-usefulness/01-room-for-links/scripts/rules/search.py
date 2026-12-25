"""The search that stands for an agent with a plain text search. Standard library only.

It ranks all sections of a document set with BM25 (k1 = 1.5, b = 0.75). What it knows of a section is its own text, its
title and the titles above it, the document's title included. Words are compared in small letters and without a plural
"s". A code name counts as a whole and by its parts: `hostUsers` is also "host" and "user".

Near-copies count as one hit. The contracts share many clauses, and somebody who works in one contract passes over the
same clause in ten others. The copies of the section that the paragraph stands in are left out with it.

There are two queries, each word once. One is made of all words of the paragraph, without the words of the template
(runs of five words that stand in several proposals, such as the standard questions). The other is made of its names:
  - the titles of its section and of what stands above it
  - terms that the documents define and the paragraph uses, and what the contracts mark as a term of a cover page
  - code names: text between backticks, words such as RuntimeClass, runAsUser, --api-audiences, user_namespaces, and
    abbreviations such as CRI
"""
from __future__ import annotations

import math
import re

from rules.addresses import Source
from rules.draw import near, runs

CODE_NAME = re.compile(r"--[a-z][\w-]+|\b[A-Z]?[a-z0-9]+(?:[A-Z][a-z0-9]*)+\b|\b(?:[A-Z][a-z0-9]+){2,}\b|\b\w+(?:_\w+)+\b|\b[A-Z]{2,}[a-z]?\b")


def words(text: str) -> list[str]:
    """The words of a text as the search compares them."""
    out = []
    for w in re.findall(r"[A-Za-z0-9_]+", text):
        parts = [x for x in re.split(r"_|(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", w) if x]
        out += [w] + (parts if len(parts) > 1 else [])
    small = [w.lower() for w in out]
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in small]


def code_names(text: str) -> set[str]:
    """The code names and abbreviations in a text."""
    ticked = {w.strip(".,:;()[]{}\"'") for t in re.findall(r"`([^`\n]+)`", text) for w in re.split(r"[\s=]+", t)}
    return {w for w in ticked if re.search(r"[A-Za-z]{2}", w)} | set(CODE_NAME.findall(re.sub(r"\]\([^)]*\)|https?://\S+", " ", text)))


class Search:
    """BM25 over the sections of a source."""

    def __init__(self, source: Source, k1: float = 1.5, b: float = 0.75):
        self.source, self.k1, self.b = source, k1, b
        self.count: dict[str, dict[str, int]] = {}
        for s in source.sections:
            titles = [source.sections[x]["title"] for x in source.above(s)] + [source.sections[s]["title"]]
            own = source.text(s)
            if not own.strip():
                continue                               # a document as a whole has no text of its own
            c: dict[str, int] = {}
            for w in words(" ".join(titles) + " " + own):
                c[w] = c.get(w, 0) + 1
            self.count[s] = c
        self.copies = self._copies({s: runs(source.text(s)) for s in self.count})
        self.length = {s: sum(c.values()) for s, c in self.count.items()}
        self.mean = sum(self.length.values()) / len(self.length)
        self.having: dict[str, int] = {}
        for c in self.count.values():
            for w in c:
                self.having[w] = self.having.get(w, 0) + 1

    @staticmethod
    def _copies(texts: dict[str, set]) -> dict[str, set[str]]:
        """{section: its near-copies}. Only sections that share a run of words are compared."""
        having: dict[tuple, list[str]] = {}
        for s, some in texts.items():
            for r in some:
                having.setdefault(r, []).append(s)
        out = {}
        for s, some in texts.items():
            others = {x for r in some for x in having[r]} - {s}
            out[s] = {x for x in others if near(some, texts[x])}
        return out

    def rank(self, query: set[str], leave_out: str) -> list[str]:
        """The sections that share a word with the query, the best first, without the section `leave_out`. Equal scores
        keep the order of the documents."""
        n, score = len(self.count), {}
        for s, c in self.count.items():
            if s == leave_out:
                continue
            x = 0.0
            for w in sorted(query & c.keys()):
                idf = math.log(1 + (n - self.having[w] + 0.5) / (self.having[w] + 0.5))
                x += idf * c[w] * (self.k1 + 1) / (c[w] + self.k1 * (1 - self.b + self.b * self.length[s] / self.mean))
            if x:
                score[s] = x
        return sorted(score, key=lambda s: -score[s])

    def hits(self, query: set[str], leave_out: str, first: int) -> list[list[str]]:
        """The first hits, each with its near-copies."""
        own = self.copies.get(leave_out, set())
        out: list[list[str]] = []
        for s in self.rank(query, leave_out):
            if s in own:
                continue
            group = next((g for g in out if g[0] in self.copies[s]), None)
            if group:
                group.append(s)
            elif len(out) < first:
                out.append([s])
        return out

    def rare_word(self, text: str, section: str, most: int) -> set[str]:
        """The words of the text that also stand in `section` and in at most `most` sections."""
        return {w for w in set(words(text)) & self.count.get(section, {}).keys() if self.having[w] <= most}
