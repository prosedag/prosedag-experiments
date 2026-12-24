I just made an edit to these documents; it is in `CHANGE.diff`. Did it break anything in the documents? Tell me what needs fixing. Work only with the files in the current folder, and write your answer to `report.json` in it.

Report only problems the documents show. Do not list a node or a line unless you can say what is wrong with it; a change of wording or a modelling choice you would have made differently is not a problem.

## The folder

- `doc/`: the documents, as they are after the edit: one or more annotated Markdown files. Do not change them.
- `CHANGE.diff`: the edit, as a unified diff of `doc/` (`a/` before, `b/` after).
- `graph_config.json`: the vocabulary the documents use (node types and relations).
- `syntax_guide.md`: how the annotation works.

Read, list or search nothing outside this folder.

## Tools

You can read, list, search and write files. You also have a shell limited to one program: `./prosedag`, the command-line tool of this annotation format, in this folder. Run it as `./prosedag doc <command> [options]`, one invocation per call, with no pipe, redirection or other command (those are refused). `./prosedag --schema` lists its commands and options as JSON. `./prosedag doc check --json` parses the documents and reports, with a stable code per finding, the cycles, the edges and citations whose target does not exist, and the nodes with no edge. Its output is evidence about the documents; read them as well.

## The report

`report.json`, at the root of this folder: a JSON list, one entry per problem the edit caused, `[]` if it broke nothing. Valid JSON, UTF-8, nothing else in the file. Write it as soon as you have a first finding and keep it up to date: a session that ends without it counts as an empty report.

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

In `nodes` and `lines`, name only the nodes and lines where the problem shows (a handful at most; an entry that names more than twelve nodes or twelve lines counts as no finding); give the whole cycle in the witness. An entry with no node and no line counts as no finding.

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
