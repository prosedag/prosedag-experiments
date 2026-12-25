# Did this edit break the structure?

`docs/` holds a set of documents that belong together. Their labels and citations form one graph over all files.
`syntax_guide.md` explains how to read them, and `graph_config.json` holds the settings.

One document, `docs/$FILE`, was edited. It already holds the new text. This is the edit, as `diff` shows it: lines with `-`
were taken out, and lines with `+` are new.

<change>
$DIFF
</change>

**Did this edit break the structure of these documents?** It is broken if there is one of these, in any of the documents:

- `circle`: edges lead from a node back to itself. A circle is allowed if one of its edges has a relation that the settings
  class as `flow`.
- `missing target`: a citation names a node that does not exist.
- `node without an edge`: no edge starts or ends at a node.

There was none of them before the edit. There may be one now, several or none. Whether the text is right does not matter
here. How you go about it is up to you.$TOOL

Write `answers.json` in this folder: `{"defects": [{"kind": "<circle, missing target or node without an edge>", "nodes":
["@..."], "file": "<path of a file where it shows>", "line": <line in the file>, "why": "<one sentence>"}]}`. In `nodes`,
give all nodes of the circle in the order of its edges, or the target that is missing, or the node that has no edge. If the
structure is not broken, write `{"defects": []}`.
