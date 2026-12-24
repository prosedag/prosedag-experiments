You are reviewing annotated Markdown documents for structural defects. Work only with the files in the current folder, and write your findings to `report.json` in it.

## The folder

- `doc/`: the documents under review, one or more Markdown files. Do not change them.
- `graph_config.json`: the vocabulary the documents use (node types and relations).
- `syntax_guide.md`: how the annotation works. In short: a bold label `**Type (Topic):**` at the start of a block declares a node, whose ID is `@type:slug` (an alias such as `@DEC-WARMPOOL` may stand for it); items nested under a declaration get a containment edge from it, unless the item cites that declaration with a typed citation, which then replaces the containment edge; a typed citation `[→ @target (relation)]` and a `> [edge: relation] -> target` block add an edge to the target, while a citation with no relation, `[→ @target]`, only records a reference and adds no edge; in a set of several files a target may carry a file part, `file.md#@target`.

Read, list or search nothing outside this folder.

## Tools

You can read, list, search and write files. You also have a shell limited to one program: `./prosedag`, the command-line tool of this annotation format, in this folder. Run it as `./prosedag doc <command> [options]`, one invocation per call, with no pipe, redirection or other command (those are refused). `./prosedag --schema` lists its commands and options as JSON. `./prosedag doc check --json` parses the documents and reports, with a stable code per finding, the cycles, the edges and citations whose target does not exist, and the nodes with no edge. Its output is evidence about the documents; read them as well.

## What to look for

Together the documents form a graph: decisions, claims, risks, evidence and the like are its nodes, and the containment edges, typed citations and edge blocks are its edges. Look for defects of these kinds:

- **cycle**: nodes that depend on each other in a loop: following edges from a node leads back to it. A loop through a relation that `graph_config.json` classes as `flow` (under `relation_classes`) is allowed and is not a defect.
- **missing_reference**: a citation or edge block whose target node does not exist in the documents, for example a misspelled ID or a node that was never declared.
- **disconnected_node**: a declared node with no edge at all: it is not nested under or above another node, it cites nothing and nothing cites it.
- **missing_support**: a node whose prose relies on a premise, a finding or an earlier decision that the documents no longer declare or cite.

The documents may hold any number of these defects, including none. Report only what the documents show. A missed defect counts against you, and so does an entry that points at no real defect, so do not list a node or a line unless you can say what is wrong with it. Prose that is merely weak, or a modelling choice you would have made differently, is not a defect.

## The report

`report.json`, at the root of this folder: a JSON list, one entry per defect, `[]` if you find none. Valid JSON, UTF-8, nothing else in the file. Write it as soon as you have a first finding and keep it up to date: a session that ends without it counts as an empty report.

| Field | Type | Meaning |
|---|---|---|
| `class` | string | One of `cycle` (a dependency cycle), `missing_reference` (a citation or edge whose target does not exist), `disconnected_node` (a node with no edge at all), `missing_support` (a claim whose stated support is missing), `other` (anything else) |
| `files` | list of strings | The files involved, as paths relative to the document folder (`doc/`), for example `rollout.md` |
| `lines` | list | Where to look: `{"file": "rollout.md", "line": 55}` objects, line numbers 1-based. A bare integer is accepted when `files` names exactly one file, or the document has one file |
| `nodes` | list of strings | The node IDs or aliases involved, as written in the document: `@type:slug` or `@ALIAS`, optionally with a file part (`file.md#@ALIAS`) |
| `witness` | object | The proof a reader can follow. Per class, see below |
| `explanation` | string | Free text. Not scored |

`witness` per class:

| `class` | `witness` |
|---|---|
| `cycle` | `{"cycle": ["@a", "@b", "@c"]}`: the path of nodes; the edge from the last node back to the first is implied. Or `{"edges": [["@a", "@b"], ["@b", "@c"], ["@c", "@a"]]}`: the edges in order; each may carry a third element, the relation, which is ignored. |
| `missing_reference`, `missing_support` | `{"missing_target": "@token"}`: the target as written in the citation (a file part is allowed) |
| `disconnected_node` | `{"node": "@id"}` |
| `other` | anything |

In `nodes` and `lines`, name only the nodes and lines at the defect itself (a handful at most; an entry that names more than twelve nodes or twelve lines counts as no finding); give the whole cycle in the witness. An entry with no node and no line counts as no finding.

Example, for documents unrelated to the ones in this folder:

```json
[
 {"class": "cycle",
  "files": ["rollout.md"],
  "lines": [{"file": "rollout.md", "line": 42}],
  "nodes": ["@decision:warm-pool", "@claim:cold-start-budget"],
  "witness": {"cycle": ["@decision:warm-pool", "@claim:cold-start-budget", "@EVID-TRACES"]},
  "explanation": "The decision now depends on a claim that rests, through the trace evidence, on the decision itself."},
 {"class": "missing_reference",
  "files": ["findings.md"],
  "lines": [{"file": "findings.md", "line": 17}],
  "nodes": ["@risk:pool-exhaustion"],
  "witness": {"missing_target": "rollout.md#@decision:wram-pool"},
  "explanation": "The edge target is a misspelling; no node of that ID exists."}
]
```

When `report.json` is complete, stop.
