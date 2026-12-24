#!/usr/bin/env python3
"""Read one annotated copy with prosedag and write what the scorer needs as JSON.

Runs with the Python of the environment that holds prosedag. Every call names the config.

Commands run with `python -I`, so that a script which the agent left in its folder is never imported.

Place of a node. The source line of its header, or, if the header stands alone on its line, of the first
text that belongs to it.

A graph that does not build. If IDs exist twice, `repair` numbers them in a copy, and the links of
that copy are scored. `builds` and `repairs` say so.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from bisect import bisect_right
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rules.structure import read as read_source  # noqa: E402
from rules.words import regex_clean, words  # noqa: E402

from prosedag.parsers.markdown_clean import CleanError, apply_spans, clean_spans  # noqa: E402
from prosedag.parsers.markdown_parser import load_config, node_lines  # noqa: E402


def run(config: Path, target: Path, *cmd: str) -> subprocess.CompletedProcess:
    """Run a prosedag command on `target` with this config; the caller checks the exit code."""
    exe = [sys.executable, "-I", "-m", "prosedag", target.name, "--config", str(config.resolve()), *cmd]
    return subprocess.run(exe, cwd=target.parent, capture_output=True, text=True)


# ---- a graph that does not build -------------------------------------------------------

def repair(docs: Path, config: Path) -> list[str]:
    """Number the topics that give an ID twice, until the graph builds. Edits `docs`, a copy.
    A citation of such an ID goes to the node in its own file, if there is one."""
    log: list[str] = []
    header = re.compile(r"\*\*(Definition|Rule|Exception)(\s*\[[^\]@]*\])?\s*\((.*?)\)(\s*\[@[^\]]*\])*\s*:?\*\*:?")
    slug = lambda t, topic: f"@{t.lower()}:" + re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")
    seen: dict[str, str] = {}
    counts: collections.Counter = collections.Counter()
    for f in sorted(docs.glob("*.md")):
        text, renamed = f.read_text(encoding="utf-8", errors="replace"), {}

        def number(m: re.Match) -> str:
            """The header, with a number added to its topic if its ID came before."""
            i = slug(m[1], m[3])
            counts[i] += 1
            if counts[i] == 1:
                seen[i] = f.name
                return m[0]
            new = f"{m[3]} {counts[i]}"
            log.append(f"{f.name}: {i} again, now ({new})")
            if seen[i] != f.name and i not in renamed:
                renamed[i] = slug(m[1], new)
            return m[0].replace(f"({m[3]})", f"({new})", 1)

        text = re.sub(r"^(\s*(?:[-*#>]+\s+)*)" + header.pattern,
                      lambda m: m[1] + number(header.match(m[0][len(m[1]):])), text, flags=re.M)
        for old, new in renamed.items():
            text = re.sub(re.escape(old) + r"(?![a-z0-9-])", new, text)
        f.write_text(text, encoding="utf-8")
    return log


# ---- one session -----------------------------------------------------------------------

def collect(source: Path, docs: Path, config: Path) -> dict:
    """The record of one annotated copy: check, lint, words, nodes, links and refs."""
    pars, _ = read_source(source)
    names = sorted(f.name for f in source.glob("*.md"))
    out: dict = {"files_missing": [n for n in names if not (docs / n).exists()],
                 "files_added": sorted(f.name for f in docs.glob("*") if f.name not in names)}
    check = run(config, docs, "check", "--json")
    lint = run(config, docs, "lint", "--strict-lint")
    try:
        c = json.loads(check.stdout)
        out["check"] = {"exit": check.returncode, "nodes": c["nodes"], "edges": c["edges"],
                        "files_without_nodes": c["files_without_nodes"],
                        "findings": dict(collections.Counter(f["code"] for f in c["findings"]))}
    except ValueError:
        out["check"] = {"exit": check.returncode, "error": check.stderr.strip()[-600:]}
    out["lint"] = {"exit": lint.returncode, "codes": dict(collections.Counter(re.findall(r"\b[WHE]_[A-Z_]+\b", lint.stdout + lint.stderr)))}

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "docs"
        work.mkdir()
        for n in names:
            if (docs / n).exists():
                (work / n).write_bytes((docs / n).read_bytes())
        export = run(config, work, "export", "--format", "json")
        out["builds"], out["repairs"] = export.returncode == 0, []
        if export.returncode:
            out["build_error"] = export.stderr.strip()[-600:]
            out["repairs"] = repair(work, config)
            export = run(config, work, "export", "--format", "json")
            if export.returncode:
                out["repair_failed"] = export.stderr.strip()[-600:]
                return out
        g = json.loads(export.stdout)
        cfg = load_config(str(config))
        out["words"], held, declared, first = {}, {}, {}, {}
        for n in names:
            if not (work / n).exists():
                continue
            text, src = (work / n).read_text(encoding="utf-8", errors="replace"), (source / n).read_text(encoding="utf-8")
            try:
                spans = clean_spans(text, cfg, "drop", n)
                clean, by = apply_spans(text, spans), "tool"
            except CleanError as err:
                spans, clean, by = [], regex_clean(text), f"regex: {err}"
            w, to_source = words(src, clean)
            out["words"][n] = w | {"exported_by": by}
            # annotated line -> source line, by the position of its text in the clean copy
            starts = [0]
            for l in text.split("\n"):
                starts.append(starts[-1] + len(l) + 1)
            clean_at = [0]
            for l in clean.split("\n"):
                clean_at.append(clean_at[-1] + len(l) + 1)
            line_map: dict[int, int] = {}
            for i in range(len(starts) - 1):
                votes = collections.Counter()
                for pos in range(starts[i], starts[i + 1] - 1, 7):
                    if any(a <= pos < b for a, b, _ in spans):
                        continue
                    new = pos + sum(len(r) - (b - a) for a, b, r in spans if b <= pos)
                    s = to_source.get(bisect_right(clean_at, new))
                    if s:
                        votes[s] += 1
                if votes:
                    line_map[i + 1] = votes.most_common(1)[0][0]
            for nid, ranges in node_lines(text, cfg).items():
                got = []
                for a, b, _ in ranges:
                    got += [line_map[x] for x in range(a, b + 1) if x in line_map]
                if got:
                    first[n, nid] = got[0]
                held.setdefault(nid, set()).update((n, x) for x in got)
            declared[n] = line_map
    kind = {(p.file, p.line): p for p in pars}
    nodes = {}
    for nid in g["nodes"]:
        a = g["attrs"][nid]
        f = Path(a["source_file"]).name
        at = declared.get(f, {}).get(a["line"]) or first.get((f, nid))
        nodes[nid] = {"type": a["type"], "topic": a["topic"], "file": f, "line": a["line"],
                      "at": [f"{f}|{at}"] if at else [], "parent": a["parent_id"],
                      "holds": sorted(f"{x}|{y}" for x, y in held.get(nid, ()))}
        if at:
            nodes[nid]["heading"] = kind[f, at].kind in ("heading", "subpart")
    alias = {x: nid for nid in g["nodes"] for x in g["attrs"][nid]["aliases"]} | {n: n for n in g["nodes"]}
    out["nodes"] = nodes
    out["edges"] = sorted({(alias.get(a, a), alias.get(b, b), r) for a, b, r, _ in g["edge_sites"]})
    out["dangling"] = [e for e in out["edges"] if e[0] not in nodes or e[1] not in nodes]
    out["nesting_edges"] = len(g["edges"]) - len(out["edges"])
    edge_pairs = {(a, b) for a, b, _ in out["edges"]}
    out["refs"] = sorted({(alias.get(s, s), alias.get(t, t)) for t, sites in g["refs"].items() for _, s in sites if s} - edge_pairs)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--docs", type=Path, required=True)
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--given-config", type=Path, help="the copy the session worked with; its hash must be the same")
    p.add_argument("--out", type=Path, required=True)
    x = p.parse_args()
    r = collect(x.source, x.docs, x.config)
    if x.given_config:
        h = [hashlib.sha256(f.read_bytes()).hexdigest() for f in (x.config, x.given_config)]
        r["config_untouched"] = h[0] == h[1]
    x.out.write_text(json.dumps(r, indent=1, ensure_ascii=True, sort_keys=True) + "\n")
