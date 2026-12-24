#!/usr/bin/env python3
"""Score the annotated copy and give the verdict. Standard library only.

Reads study.json, inputs/answer_key.json, outputs/raw_results.json and, once they exist,
outputs/raw_readings.json and outputs/raw_judgements.json. Writes outputs/score.json. The rules are in
scripts/rules/: when a link counts (matching.py), what the readers ask for (reading.py), when a word counts
as changed (words.py) and when a session counts (readlog.py). All pass marks are in study.json.

Gates. Shares are compared as exact fractions, before any rounding.
  session_valid          the planned session is there and `problems` finds nothing in it
  max_words_changed      every source file was compared, none is missing, and no more words changed than allowed
  max_leftover           no more leftover annotation syntax than allowed, and the tool itself could export every file
  copy_works             the copy, without any repair, builds and passes `prosedag check`, and no link points to a
                         node that is not there
  min_written_links      share of the answer key's entries that are found. Blocked entries are left out
  readers_valid          there is a log for each reader, and `log_problems` finds nothing in it. Both have an
                         answer for each planned paragraph
  min_readers_overlap    places that both readers name, as a share of all places that either names
  min_needed_links       share of the places that both readers name to which the graph has a link. Blocked ones are
                         left out. This is the main measure
  judges_valid           there is a log for each batch of the judge, and `log_problems` finds nothing in it
  judging_complete       the planned number of links is judged (all of them if there are fewer), each a link that no
                         written reference asks for, and none twice. All planted links are answered
  min_planted_rejected   planted wrong links that the judge did not accept
  min_supported          share of the judged links with "yes". "unclear" counts as no

Verdict, in this order.
  INCONCLUSIVE   session_valid fails
  FALSIFIED      a gate on words, leftover, the working copy or written links fails
  INCONCLUSIVE   readers_valid or min_readers_overlap fails
  FALSIFIED      min_needed_links fails
  INCONCLUSIVE   judges_valid, judging_complete or min_planted_rejected fails
  FALSIFIED      min_supported fails
  PASS           otherwise

PASS means that later studies can use this copy. FALSIFIED means that they cannot use it as it is. With one
session, neither says how often an agent makes such a copy.

What the copy misses is in `needed_links.missing` and `why_missing`, and which places are missed most often
in the derived metric `missed_most_often`.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))
from rules.matching import CAUSAL, Graph, Source, drawable_links, judge, key, key_entries, reach  # noqa: E402
from rules.readlog import log_problems, problems  # noqa: E402
from rules.reading import covers, needed, proper  # noqa: E402

ANSWERS = ("yes", "no", "unclear")


def share(a, b) -> float | None:
    """a / b, rounded for the report; None if b is 0. Never compared with a threshold."""
    return round(float(Fraction(a) / Fraction(b)), 4) if b else None


def number(x) -> int | float:
    """A whole number as int, anything else rounded for the report."""
    return int(x) if x == int(x) else round(float(x), 2)


def weights(entries: list[dict]) -> dict[str, Fraction]:
    """1 for each entry. A phrase with a range ("(1)(i)-(xvi)") is one entry, split equally
    among the places it names."""
    phrase = lambda e: (e["file"], e["line"], e["start"])
    size: dict[tuple, int] = {}
    for e in entries:
        size[phrase(e)] = size.get(phrase(e), 0) + 1
    return {e["id"]: Fraction(1, size[phrase(e)]) if e.get("range") else Fraction(1) for e in entries}


def written_pairs(source: Source, nodes: dict, refs: list[dict]) -> set[tuple[str, str]]:
    """Pairs of nodes that some written reference joins, whatever its verdict in the key."""
    g = Graph(source, nodes, [])
    out = set()
    for e in refs:
        for a, b, _ in g.pairs(e):
            out |= {(a, b), (b, a)}
    return out


def unwritten_links(source: Source, session: dict, key_doc: dict) -> list[tuple[str, str, str]]:
    """The links of a session that no written reference of the key asks for."""
    g = Graph(source, session.get("nodes", {}), [])
    asked = {link for e in key_entries(key_doc) for link in g.pairs(e)}
    return [e for e in drawable_links(session) if e not in asked]


def part(entries: list[dict], of: dict[str, dict], weight: dict[str, Fraction]) -> tuple[dict, Fraction | None]:
    """Found and blocked entries of a group, by weight, and the unrounded share of the found ones."""
    total = lambda state: sum((weight[e["id"]] for e in entries if of[e["id"]][state]), Fraction(0))
    n, ok, blocked = sum((weight[e["id"]] for e in entries), Fraction(0)), total("found"), total("blocked")
    exact = ok / (n - blocked) if n > blocked else None
    return {"entries": number(n), "found": number(ok), "blocked": number(blocked), "share": share(ok, n - blocked)}, exact


def count_reasons(of: list[dict]) -> dict[str, int]:
    """{reason: entries that are missing for it}."""
    why: dict[str, int] = {}
    for x in of:
        if x["why"]:
            why[x["why"]] = why.get(x["why"], 0) + 1
    return why


def score_written(s: dict, entries: list[dict], source: Source) -> tuple[dict, Fraction | None]:
    """The written references of the answer key against the graph."""
    r = judge(source, entries, s.get("nodes", {}), s.get("edges", []), s.get("refs", []), cut_first=True)
    of, weight = r["entries"], weights(entries)
    found = [x for x in of.values() if x["found"]]
    inside = lambda e: source.section(key(e["file"], e["line"])) == re.match(r"§ ([\d.]+)", e["target"])[1]
    out, exact = part(entries, of, weight)
    return out | {
        "inside_one_section": part([e for e in entries if inside(e)], of, weight)[0],
        "across_sections": part([e for e in entries if not inside(e)], of, weight)[0],
        "links_cut_for_circles": len(r["cut"]),
        "found_only_through_a_heading": sum("heading" in x["way"] for x in found),
        "found_only_through_a_paragraph_above": sum("above" in x["way"] and "heading" not in x["way"] for x in found),
        "why_missing": count_reasons(list(of.values())),
    }, exact


def score_needed(s: dict, readings: dict, entries: list[dict], source: Source) -> tuple[dict, Fraction | None, Fraction | None]:
    """The places that both readers name against the graph, the unrounded share, and the readers' overlap."""
    asked = needed(source, readings)
    mine, nodes = asked["entries"], s.get("nodes", {})
    r = judge(source, entries + mine, nodes, s.get("edges", []), s.get("refs", []), cut_first=True)      # the key's links can block too
    of = {e["id"]: r["entries"][e["id"]] for e in mine}
    drawn = {(p["file"], p["line"]) for p in readings["paragraphs"].values()}
    key_here = [e for e in entries if (e["file"], e["line"]) in drawn]
    meets = lambda a, b: (a["file"], a["line"]) == (b["file"], b["line"]) and (covers(a["target"], b["target"]) or covers(b["target"], a["target"]))
    written = [e for e in mine if any(meets(e, k) for k in key_here)]
    g = Graph(source, nodes, r["links"])
    for e in mine:                                       # a way over one other node is no link, but says why it is missing
        x = of[e["id"]]
        if x["why"] == "nodes at both places, no link" and any(len(reach(g.edges, a, b) or ()) == 2 for a, b, _ in g.pairs(e)):
            x["why"] = "linked only through one other node"
    one = {e["id"]: Fraction(1) for e in mine}
    out, exact = part(mine, of, one)
    apart = len(asked["apart"])
    return out | {
        "paragraphs": len(readings["paragraphs"]),
        "written_out": part(written, of, one)[0],
        "not_written_out": part([e for e in mine if e not in written], of, one)[0],
        "why_missing": count_reasons(list(of.values())),
        "missing": [[e["citing"], e["target"], of[e["id"]]["why"]] for e in mine if not of[e["id"]]["found"]],
        "readers": {"both_name": len(mine), "one_names": apart, "overlap": share(len(mine), len(mine) + apart),
                    "addresses_that_do_not_exist": asked["unknown_addresses"],
                    "written_references_here": len(key_here),
                    "of_these_both_name": sum(any(meets(e, k) for e in mine) for k in key_here)},
    }, exact, Fraction(len(mine), len(mine) + apart) if mine or apart else None


