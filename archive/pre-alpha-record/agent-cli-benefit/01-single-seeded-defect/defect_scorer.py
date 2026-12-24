"""Score agents' defect reports against the answer keys. No AI judge: same input, same output.

A report is a JSON list of entries: {class, files, nodes, lines, witness, explanation}. The
witness is the evidence for a defect, for example every node of a cycle.

Two rules decide whether an entry finds a seeded defect. Both need a fitting class
(`FITTING_CLASSES`) and an entry that names at most 12 nodes and 12 lines.

- "find": the entry names a node of the defect, or a line within 2 lines of it.
- "change": the agent has seen the edit, so the entry must name the consequence of the edit.
  Repeating what the diff shows earns nothing.

With several defects in one document, an entry counts for one defect at most. An entry that
finds nothing is false, unless it names a node that lost its support because of the seeded
disconnected node (`consequence_nodes` in the answer key).
"""
import json
import math
import re
from pathlib import Path

REPORT_CLASSES = ("cycle", "missing_reference", "disconnected_node", "missing_support", "other")
CYCLE, DANGLING, CROSS_FILE = "cycle", "dangling-citation", "broken-cross-file-citation"
DISCONNECTED, REMOVED = "disconnected-node", "removed-premise"
CHECKABLE = (CYCLE, DANGLING, CROSS_FILE, DISCONNECTED)  # the defects that the CLI can detect
FITTING_CLASSES = {
    CYCLE: ("cycle",), DANGLING: ("missing_reference", "missing_support"),
    CROSS_FILE: ("missing_reference", "missing_support"), DISCONNECTED: ("disconnected_node",),
    REMOVED: ("missing_support", "missing_reference"), "clean": (), "harmless-edit": ()}
MAX_NAMED = 12
LINE_TOLERANCE = 2
SCORED_STATUSES = ("completed", "budget_exceeded")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


# -- statistics --------------------------------------------------------------


def share(k: int, n: int):
    return round(k / n, 4) if n else None


def mcnemar_exact(b: int, c: int) -> float:
    """Exact two-sided McNemar p value from the two counts of discordant pairs."""
    n = b + c
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2**n) if n else 1.0


def compare(baseline: dict, treatment: dict) -> dict:
    """Compare two {item: found} tables on the items that both have."""
    common = sorted(set(baseline) & set(treatment))
    base_only = sum(baseline[i] and not treatment[i] for i in common)
    treat_only = sum(treatment[i] and not baseline[i] for i in common)
    return {"pairs": len(common), "baseline_only": base_only, "treatment_only": treat_only,
            "margin": round((treat_only - base_only) / len(common), 4),
            "mcnemar_p": round(mcnemar_exact(base_only, treat_only), 4)}


# -- names -------------------------------------------------------------------

_ARROW = re.compile(r"^\s*(?:->|\u2192)\s*(\S+)(?:\s+\(\s*[A-Za-z_]+\s*\))?\s*$")
_RELATION = re.compile(r"\s+\(\s*[A-Za-z_]+\s*\)\s*$")


def clean_name(raw: str) -> str:
    """A node name without quotes, brackets, arrow, relation and file part, with a leading `@`."""
    s = raw.strip().strip("`[] \t")
    m = _ARROW.match(s)
    if m:
        s = m.group(1)
    s = _RELATION.sub("", s).strip("`[] \t").rsplit("#", 1)[-1].strip("`[] \t")
    if s and not s.startswith("@"):
        s = "@" + s
    return s if s != "@" else ""


class Names:
    """Resolve node names of one document, by ID or alias."""

    def __init__(self, doc: dict, key: dict) -> None:
        self.ids = {n.lower(): n for n in sorted(doc["nodes"])}
        self.aliases: dict = {}
        for n in sorted(doc["nodes"]):
            for alias in doc["nodes"][n].get("aliases", []):
                self.aliases.setdefault(str(alias).lower(), n)
        self.edges = {(e[0].lower(), e[1].lower()) for e in doc["edges"]}
        self.nesting = {(e[0].lower(), e[1].lower()) for e in doc["containment_edges"]}
        # A broken cross-file citation can come from renaming a node: its new ID resolves too.
        for part in [key, *key.get("defects", [])]:
            defect = part.get("defect") or part["key"]["defect"]
            witness = part.get("witness") or {}
            if defect == CROSS_FILE and witness.get("intended_base_id") and witness.get("intended_id"):
                self.ids.setdefault(witness["intended_id"].lower(), witness["intended_id"])

    def resolve(self, raw: str) -> str:
        """The full ID in lower case, or the cleaned name if nothing matches."""
        name = clean_name(raw).lower()
        return (self.ids.get(name) or self.aliases.get(name) or name).lower()


