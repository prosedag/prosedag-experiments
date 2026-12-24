#!/usr/bin/env python3
"""Run one headless Claude Code session in bubblewrap. All paths and settings are arguments.

Nothing here has a default that study.json also sets: run_study.py passes model, effort, time limit
and tools from there.

The sandbox sees /usr, a few files of /etc, the task folder as /work, the claude binary and,
if --tool is given, a Python environment with prosedag. The home folder is empty. The token
goes to bwrap through a file descriptor, never on a command line. If this script is told to stop, the
sandbox ends with it, and session.json is not written.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

ETC = ["ssl", "ca-certificates", "nsswitch.conf", "hosts", "ld.so.cache", "ld.so.conf",
       "ld.so.conf.d", "alternatives", "localtime", "python3", "python3.12", "mime.types"]


def bwrap_args(a: argparse.Namespace, token: str | None) -> list[str]:
    """The bubblewrap arguments: what the sandbox sees, and its environment."""
    x = ["--unshare-user", "--unshare-pid", "--unshare-ipc", "--unshare-uts", "--hostname", "sandbox", "--die-with-parent",
         "--new-session", "--clearenv", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
         "--ro-bind", "/usr", "/usr", "--tmpfs", "/usr/local", "--dir", "/etc", "--dir", "/run"]
    for link in ("bin", "sbin", "lib", "lib64"):
        x += ["--symlink", f"usr/{link}", f"/{link}"]
    for name in ETC:
        if Path("/etc", name).exists():
            x += ["--ro-bind", f"/etc/{name}", f"/etc/{name}"]
    x += ["--ro-bind", str(Path("/etc/resolv.conf").resolve()), "/etc/resolv.conf"]
    x += ["--ro-bind", str(a.passwd), "/etc/passwd", "--ro-bind", str(a.group), "/etc/group"]
    x += ["--tmpfs", "/agent", "--ro-bind", str(a.claude), "/opt/claude/claude"]
    x += ["--bind", str(a.task), "/work"]
    for fixed in ("graph_config.json", ".claude"):
        if (a.task / fixed).exists():
            x += ["--ro-bind", str(a.task / fixed), f"/work/{fixed}"]
    path = "/usr/bin:/bin"
    if a.tool:
        x += ["--ro-bind", str(a.tool), "/opt/prosedag"]
        path = "/opt/prosedag/bin:" + path
    env = {
        "HOME": "/agent", "USER": "agent", "PATH": path, "LANG": "C.UTF-8", "TERM": "dumb",
        "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
        "CLAUDE_CODE_DISABLE_BUNDLED_SKILLS": "1", "DISABLE_AUTOUPDATER": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    if token:
        env["CLAUDE_CODE_OAUTH_TOKEN"] = token
    for k, v in env.items():
        x += ["--setenv", k, v]
    return x + ["--chdir", "/work"]


def main() -> int:
    """Run the session; write log.jsonl, stderr.txt and session.json to --out. Returns the exit code
    of the session: 124 means that the time limit ended it."""
    p = argparse.ArgumentParser()
    p.add_argument("--claude", type=Path, required=True)
    p.add_argument("--task", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--tool", type=Path)
    p.add_argument("--token-file", type=Path)
    p.add_argument("--prompt-file", type=Path)
    p.add_argument("--model")
    p.add_argument("--effort")
    p.add_argument("--tools", help="names with commas, such as Read,Write")
    p.add_argument("--timeout", type=int, required=True, help="seconds")
    p.add_argument("--shell", help="run this shell command in place of claude")
    a = p.parse_args()
    for s in (signal.SIGTERM, signal.SIGHUP):          # subprocess.run then kills `timeout`, and bwrap dies with it
        signal.signal(s, lambda n, _: sys.exit(128 + n))
    if not a.shell and not (a.model and a.effort and a.tools and a.prompt_file):
        p.error("a session needs --model, --effort, --tools and --prompt-file")
    for bad in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        if bad in os.environ:
            sys.exit(f"{bad} is set")
    a.out.mkdir(parents=True, exist_ok=True)
    a.task, a.claude = a.task.resolve(), a.claude.resolve()
    a.passwd, a.group = a.out / "passwd", a.out / "group"
    a.passwd.write_text(f"agent:x:{os.getuid()}:{os.getgid()}::/agent:/bin/bash\n")
    a.group.write_text(f"agent:x:{os.getgid()}:\n")
    token = a.token_file.read_text().strip() if a.token_file else None

    if a.shell:
        cmd = ["/bin/bash", "-c", a.shell]
    else:
        cmd = ["/opt/claude/claude", "-p", a.prompt_file.read_text().strip(), "--model", a.model,
               "--effort", a.effort, "--output-format", "stream-json", "--verbose",
               "--setting-sources", "project", "--strict-mcp-config",
               "--tools", a.tools, "--allowedTools", a.tools]
    with tempfile.TemporaryFile() as f:
        f.write(b"\0".join(s.encode() for s in bwrap_args(a, token)) + b"\0")
        f.seek(0)
        full = ["timeout", "--kill-after=30", str(a.timeout), "bwrap", "--args", str(f.fileno()), "--", *cmd]
        start = dt.datetime.now(dt.timezone.utc)
        if a.shell:
            return subprocess.run(full, pass_fds=[f.fileno()], stdin=subprocess.DEVNULL).returncode
        with open(a.out / "log.jsonl", "wb") as o, open(a.out / "stderr.txt", "wb") as e:
            code = subprocess.run(full, pass_fds=[f.fileno()], stdin=subprocess.DEVNULL, stdout=o, stderr=e).returncode
    end = dt.datetime.now(dt.timezone.utc)
    (a.out / "session.json").write_text(json.dumps({
        "model": a.model, "effort": a.effort, "timeout_s": a.timeout, "exit": code,
        "start_utc": start.isoformat(timespec="seconds"), "end_utc": end.isoformat(timespec="seconds"),
        "seconds": round((end - start).total_seconds())}, indent=2) + "\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
