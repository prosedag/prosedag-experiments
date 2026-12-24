"""Read the log of a session, and say whether the session followed the plan. Standard library only."""
from __future__ import annotations

import collections
import json
import re
from pathlib import Path

TIME_LIMIT = 124        # exit code of `timeout`
EDITS = ("Edit", "Write")


def summary(path: Path) -> dict:
    """What log.jsonl says: models, tokens, refusals, commands, fetched addresses. Broken lines are skipped."""
    ev = []
    for l in open(path, encoding="utf-8", errors="replace"):
        try:
            ev.append(json.loads(l))
        except ValueError:
            pass
    init = next((e for e in ev if e.get("type") == "system" and e.get("subtype") == "init"), {})
    res = next((e for e in reversed(ev) if e.get("type") == "result"), {})
    models, tools, cmds = collections.Counter(), collections.Counter(), []
    seen = set()
    for e in ev:
        if e.get("type") != "assistant":
            continue
        m = e["message"]
        if m.get("id") not in seen:
            seen.add(m.get("id"))
            models[m.get("model")] += 1
        for c in m.get("content", []):
            if c.get("type") == "tool_use":
                tools[c["name"]] += 1
                if c["name"] == "Bash":
                    cmds.append(c["input"].get("command", ""))
    return {"init": init, "result": res, "answers_by_model": dict(models), "tool_calls": dict(tools),
            "urls": sorted({u for c in cmds for u in re.findall(r"https?://[^\s\"')]+", c)}),
            "network_commands": [c for c in cmds if re.search(r"\b(curl|wget|git clone|pip3? install|uv pip|npm|urllib|requests)\b", c)],
            "prosedag_calls": sum(len(re.findall(r"(?:^|[\s;&|(])prosedag\s", c)) for c in cmds)}


def log_record(out: Path) -> dict:
    """The `log` part of a session's record in raw_results.json, from log.jsonl and session.json."""
    s = summary(out / "log.jsonl")
    res, denied = s["result"], s["result"].get("permission_denials") or []
    return {**json.loads((out / "session.json").read_text(encoding="utf-8")),
            "tokens": {k: sum(m.get(k, 0) for m in (res.get("modelUsage") or {}).values())
                       for k in ("inputTokens", "outputTokens", "thinkingTokens", "cacheReadInputTokens", "cacheCreationInputTokens")},
            "version": s["init"].get("claude_code_version"), "turns": res.get("num_turns"),
            "list_price_usd": round(res.get("total_cost_usd") or 0, 2),
            "ended": res.get("subtype"), "is_error": bool(res.get("is_error")), "refused": len(denied),
            "refused_edits": sum(d.get("tool_name") in EDITS for d in denied),
            **{k: s[k] for k in ("answers_by_model", "tool_calls", "prosedag_calls", "urls", "network_commands")}}


def log_problems(log: dict | None, model: str) -> list[str]:
    """Why a session of an annotating agent or of the judge does not count, by its log; [] if it counts.

    It does not count if it crashed or was cut off (by a usage limit, for example), if an edit was
    refused, or if another model answered. A session that reached the time limit counts as it is. A
    bad result is never a reason. The client writes its own notices as model "<synthetic>"; these
    are not answers of another model.
    """
    if not log:
        return ["no log"]
    out = []
    if log.get("exit") != TIME_LIMIT and (log.get("exit") != 0 or log.get("ended") != "success" or log.get("is_error")):
        out.append(f"crashed or cut off (exit {log.get('exit')}, ended {log.get('ended')})")
    if log.get("refused_edits"):
        out.append(f"{log['refused_edits']} edits refused")
    others = sorted(m for m in log.get("answers_by_model", {}) if m not in (model, "<synthetic>"))
    if others:
        out.append("answers from " + ", ".join(map(str, others)))
    if model not in log.get("answers_by_model", {}):
        out.append(f"no answer from {model}")
    return out


def problems(session: dict, model: str) -> list[str]:
    """`log_problems` for a session's record in raw_results.json, and whether the graph config it
    worked with is still the given one."""
    out = log_problems(session.get("log"), model)
    if session.get("log") and session.get("config_untouched") is not True:
        out.append("the graph config was changed")
    return out