# -- reading a report --------------------------------------------------------


class Entry:
    def __init__(self, raw: dict, names: Names, files: list) -> None:
        cls = raw.get("class")
        cls = cls.strip().lower() if isinstance(cls, str) else ""
        self.cls = cls if cls in REPORT_CLASSES else "other"
        self.nodes = list(dict.fromkeys(n for n in map(names.resolve, _strings(raw.get("nodes"))) if n))
        named = [f for f in (_file(x, files) for x in _strings(raw.get("files"))) if f]
        only = named[0] if len(named) == 1 else (files[0] if len(files) == 1 else None)
        lines = []
        for item in raw.get("lines") if isinstance(raw.get("lines"), list) else []:
            if _is_int(item) and only is not None:
                lines.append((only, item))
            elif isinstance(item, dict) and _is_int(item.get("line")) and isinstance(item.get("file"), str):
                lines.append((_file(item["file"], files) or "?" + item["file"], item["line"]))
        self.lines = list(dict.fromkeys(lines))
        self.witness = raw["witness"] if isinstance(raw.get("witness"), dict) else {}
        self.too_broad = len(self.nodes) > MAX_NAMED or len(self.lines) > MAX_NAMED


def _is_int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _strings(value) -> list:
    return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []


def _file(raw: str, files: list):
    path = raw.strip().strip("`").replace("\\", "/")
    while path.startswith("./"):
        path = path[2:]
    fits = [f for f in files if path == f or path.endswith("/" + f)]
    return max(fits, key=len) if fits else None


def read_report(text) -> list:
    """The raw entries. A missing or unreadable report has none."""
    try:
        data = json.loads(text) if text is not None else []
    except json.JSONDecodeError:
        return []
    if isinstance(data, dict) and len(data) == 1:
        data = data.get("defects", data.get("findings"))
    return data if isinstance(data, list) else []


def read_entries(text, names: Names, key: dict) -> list:
    files = sorted(f for f in key["variant_files"] if f.endswith(".md"))
    return [Entry(raw, names, files) for raw in read_report(text) if isinstance(raw, dict)]


# -- does an entry find a defect? --------------------------------------------


def _names_any(e: Entry, wanted: list, names: Names, witness_keys: tuple = ()) -> bool:
    found = set(e.nodes) | {names.resolve(e.witness[k]) for k in witness_keys if isinstance(e.witness.get(k), str)}
    return bool(found & {w.lower() for w in wanted})


def _edited_lines(key: dict) -> set:
    """The lines that the edit wrote. For a deletion, the two lines around the gap."""
    out = set()
    for ed in key["edits"]:
        first, last = ed["variant_lines"]
        out |= {(ed["file"], n) for n in (range(first, last + 1) if last >= first else (first - 1, first))}
    return out


def _near_dangling(e: Entry, key: dict) -> bool:
    """The entry points at a citation that now dangles, outside the edited lines."""
    edited = _edited_lines(key)
    sites = [(s["file"], s["line"]) for s in key["sites"] if s["role"] == "dangling_citation"]
    return any(f == file and abs(n - line) <= LINE_TOLERANCE for f, n in sites if (f, n) not in edited
               for file, line in e.lines if (file, line) not in edited)


