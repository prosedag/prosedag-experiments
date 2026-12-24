"""What can go wrong around a session: how agents write headers, what they leave behind, and clients that fail.

Needs the Python that holds prosedag, because collect.py does. Starts no sandbox and no client.
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(STUDY), str(STUDY / "scripts")]
import run_study as R  # noqa: E402
from rules.words import words  # noqa: E402
from sessions.collect import collect  # noqa: E402
from sessions.prepare import complete  # noqa: E402
from sessions.publish import plain_copy  # noqa: E402

CONFIG = STUDY / "inputs" / "graph_config.json"
TEXT = "# Subpart A\n\n## § 1.1 Scope.\n\n(a) You shall tell the owner.\n\n(b) Tell them as paragraph (a) of this section says.\n"
tmp = tempfile.TemporaryDirectory()
T = Path(tmp.name)
(T / "source").mkdir()
(T / "source" / "a.md").write_text(TEXT, encoding="utf-8")


def copy(name: str, data: str | bytes) -> dict:
    """The record of an annotated copy with this one file."""
    docs = T / name / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "a.md").write_bytes(data if isinstance(data, bytes) else data.encode())
    return collect(T / "source", docs, CONFIG)


def annotated(gap: str, second: str = "Way") -> str:
    """TEXT with a node on (a) and one on (b), and `gap` between each header and its paragraph."""
    return (TEXT.replace("(a) You", f"**Rule (Duty) [@D]:**{gap}(a) You")
            .replace("(b) Tell", f"**Rule ({second}) [@W]:**{gap}(b) Tell").replace("section says.", "section says. [-> @D (depends_on)]"))


# a header may stand on the line of its paragraph, on the line before, or before a blank line
for form, gap in enumerate((" ", "\n", "\n\n")):
    r = copy(f"form{form}", annotated(gap))
    assert r["builds"] and r["check"]["exit"] == 0, r
    assert sorted(n["at"] for n in r["nodes"].values()) == [["a.md|5"], ["a.md|7"]], (gap, r["nodes"])
    assert len(r["edges"]) == 1 and not r["words"]["a.md"]["changed"] and not r["words"]["a.md"]["leftover"], r
# an ID that exists twice: the copy does not build, and the repaired one is still measured
r = copy("twice", annotated(" ", "Duty"))
assert not r["builds"] and r["check"]["exit"] and len(r["nodes"]) == 2, r
# a script of the agent that has the name of a module is not imported
(T / "script").mkdir()
for name in ("prosedag.py", "copy.py", "json.py"):
    (T / "script" / name).write_text("raise SystemExit('imported a script of the agent')\n")
assert copy("script", annotated(" "))["check"]["exit"] == 0
# a byte that is not UTF-8, and a missing file, are findings and no crash
assert copy("bytes", annotated(" ").encode().replace(b"owner", b"own\xe9r"))["words"]["a.md"]["changed"]
(T / "empty").mkdir()
assert collect(T / "source", T / "empty", CONFIG)["files_missing"] == ["a.md"]

# only Markdown signs may differ; words are not joined, and no hyphen or ">" is lost
SAME = [("You may not", "**You** may _not_"), ("Tell them", "- Tell them"), ("Tell them", "> Tell them"), ("§ 1.1(a)", "§ 1.1\\(a\\)")]
OTHER = [("You may not", "You maynot"), ("1-5 days", "15 days"), ("x > 5", "x 5"), ("a non-profit", "a nonprofit"), ("a * * * b", "a b")]
for pairs, changed in ((SAME, False), (OTHER, True)):
    for was, now in pairs:
        w = words(f"One. {was} two.\n\n{was} three.", f"One. {was} two.\n\n{now} three.")[0]
        assert bool(w["changed"]) == changed and bool(w["marks"]) != changed, (was, now, w)

# links in the agent's folder are neither followed nor copied
(T / "host.txt").write_text("private")
(T / "left" / "sub").mkdir(parents=True)
(T / "left" / "a.md").write_text("x")
(T / "left" / "to_host.md").symlink_to(T / "host.txt")
(T / "left" / "broken.md").symlink_to(T / "nothing")
(T / "left" / "folder").symlink_to(T / "source")
(T / "left" / "sub" / "b.md").write_text("y")
plain_copy(T / "left", T / "plain")
assert sorted(str(f.relative_to(T / "plain")) for f in T.joinpath("plain").rglob("*") if f.is_file()) == ["a.md", "sub/b.md"]
(T / "whole").symlink_to(T / "source")
plain_copy(T / "whole", T / "plain")
assert not list(T.joinpath("plain").iterdir())

# a folder has its name only when it is complete
try:
    with complete(T / "made") as new:
        (new / "x").write_text("half")
        raise RuntimeError
except RuntimeError:
    pass
assert not (T / "made").exists()

# the judge's answers count only if each is yes, no or unclear
part, f = [{"id": "L1"}, {"id": "L2"}], T / "answers.json"
good = {"L1": {"answer": "yes"}, "L2": {"answer": "unclear"}}
for data, ok in ((good, True), (good | {"L2": {"answer": "Yes"}}, False), (good | {"L2": "yes"}, False), ({"L1": good["L1"]}, False),
                 (good | {"L3": {"answer": "no"}}, False), (["L1", "L2"], False)):
    f.write_text(json.dumps(data))
    assert R.answered(f, part) == ok, data

# a client that fails uses up one attempt for each call of the step, not all of them at once
MODEL, started, fails = R.STUDY["sessions"]["model"], [], []


def client(a, task, out, plan, prompt, tool):
    """Stands in for run_study.sandbox: writes the log of a client that works, or that fails at once."""
    started.append(out)
    out.mkdir(parents=True)
    bad = fails.pop(0)
    lines = [] if bad else [{"type": "assistant", "message": {"id": "1", "model": MODEL, "content": []}}]
    lines.append({"type": "result", "subtype": "error" if bad else "success", "is_error": bad})
    (out / "log.jsonl").write_text("\n".join(map(json.dumps, lines)))
    (out / "session.json").write_text(json.dumps({"exit": int(bad)}))


def make_task(study, study_dir, datasets, prosedag, to):
    """Stands in for prepare.make_task."""
    (to / "docs").mkdir(parents=True)


def session(sid: str):
    """agent_session, or None if it stopped the step."""
    try:
        return R.agent_session(a, T / "source", sid)
    except SystemExit:
        return None


R.sandbox, R.make_task, R.collect = client, make_task, lambda *x: {"config_untouched": True}
a = argparse.Namespace(work=T / "work", tool=None, datasets=None, prosedag=None)
fails[:] = [True, False]
assert session("1") is None and len(started) == 1
record, discarded, _ = session("1")
assert len(started) == 2 and record["log"]["exit"] == 0 and [x["attempt"] for x in discarded] == [1]
assert session("1")[0] == record and len(started) == 2                      # an attempt that counts is never run again
fails[:] = [True, True]
assert session("2") is None and session("2") is None and len(started) == 4
assert session("2")[0]["log"]["exit"] == 1 and len(started) == 4            # both are used up: the scorer sees the last one
print("ok")
