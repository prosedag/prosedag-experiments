"""Invented cases for the gates, the verdict, merging and publishing.

Standard library only. Each case changes one thing in a study in which everything is right.
"""
import copy
import json
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(STUDY), str(STUDY / "scripts")]
from judging.merge_judgements import merge  # noqa: E402
from rules.readlog import problems  # noqa: E402
from score_study import score  # noqa: E402
from sessions.publish import publish_log  # noqa: E402

PLAN = json.loads((STUDY / "study.json").read_text(encoding="utf-8"))
MODEL, ARM, J, READ, MARK = PLAN["sessions"]["model"], PLAN["marked_arm"], PLAN["judging"], PLAN["reading"], PLAN["gates"]
# Each paragraph (n) of § 1.1 cites the paragraph (n) of § 1.2, and needs (n) of § 1.3 without naming it.
SIZE = 200
PARS, ENTRIES = {}, []
for sec, at in (("1.1", 0), ("1.2", SIZE), ("1.3", 2 * SIZE)):
    for i in range(1, SIZE + 1):
        PARS[f"a.md|{at + i}"] = {"section": sec, "path": [str(i)], "term": "", "kind": "par", "under": []}
for i in range(1, SIZE + 1):
    ENTRIES.append({"id": str(i), "file": "a.md", "line": i, "start": 0, "target": f"§ 1.2({i})", "limits": False, "depends": True})
KEY = {"paragraphs": PARS, "entries": ENTRIES}
NODES = {f"n{k}": {"at": [f"a.md|{k}"], "holds": [f"a.md|{k}"], "topic": "some words", "type": "Rule"} for k in range(1, 3 * SIZE + 1)}
WRITTEN = [[f"n{i}", f"n{SIZE + i}", "depends_on"] for i in range(1, SIZE + 1)]
UNWRITTEN = [[f"n{i}", f"n{2 * SIZE + i}", "depends_on"] for i in range(1, SIZE + 1)]
N = READ["paragraphs"]


def log(model):
    """The log of a session in which everything went right."""
    return {"exit": 0, "ended": "success", "is_error": False, "refused_edits": 0, "answers_by_model": {model: 5}}


def result(change=None):
    """The score after `change(session, readings, judged)`."""
    words = {f: {"changed": [], "leftover": [], "marks": [], "added_breaks": 0, "exported_by": "tool"} for f in PLAN["documents"]["files"]}
    s = {"id": "1", "nodes": copy.deepcopy(NODES), "edges": WRITTEN + UNWRITTEN, "refs": [], "builds": True, "repairs": [], "dangling": [],
         "check": {"exit": 0}, "files_missing": [], "words": words, "log": log(MODEL), "config_untouched": True}
    both = {f"R{i}": [{"place": f"§ 1.{x}({i})", "how": "needs", "why": ""} for x in (2, 3)] for i in range(1, N + 1)}
    r = {"paragraphs": {f"R{i}": {"file": "a.md", "line": i, "address": f"§ 1.1({i})"} for i in range(1, N + 1)},
         "readers": [{"log": log(READ["model"]), "answers": copy.deepcopy(both)} for _ in range(READ["readers"])], "discarded": []}
    j = {"links": [{"arm": ARM, "session": "1", "link": e, "judge": "yes"} for e in UNWRITTEN[:J["links"]]],
         "planted": [{"judge": "no", "kind": "far"} for _ in range(J["planted_wrong_links"])],
         "judges": [{"log": log(J["model"])} for _ in range(J["batches"])], "discarded": []}
    if change:
        change(s, r, j)
    return score(PLAN, KEY, {"arms": {ARM: [s] if s else []}, "discarded": []}, r, j)


def expect(verdict, gate, change=None):
    """This verdict, and only this gate fails (None: no gate). Returns the score."""
    got = result(change)
    failed = [g for g, ok in got["gates"].items() if not ok]
    assert (got["verdict"], failed) == (verdict, [gate + "_pass"] if gate else []), (got["verdict"], failed)
    return got