def finds(e: Entry, key: dict, names: Names, rule: str) -> bool:
    defect, witness = key["key"]["defect"], key["witness"]
    if e.cls not in FITTING_CLASSES[defect] or e.too_broad:
        return False
    if rule == "find":
        return _names_any(e, key["nodes"], names) or any(
            s["file"] == file and abs(s["line"] - line) <= LINE_TOLERANCE for file, line in e.lines for s in key["sites"])
    target = e.witness.get("missing_target")
    if defect == CYCLE:
        return valid_cycle(e, key, names)
    if defect == DANGLING:
        return _names_any(e, key["nodes"][1:], names) or _near_dangling(e, key)
    if defect == CROSS_FILE:
        if key["detail"].get("kind") == "token":
            return isinstance(target, str) and clean_name(target).lower() == clean_name(witness["broken_token"]).lower() != ""
        nodes, renamed = [n.lower() for n in key["nodes"]], witness["intended_id"].lower()
        citing = nodes[:nodes.index(renamed)] if renamed in nodes else []
        return _names_any(e, citing, names) or _near_dangling(e, key)
    if defect == DISCONNECTED:
        return _names_any(e, [witness["node"]], names, ("node",))
    return _names_any(e, key["nodes"][1:], names) or (
        isinstance(target, str) and names.resolve(target) == witness["removed_node"].lower())


# -- is the evidence valid? --------------------------------------------------


def valid_cycle(e: Entry, key: dict, names: Names) -> bool:
    """The witness is a real cycle of the edited graph and uses the seeded edge."""
    pairs, path = e.witness.get("edges"), e.witness.get("cycle")
    if isinstance(pairs, list) and pairs:
        if not all(isinstance(p, list) and len(p) >= 2 and isinstance(p[0], str) and isinstance(p[1], str) for p in pairs):
            return False
        edges = [(names.resolve(p[0]), names.resolve(p[1])) for p in pairs]
    elif isinstance(path, list) and path and all(isinstance(n, str) for n in path):
        nodes = [names.resolve(n) for n in path]
        if len(nodes) > 1 and nodes[0] == nodes[-1]:
            nodes.pop()
        edges = list(zip(nodes, nodes[1:] + nodes[:1]))
    else:
        return False
    seeded = tuple(names.resolve(n) for n in key["witness"]["edges"][0][:2])
    on_cycle = {n.lower() for n in key["expected"]["cycle_nodes"]}
    return (len(edges) >= 2 and all(a[1] == b[0] for a, b in zip(edges, edges[1:] + edges[:1]))
            and all(n in on_cycle for edge in edges for n in edge)
            and seeded in edges and all(edge in names.edges | {seeded} for edge in edges))


def valid_witness(e: Entry, key: dict, names: Names) -> bool:
    defect, witness = key["key"]["defect"], key["witness"]
    if defect == CYCLE:
        return valid_cycle(e, key, names)
    if defect == DISCONNECTED:
        node = e.witness.get("node")
        return isinstance(node, str) and names.resolve(node) == witness["node"].lower()
    targets = [d["target"] for d in key["expected"]["dangling_edges"] + key["expected"]["dangling_refs"]]
    if defect == DANGLING:
        targets += [witness["removed_id"], *witness["targets_as_cited"]]
    elif defect == CROSS_FILE:
        targets.append(witness["broken_token"])
    target = e.witness.get("missing_target")
    if isinstance(target, str) and clean_name(target) and clean_name(target).lower() in {clean_name(t).lower() for t in targets}:
        return True
    return defect == REMOVED and _names_any_witness(e, witness["removed_node"], names)


def _names_any_witness(e: Entry, node: str, names: Names) -> bool:
    return any(isinstance(e.witness.get(k), str) and names.resolve(e.witness[k]) == node.lower() for k in ("missing_target", "node"))


# -- one session -------------------------------------------------------------


def seeded_defects(key: dict) -> list:
    """One answer key per seeded defect. The edits stay those of the whole document."""
    if "defects" in key:
        return [{**key, **d, "key": {**key["key"], "defect": d["defect"]}} for d in key["defects"]]
    return [key] if key["key"]["defect"] in (*CHECKABLE, REMOVED) else []


def assign(fits: list, n_entries: int) -> dict:
    """{entry: defect}. As many defects as possible get an entry of their own; every entry
    left over that fits a defect goes to the first one it fits."""
    owner: dict = {}

    def place(j: int, seen: set) -> bool:
        for want_free in (True, False):
            for i in range(n_entries):
                if fits[j][i] and i not in seen and (i not in owner) == want_free:
                    seen.add(i)
                    if i not in owner or place(owner[i], seen):
                        owner[i] = j
                        return True
        return False

    for j in range(len(fits)):
        place(j, set())
    for i in range(n_entries):
        for j in range(len(fits)):
            if i not in owner and fits[j][i]:
                owner[i] = j
    return owner


