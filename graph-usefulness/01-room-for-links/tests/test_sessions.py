"""What can go wrong around a session: attempts that fail, logs with a token, and a sandbox that shows too much."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from invented import STUDY
import run_study as R
from sessions.publish import publish_log

tmp = tempfile.TemporaryDirectory()
T = Path(tmp.name)
MODEL = R.PLAN["model"]
STAND_IN = """
import json, sys
from pathlib import Path
d, bad, model = Path(sys.argv[1]), sys.argv[2] == "1", sys.argv[3]
(d / "out").mkdir(parents=True)
lines = [] if bad else [{"type": "assistant", "message": {"id": "1", "model": model, "content": []}}]
lines += [{"type": "rate_limit_event"}, {"type": "result", "subtype": "error" if bad else "success", "is_error": bad}]
(d / "out" / "log.jsonl").write_text("\\n".join(map(json.dumps, lines)))
(d / "out" / "session.json").write_text(json.dumps({"exit": int(bad)}))
"""
started, fails = [], set()


def start(a, name, d):
    """Stands in for run_study.start: a reader that names nothing, or one that fails at once."""
    started.append(str(d.relative_to(a.work)))
    (d / "task").mkdir(parents=True)
    ids = R.draw(R.Source(DATA[name]), R.STUDY["drawing"], name, name.startswith("kub"))
    (d / "task" / "answers.json").write_text(json.dumps({i: [] for i in ids}))
    return subprocess.Popen([sys.executable, "-c", STAND_IN, str(d), "1" if d.parent.parent.name + "/" + d.parent.name in fails else "0", MODEL])


DATA = R.read_json(R.SOURCE)
R.start, R.check_frozen, R.check_version = start, lambda: None, lambda a: None
R.STUDY_DIR = T / "study"                                                                # nothing goes to the real outputs/
(T / "token").write_text("secret-word")
a = argparse.Namespace(work=T / "work", token_file=T / "token", again=None)


def step(again=None) -> bool:
    """Does the step `read` come to its end?"""
    a.again = again
    try:
        R.step_read(a)
        return True
    except SystemExit:
        return False


fails.add("common-paper/2")
assert not step() and len(started) == 4 and not (R.STUDY_DIR / "outputs").exists()
assert not step() and len(started) == 4                                                  # a failed reader is not repeated unless it is named
assert not step("common-paper/1") and len(started) == 4                                  # and one that counts is never repeated
fails.clear()
assert step("common-paper/2") and started[4:] == ["reading/common-paper/2/attempt_2"]
raw = json.loads((R.STUDY_DIR / "outputs" / "raw_readings.json").read_text())
assert [x["attempt"] for x in raw["common-paper"]["readers"]] == [1, 2] and [x["attempt"] for x in raw["common-paper"]["discarded"]] == [1]
assert step() and len(started) == 5
logs = list((R.STUDY_DIR / "outputs" / "logs").iterdir())
assert len(logs) == 5 and all("rate_limit_event" not in f.read_text() for f in logs)

# a log with a token is not copied
for text in ("x sk-ant-abc", "my secret-word"):
    (T / "log").write_text(text)
    try:
        publish_log(T / "log", T / "copy", "secret-word")
        raise SystemExit("a token was copied")
    except ValueError:
        assert not (T / "copy").exists()

# the shell test of the sandbox can fail: it sees /usr, and it does not see this folder
run = lambda shell: subprocess.run([sys.executable, STUDY / "scripts" / "sessions" / "run_session.py", "--claude", "/bin/true", "--task", T, "--out", T / "o",
                                    "--timeout", "30", "--shell", shell], capture_output=True).returncode
assert run("[ ! -e /usr ]") != 0 and run(f"[ ! -e '{STUDY}' ]") == 0 and run(f"cat '{STUDY}/study.json'") != 0
print("ok sessions")