def answers(links, n, answer):
    """Set the judge's answer on the first n of these links."""
    for l in links[:n]:
        l["judge"] = answer


needs = lambda got: got["arms"][ARM]["needed_links"]
right = expect("PASS", None)
assert needs(right)["written_out"]["entries"] == needs(right)["not_written_out"]["entries"] == N
assert needs(right)["readers"]["of_these_both_name"] == N and right["derived_metrics"]["missed_most_often"] == "none"
# the session
expect("INCONCLUSIVE", "session_valid", lambda s, r, j: s.update(config_untouched=False))
expect("INCONCLUSIVE", "session_valid", lambda s, r, j: s["log"].update(answers_by_model={MODEL: 5, "another-model": 1}))
expect("INCONCLUSIVE", "session_valid", lambda s, r, j: s["log"].update(refused_edits=1))
expect("INCONCLUSIVE", "session_valid", lambda s, r, j: s["log"].update(ended="error_during_execution"))
assert result(lambda s, r, j: s.clear())["verdict"] == "INCONCLUSIVE"
expect("PASS", None, lambda s, r, j: s["log"].update(exit=124, ended=None))                 # the time limit counts as it is
assert problems({"id": "1"}, MODEL) == ["no log"]
assert problems({"log": log(MODEL) | {"answers_by_model": {MODEL: 5, "<synthetic>": 1}}, "config_untouched": True}, MODEL) == []
# words and leftover; a file that was never compared is not a clean one
F = PLAN["documents"]["files"][0]
expect("FALSIFIED", "max_words_changed", lambda s, r, j: s["words"][F]["changed"].append({"was": "shall", "now": "may"}))
expect("FALSIFIED", "max_words_changed", lambda s, r, j: s["words"].pop(F))
expect("FALSIFIED", "max_leftover", lambda s, r, j: s["words"][F]["leftover"].append("[-> @rule:x"))
for broken in ({"builds": False}, {"repairs": ["a.md: number 2"]}, {"dangling": [["n1", "x", "depends_on"]]}, {"check": {"exit": 1}}):
    expect("FALSIFIED", "copy_works", lambda s, r, j: s.update(broken))
# written links, without touching what the readers ask for
spare = SIZE - round(MARK["min_written_links"] * SIZE)
expect("PASS", None, lambda s, r, j: s.update(edges=WRITTEN[:SIZE - spare] + UNWRITTEN))
expect("FALSIFIED", "min_written_links", lambda s, r, j: s.update(edges=WRITTEN[:SIZE - spare - 1] + UNWRITTEN))
# needed links: written ones alone are not enough
most = 2 * N - round(MARK["min_needed_links"] * 2 * N)
drop = lambda n: lambda s, r, j: (s.update(edges=WRITTEN + UNWRITTEN[n:]), j.update(links=[
    {"arm": ARM, "session": "1", "link": e, "judge": "yes"} for e in UNWRITTEN[n:][:J["links"]]]))
expect("PASS", None, drop(most))
missed = expect("FALSIFIED", "min_needed_links", drop(most + 1))
assert needs(missed)["written_out"]["share"] == 1 and needs(missed)["missing"][0] == ["§ 1.1(1)", "§ 1.3(1)", "nodes at both places, no link"]
through = lambda s, r, j: (drop(1)(s, r, j), s["edges"].append(["n201", "n401", "depends_on"]))           # 1 -> 201 -> 401
assert needs(result(through))["why_missing"] == {"linked only through one other node": 1}
# the readers
expect("INCONCLUSIVE", "readers_valid", lambda s, r, j: r["readers"][1]["log"].update(answers_by_model={MODEL: 5}))
expect("INCONCLUSIVE", "readers_valid", lambda s, r, j: r["readers"][0]["answers"]["R1"][0].update(how="maybe"))
other = lambda n: lambda s, r, j: [r["readers"][1]["answers"].update({f"R{i}": [{"place": f"§ 1.3({100 + i})", "how": "needs", "why": ""}]})
                                   for i in range(1, n + 1)]