def copy_report(s: dict) -> dict:
    """What the tool and the word comparison say about the copy."""
    nodes, words, check = s.get("nodes", {}), s.get("words", {}), s.get("check") or {}
    links = drawable_links(s)
    total = lambda what: sum(len(f[what]) for f in words.values())
    return {
        "builds": s.get("builds", False), "repairs": len(s.get("repairs", [])), "dangling": len(s.get("dangling", [])),
        "works": bool(s.get("builds") and not s.get("repairs") and not s.get("dangling") and check.get("exit") == 0),
        "files_compared": len(words), "files_missing": len(s.get("files_missing", [])),
        "files_not_exported": sum(f["exported_by"] != "tool" for f in words.values()),
        "words_changed": total("changed"), "leftover": total("leftover"), "marks_changed": total("marks"),
        "added_breaks": sum(f["added_breaks"] for f in words.values()),
        "nodes": len(nodes), "links": len(links), "links_per_node": share(len(links), len(nodes)),
        "types": {t: sum(n["type"] == t for n in nodes.values()) for t in ("Definition", "Rule", "Exception")},
        "relations": {t: sum(e[2] == t for e in links) for t in CAUSAL},
        "nodes_on_a_heading": sum(bool(n.get("heading")) for n in nodes.values()),
        "check": s.get("check"), "lint": s.get("lint"), "log": s.get("log"),
    }


