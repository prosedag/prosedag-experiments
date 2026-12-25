#!/usr/bin/env python3
"""Write inputs/case.json from a git clone of the specification. Standard library only. No model.

  make_case.py --repo G [--check]      --check compares with the file that is there, and writes nothing

case.json holds, for the folder of study.json["documents"], before and after the change:
  sections  file, heading, first and last line, bytes, and whether the change touched it. Tables of contents are left out
  before.changed_lines  the old lines from which the links are followed
  after.uses            [i, j]: section j uses a name that section i defines. The list by names follows these
  places                the lines of the two places, in both versions
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1]
DOCS = json.loads((STUDY / "study.json").read_text(encoding="utf-8"))["documents"]
TOC = "mdformat-toc"
PLACES = {      # file, its first line, its last line. The texts are the same in both versions
    "network_check": ("p2p-interface.md", "- _[REJECT]_ `bid.builder_index` is a valid/active builder index -- i.e.", "  `is_active_builder(state, bid.builder_index)` returns `True`."),
    "block_check": ("beacon-chain.md", "        # Verify that the builder is active", "        assert is_active_builder(state, builder_index)"),
}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True).stdout.decode("utf-8")


def documents(repo: Path, commit: str) -> dict[str, str]:
    """File name below the folder -> text."""
    names = git(repo, "ls-tree", "-r", "--name-only", commit, DOCS["folder"] + "/").split()
    return {n[len(DOCS["folder"]) + 1:]: git(repo, "show", f"{commit}:{n}") for n in names if n.endswith(".md")}


def sections(docs: dict[str, str]) -> list[dict]:
    """From one heading to the next one of any level. A # in a code block is no heading."""
    out: list[dict] = []
    for file, text in sorted(docs.items()):
        cur, code = None, False
        for n, line in enumerate(text.split("\n"), 1):
            if line.startswith("```"):
                code = not code
            if re.match(r"#+ ", line) and not code:
                cur = {"file": file, "heading": line.strip("# "), "first": n, "lines": []}
                out.append(cur)
            if cur:
                cur["lines"].append(line)
                cur["last"] = n
    for s in out:
        s["text"] = "\n".join(s.pop("lines"))
    return [s for s in out if TOC not in s["text"]]


def mark_changed(these: list[dict], others: list[dict]) -> None:
    """A section is changed if the other version has none with the same file, heading and text."""
    same = {(s["file"], s["heading"], s["text"].strip()) for s in others}
    for s in these:
        s["changed"] = (s["file"], s["heading"], s["text"].strip()) not in same


def uses(secs: list[dict]) -> list[list[int]]:
    """A name is a word in code marks in a heading, or a function or class of the code. Any word of a text can use it."""
    defined: dict[str, set[int]] = {}
    for i, s in enumerate(secs):
        for name in re.findall(r"`([A-Za-z_][A-Za-z0-9_]+)`", s["heading"]) + re.findall(r"^(?:def|class) (\w+)", s["text"], re.M):
            defined.setdefault(name, set()).add(i)
    return sorted([i, j] for j, s in enumerate(secs) for i in {i for w in set(re.findall(r"\w+", s["text"])) for i in defined.get(w, ())} if i != j)


def old_lines(diff: str, before: dict[str, str], secs: list[dict]) -> list[list]:
    """[file, line] for each old line that was altered or removed. Where the change only added lines inside a section, it is
    the last line with text before them. Only lines of changed sections: a whole new section starts nothing."""
    out, file, rows = set(), None, diff.split("\n")
    for i, line in enumerate(rows):
        if line.startswith("--- a/"):
            file = line[len("--- a/" + DOCS["folder"]) + 1:]
        if not (m := re.match(r"@@ -(\d+)(?:,(\d+))? \+", line)):
            continue
        first, count, text = int(m[1]), int(m[2] or 1), before[file].split("\n")
        if count:
            got = [n for n in range(first, first + count) if text[n - 1].strip()]
        else:
            added = next((r[1:] for r in rows[i + 1:] if r[1:].strip()), "")
            if re.match(r"#+ ", added):         # also if the section above it has changed for another reason
                continue
            while first > 1 and not text[first - 1].strip():
                first -= 1
            got = [first]
        out |= {(file, n) for n in got if any(s["changed"] and s["file"] == file and s["first"] <= n <= s["last"] for s in secs)}
    return [list(x) for x in sorted(out)]


def find(docs: dict[str, str], file: str, first: str, last: str) -> dict:
    """The lines from `first` to `last`. They must be there once."""
    text = docs[file].split("\n")
    at = [n for n, l in enumerate(text, 1) if l == first and last in text[n:n + 3]]
    if len(at) != 1:
        sys.exit(f"{file}: the place is there {len(at)} times")
    return {"file": file, "lines": [at[0], text.index(last, at[0]) + 1]}


def make(repo: Path) -> dict:
    old, new = documents(repo, DOCS["before"]), documents(repo, DOCS["after"])
    a, b = sections(old), sections(new)
    mark_changed(a, b)
    mark_changed(b, a)
    diff = git(repo, "diff", "-U0", "--no-color", "--no-ext-diff", "--no-renames", "--diff-algorithm=myers", DOCS["before"], DOCS["after"], "--", DOCS["folder"])
    lines, links = old_lines(diff, old, a), uses(b)
    if bare := [s["heading"] for s in a if s["changed"] and not any(f == s["file"] and s["first"] <= n <= s["last"] for f, n in lines)]:
        sys.exit(f"changed sections without a changed line: {bare}")
    for s in a + b:
        s["bytes"] = len(s.pop("text").encode())
    places = {k: {"before": find(old, *v), "after": find(new, *v)} for k, v in PLACES.items()}
    return {"before": {"sections": a, "changed_lines": lines}, "after": {"sections": b, "uses": links}, "places": places}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--check", action="store_true")
    x = p.parse_args()
    text, to = json.dumps(make(x.repo), indent=None, sort_keys=True, separators=(",", ":")).replace('},{"bytes"', '},\n{"bytes"') + "\n", STUDY / "inputs/case.json"
    if x.check:
        sys.exit(0 if to.read_text(encoding="utf-8") == text else "inputs/case.json is not what the clone gives")
    to.write_text(text, encoding="utf-8")
