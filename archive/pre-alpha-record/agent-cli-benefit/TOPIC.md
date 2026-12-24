# When does the proseDAG CLI help an agent?

## Problem statement

proseDAG checks the structure of annotated Markdown: which statement depends on which. A capable AI agent can also read the files and trace those links itself. These studies measure when giving the agent the proseDAG command-line tool finds more real defects than reading alone.

## Study map

| Study | What the agent is asked | Status |
|---|---|---|
| `01-single-seeded-defect` | Find the structural defect in this document (one seeded) | Pre-registered. The main claim failed. |
| `02-change-review` | "I just made this edit. Did it break anything?" (one seeded) | Exploratory |
| `03-two-defects-per-change` | The same question, with two seeded defects per edit | Exploratory |

These studies are an archived record. They are not frozen, because the results came first. `README.md` in the parent folder says more.

## Cross-study takeaways

- With one defect per document, Sonnet finds nearly all of them with or without the CLI.
- With two defects per edit, Sonnet without the CLI missed at least one in 7 of 45 edits, against 1 of 45 with it. This result is exploratory.
- In studies 01 and 03, what agents without the CLI missed most is a cycle that closes through nesting, where a list item belongs to the statement above it. No citation marks that link, so a text search does not find it.
- The CLI also made Sonnet sessions cheaper in all three studies.

## Terms

The data uses these names for what was seeded in a document:

| Name | Meaning |
|---|---|
| `cycle` | Statements that depend on each other in a loop |
| `dangling-citation` | A cited statement was deleted, and the citations of it stayed |
| `broken-cross-file-citation` | A citation of a statement in another file no longer finds its target |
| `disconnected-node` | A statement that cites nothing and that nothing cites |
| `removed-premise` | A premise was deleted together with every citation of it. The CLI cannot see this, so it is a control. |
| `clean`, `harmless-edit` | Nothing is broken, so any structural report is false |

A test document is named after its subject, such as `payment-outage-review/cycle-2` for the second seeded cycle in that document.

## Limits shared by all three studies

- The larger test documents were written by an AI (Opus, exact version not recorded), not taken from real projects. The largest has 166 nodes in 10 files.
- The small documents, used only in study 01, are proseDAG's own samples. The public proseDAG repository has them in `samples/`, some of them in a later version.
- Both models come from one provider, and their effort level was not recorded.
- Some "clean" documents contain real flaws in their content. An agent that reports one is counted as wrong.

## Source

The data was converted from a private working folder. The full test documents, the pilots and the logs are not included. `README.md` in the parent folder says what can and cannot be checked.