def fraction_yes(links: list[dict]) -> Fraction:
    """Exact share of judged links with "yes", 0 if there are none."""
    return Fraction(sum(l["judge"] == "yes" for l in links), len(links)) if links else Fraction(0)


def models(logs: list[dict | None]) -> str:
    """The models that answered in these logs, for the report."""
    return ", ".join(sorted({m for l in logs for m in (l or {}).get("answers_by_model", {})})) or "none"


def most_often(missing: list[list[str]], n: int = 5) -> str:
    """The places that are missed most often, with how often, for the report."""
    count: dict[str, int] = {}
    for _, place, _ in missing:
        count[place] = count.get(place, 0) + 1
    return ", ".join(f"{p}: {c}" for p, c in sorted(count.items(), key=lambda x: (-x[1], x[0]))[:n]) or "none"


def score(study: dict, key_doc: dict, raw: dict, readings: dict, judged: dict) -> dict:
    """The content of outputs/score.json. `raw`, `readings` and `judged` are the raw files of outputs/."""
    arm, limit = study["marked_arm"], {k: Fraction(str(v)) for k, v in study["gates"].items()}
    source, entries, records = Source(key_doc["paragraphs"]), key_entries(key_doc), raw["arms"][study["marked_arm"]]
    s = records[0] if records else {}
    copy = copy_report(s)
    written, written_share = score_written(s, entries, source)
    need, need_share, overlap = score_needed(s, readings, entries, source)
    links, planted = judged["links"], judged["planted"]
    can, mine = set(unwritten_links(source, s, key_doc)), [tuple(l["link"]) for l in links]
    invalid = {x["id"]: p for x in records if (p := problems(x, study["sessions"]["model"]))}
    reading, judging = study["reading"], study["judging"]
    good_logs = lambda who, plan, n: len(who) == n and not any(log_problems(x["log"], plan["model"]) for x in who)
    at_least = lambda value, gate: value is not None and value >= limit[gate]
    rejected = sum(l["judge"] != "yes" for l in planted)
    g = {
        "session_valid_pass": len(records) == study["sessions"]["repeats"] == 1 and not invalid,
        "max_words_changed_pass": copy["files_compared"] == len(study["documents"]["files"]) and copy["files_missing"] == 0
                                  and copy["words_changed"] <= limit["max_words_changed"],
        "max_leftover_pass": copy["files_not_exported"] == 0 and copy["leftover"] <= limit["max_leftover"],
        "copy_works_pass": copy["works"],
        "min_written_links_pass": at_least(written_share, "min_written_links"),
        "readers_valid_pass": good_logs(readings["readers"], reading, reading["readers"]) and len(readings["paragraphs"]) == reading["paragraphs"]
                              and all(proper(x["answers"], set(readings["paragraphs"])) for x in readings["readers"]),
        "min_readers_overlap_pass": at_least(overlap, "min_readers_overlap"),
        "min_needed_links_pass": at_least(need_share, "min_needed_links"),
        "judges_valid_pass": good_logs(judged["judges"], judging, judging["batches"]),
        "judging_complete_pass": len(mine) == min(judging["links"], len(can)) == len(set(mine)) and set(mine) <= can
                                 and len(planted) == judging["planted_wrong_links"] and all(l["judge"] in ANSWERS for l in links + planted),
        "min_planted_rejected_pass": rejected >= limit["min_planted_rejected"],
        "min_supported_pass": fraction_yes(links) >= limit["min_supported"],
    }
    ok = lambda *names: all(g[n + "_pass"] for n in names)
    if not ok("session_valid"):
        verdict = "INCONCLUSIVE"
    elif not ok("max_words_changed", "max_leftover", "copy_works", "min_written_links"):
        verdict = "FALSIFIED"
    elif not ok("readers_valid", "min_readers_overlap"):
        verdict = "INCONCLUSIVE"
    elif not ok("min_needed_links"):
        verdict = "FALSIFIED"
    elif not ok("judges_valid", "judging_complete", "min_planted_rejected"):
        verdict = "INCONCLUSIVE"
    else:
        verdict = "PASS" if ok("min_supported") else "FALSIFIED"

    report = {"n_items": len(records), "primary_score": need["share"], "copy": copy, "needed_links": need, "written_links": written,
              "supported": {"judged": len(links), "share": share(sum(l["judge"] == "yes" for l in links), len(links)),
                            "links_without_a_written_reference": len(can)}}
    return {"schema_version": study["schema_version"], "study_id": study["study_id"], "arms": {arm: report}, "gates": g,
            "derived_metrics": {"needed_links": need["share"], "needed_links_not_written_out": need["not_written_out"]["share"],
                                "missed_most_often": most_often(need["missing"]), "readers_overlap": need["readers"]["overlap"],
                                "written_links": written["share"], "supported": report["supported"]["share"],
                                "planted_wrong_links": len(planted), "planted_wrong_links_not_accepted": rejected,
                                "planted_accepted_by_kind": ", ".join(sorted(l["kind"] for l in planted if l["judge"] == "yes")) or "none",
                                "attempts_discarded": len(raw.get("discarded", [])) + len(readings.get("discarded", [])) + len(judged.get("discarded", [])),
                                "annotated_by": models([x.get("log") for x in records]), "read_by": models([x["log"] for x in readings["readers"]]),
                                "judged_by": models([x["log"] for x in judged["judges"]])},
            "sessions_that_do_not_count": invalid, "verdict": verdict}


def score_study(study_dir: Path) -> dict:
    """score() on the files of a study folder. A step that has not run yet counts as empty."""
    load = lambda *p: json.loads(study_dir.joinpath(*p).read_text(encoding="utf-8"))
    later = lambda name, empty: load("outputs", name) if (study_dir / "outputs" / name).is_file() else empty
    return score(load("study.json"), load("inputs", "answer_key.json"), load("outputs", "raw_results.json"),
                 later("raw_readings.json", {"paragraphs": {}, "readers": []}),
                 later("raw_judgements.json", {"links": [], "planted": [], "judges": []}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Score the study and write outputs/score.json.")
    p.add_argument("--study-dir", type=Path, required=True)
    d = p.parse_args().study_dir.resolve()
    out = d / "outputs" / "score.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(score_study(d), sort_keys=True, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