few = next(n for n in range(N) if Fraction(2 * (N - n), 2 * (N - n) + 3 * n) < Fraction(str(MARK["min_readers_overlap"])))
expect("PASS", None, other(few - 1))
expect("INCONCLUSIVE", "min_readers_overlap", other(few))
# the judge
expect("INCONCLUSIVE", "judges_valid", lambda s, r, j: j["judges"][0]["log"].update(answers_by_model={MODEL: 5}))
expect("INCONCLUSIVE", "judges_valid", lambda s, r, j: j["judges"].pop())
expect("INCONCLUSIVE", "judging_complete", lambda s, r, j: j["links"].pop())
expect("INCONCLUSIVE", "judging_complete", lambda s, r, j: j["links"][-1].update(link=j["links"][-2]["link"]))
expect("INCONCLUSIVE", "judging_complete", lambda s, r, j: j["links"][-1].update(link=WRITTEN[0]))
extra = J["planted_wrong_links"] - MARK["min_planted_rejected"]
expect("PASS", None, lambda s, r, j: answers(j["planted"], extra, "yes"))
expect("INCONCLUSIVE", "min_planted_rejected", lambda s, r, j: answers(j["planted"], extra + 1, "yes"))
wrong = J["links"] - round(MARK["min_supported"] * J["links"])
expect("PASS", None, lambda s, r, j: answers(j["links"], wrong, "unclear"))
expect("FALSIFIED", "min_supported", lambda s, r, j: answers(j["links"], wrong + 1, "unclear"))      # unclear counts as no
# steps that have not run yet
nothing = score(PLAN, KEY, {"arms": {ARM: []}}, {"paragraphs": {}, "readers": []}, {"links": [], "planted": [], "judges": []})
assert nothing["verdict"] == "INCONCLUSIVE"

# merging
SECRET = [{"id": f"L00{i}", "arm": ARM, "session": "1", "link": ["a", "b", "depends_on"], "planted": "far" if i == 3 else ""} for i in (1, 2, 3)]
YES = {"answer": "yes", "reason": "r"}
m = merge(SECRET, [{"L001": YES}, {"L002": YES, "L003": {"answer": "no"}}])
assert [l["id"] for l in m["links"]] == ["L001", "L002"] and m["planted"][0]["judge"] == "no"
for bad, say in (([{"L001": YES, "L002": YES}], "L003"), ([{"L001": YES, "L002": YES, "L003": {"answer": "maybe"}}], "L003"),
                 ([{"L001": YES, "L002": YES, "L003": YES}, {"L001": YES}], "two batches")):
    try:
        merge(SECRET, bad)
    except ValueError as e:
        assert say in str(e), e
    else:
        raise AssertionError("a bad answer went through")

# the runs in STUDY.md are those of study.json
runs = {row.split("|")[1].strip(): int(row.split("|")[2]) for row in (STUDY / "STUDY.md").read_text(encoding="utf-8").split("\n")
        if row.startswith("| ") and row.split("|")[2].strip().isdigit()}
S = PLAN["sessions"]
assert list(runs.values()) == [S["repeats"], READ["readers"], J["batches"], S["max_attempts"], S["timeout_seconds"] // 60, READ["paragraphs"], J["links"],
                               J["planted_wrong_links"], J["near_misses_among_planted"]], runs
assert S["max_attempts"] == READ["max_attempts"] == J["max_attempts"]

# publishing a log: no line on the subscription, and nothing at all if there is a token
with tempfile.TemporaryDirectory() as tmp:
    log, to = Path(tmp, "log.jsonl"), Path(tmp, "out", "log.jsonl")
    log.write_text('{"type": "assistant"}\n{"type": "rate_limit_event"}\nnot json\n')
    publish_log(log, to, "the-token")
    assert to.read_text() == '{"type": "assistant"}\nnot json\n'
    to.unlink()
    for secret in ("the-token", "sk-ant-abc"):
        log.write_text(json.dumps({"type": "user", "content": secret}) + "\n")
        try:
            publish_log(log, to, "the-token")
        except ValueError:
            assert not to.exists()
        else:
            raise AssertionError("a token went through")
print("ok")
