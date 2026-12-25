#!/usr/bin/env python3
"""Read one annotated copy with prosedag and write its graph as JSON: nodes, the source lines that each one holds, and links.
Runs with the Python of the environment that holds prosedag.

If the graph does not load because an ID exists twice, `repair` of annotation-fidelity/01 numbers the IDs in a copy, and the
graph of that copy counts. A graph that still does not load is empty, so it reaches nothing.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "annotation-fidelity/01-needed-links/scripts"))
from rules.words import regex_clean, words  # noqa: E402  (that study is finished: its files do not change)
from sessions.collect import repair, run  # noqa: E402

from prosedag.parsers.markdown_clean import CleanError, apply_spans, clean_spans  # noqa: E402
from prosedag.parsers.markdown_parser import load_config, node_lines  # noqa: E402

FLAT = "__"         # light-client/fork.md -> light-client__fork.md, because `repair` reads one folder


def clean_text(text: str, cfg, name: str) -> str:
    try:
        return apply_spans(text, clean_spans(text, cfg, "drop", name))
    except CleanError:
        return regex_clean(text)


def collect(source: Path, docs: Path, config: Path) -> dict:
    names = sorted(str(f.relative_to(source)) for f in source.rglob("*.md"))
    out: dict = {"files_missing": [n for n in names if not (docs / n).is_file()], "repairs": [], "graph": {"nodes": {}, "edges": []}}
    check = run(config, docs, "check", "--json")
    try:
        c = json.loads(check.stdout)
        out["check"] = {"exit": check.returncode, "nodes": c["nodes"], "edges": c["edges"], "files_without_nodes": c["files_without_nodes"],
                        "findings": dict(collections.Counter(f["code"] for f in c["findings"]))}
    except ValueError:
        out["check"] = {"exit": check.returncode, "error": check.stderr.strip()[-600:]}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "docs"
        work.mkdir()
        for n in names:
            if (docs / n).is_file():
                shutil.copyfile(docs / n, work / n.replace("/", FLAT))
        export = run(config, work, "export", "--format", "json")
        if export.returncode:
            out["repairs"] = repair(work, config)
            export = run(config, work, "export", "--format", "json")
        out["loads"] = export.returncode == 0
        cfg, held, out["words_changed"] = load_config(str(config)), collections.defaultdict(set), {}
        for n in names:
            f = work / n.replace("/", FLAT)
            if not f.is_file():
                continue
            text, src = f.read_text(encoding="utf-8", errors="replace"), (source / n).read_text(encoding="utf-8")
            out["words_changed"][n] = len(words(src, clean_text(text, cfg, n))[0]["changed"])
            if out["loads"]:
                to_source = words(src, text)[1]             # annotated line -> source line
                for nid, ranges in node_lines(text, cfg).items():
                    held[nid] |= {(n, to_source[x]) for a, b, _ in ranges for x in range(a, b + 1) if x in to_source}
        if not out["loads"]:
            out["load_error"] = export.stderr.strip()[-600:]
            return out
    g = json.loads(export.stdout)
    alias = {x: n for n in g["nodes"] for x in g["attrs"][n]["aliases"]} | {n: n for n in g["nodes"]}
    out["graph"] = {
        "nodes": {n: {"type": g["attrs"][n]["type"], "topic": g["attrs"][n]["topic"], "file": Path(g["attrs"][n]["source_file"]).name.replace(FLAT, "/"),
                      "parent": g["attrs"][n]["parent_id"], "holds": [list(x) for x in sorted(held.get(n, ()))]} for n in g["nodes"]},
        "edges": [list(e) for e in sorted({(alias.get(a, a), alias.get(b, b), r) for a, b, r, _ in g["edge_sites"]})]}
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for n in ("source", "docs", "config", "given-config", "out"):
        p.add_argument("--" + n, type=Path, required=True)
    x = p.parse_args()
    r = collect(x.source, x.docs, x.config)
    h = [hashlib.sha256(f.read_bytes()).hexdigest() if f.is_file() else None for f in (x.config, x.given_config)]
    r["config_untouched"] = h[0] == h[1]
    x.out.write_text(json.dumps(r, sort_keys=True) + "\n", encoding="utf-8")