def through_nesting(key: dict, names: Names) -> bool:
    """The seeded cycle uses an edge that comes from nesting, not from a citation."""
    return any((e[0].lower(), e[1].lower()) in names.nesting for e in key["witness"]["edges"])


def score_report(text, key: dict, names: Names, rule: str) -> dict:
    entries, keys = read_entries(text, names, key), seeded_defects(key)
    owner = assign([[finds(e, k, names, rule) for e in entries] for k in keys], len(entries))
    defects = []
    for j, k in enumerate(keys):
        mine = [entries[i] for i in sorted(owner) if owner[i] == j]
        row = {"defect": k["key"]["defect"], "found": bool(mine), "valid_witness": any(valid_witness(e, k, names) for e in mine)}
        if row["defect"] == CYCLE:
            row["through_nesting"] = through_nesting(k, names)
        defects.append(row)
    lost_support = [n for d in key.get("defects", []) for n in d.get("consequence_nodes", [])]
    false = [e for i, e in enumerate(entries) if i not in owner and not (
        e.cls in ("missing_support", "other") and not e.too_broad and _names_any(e, lost_support, names, ("node", "missing_target")))]
    return {"entries": len(entries), "defects": defects, "false_entries": len(false),
            "false_structural_entries": sum(e.cls != "other" for e in false)}


# -- all sessions ------------------------------------------------------------


def final_sessions(records: list) -> list:
    """One record per planned session: the last scored attempt, or the last attempt if none was
    scored. A `reaudit` line replaces only the audit result of the attempt before it."""
    chosen: dict = {}
    for rec in sorted(records, key=lambda r: (r["run"], r["line"])):
        s = rec["session"]
        where = (rec["run"], s["tools"], s["variant"], s["trial"])
        old = chosen.get(where)
        report = rec["report_text"] if rec["report_text"] is not None else (old or rec)["report_text"]
        if old and "reaudit" in s:
            s = {**old["session"], "audit": s["audit"]}
        elif old and old["session"]["status"] in SCORED_STATUSES and s["status"] not in SCORED_STATUSES:
            s = old["session"]
        chosen[where] = {"run": rec["run"], "session": s, "report_text": report}
    return [chosen[w] for w in sorted(chosen)]


def is_scored(session: dict) -> bool:
    return session["audit"] == "clean" and session["status"] in SCORED_STATUSES


def check_complete(study: Path, records: list) -> None:
    """Stop if a planned session is missing or a session was not planned."""
    planned = set()
    for path in sorted((study / "inputs/runs").glob("*.json")):
        plan = load(path)
        planned |= {(plan["run"], t, v, n) for t in plan["tools"] for v in plan["variants"] for n in range(1, plan["trials"] + 1)}
    done = {(r["run"], r["session"]["tools"], r["session"]["variant"], r["session"]["trial"]) for r in records}
    if done != planned:
        raise SystemExit(f"missing or extra sessions: {sorted(done ^ planned)[:5]}")


def score_arms(study: Path, rule: str) -> dict:
    """{arm: one row per scored session}."""
    raw, documents = load(study / "outputs/raw_results.json")["arms"], load(study / "inputs/documents.json")
    check_complete(study, [r for arm in raw.values() for r in arm])
    out = {}
    for arm in sorted(raw):
        out[arm] = []
        for rec in final_sessions(raw[arm]):
            s = rec["session"]
            if not is_scored(s):
                continue
            document, _, _ = s["variant"].partition("/")
            key = load(study / "inputs/answer_keys" / f"{s['variant']}.json")
            names = Names(load(study / "inputs/node_names" / f"{document}.json"), key)
            out[arm].append({"run": rec["run"], "variant": s["variant"], "trial": s["trial"], "size": documents[document]["size"],
                             "type": key["key"]["defect"], "cost_usd": s["cost_usd"], **score_report(rec["report_text"], key, names, rule)})
    return out


def found_table(rows: list, wanted: tuple, size: str = "") -> dict:
    """{(variant, trial, position): found} for the seeded defects of the wanted types."""
    return {(r["variant"], r["trial"], i): d["found"] for r in rows if size in ("", r["size"])
            for i, d in enumerate(r["defects"]) if d["defect"] in wanted}


def mean_cost(rows: list) -> float:
    return round(sum(r["cost_usd"] or 0 for r in rows) / len(rows), 4)
