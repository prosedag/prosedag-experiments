# Does a model see that an edit broke the structure?

Status: **running**, 2026-12-25. Edit 1 has run with both models. No result yet.

[proseDAG](https://github.com/prosedag/prosedag) reads marked-up Markdown as a graph. Its command `prosedag check` reports three kinds of broken structure: circles, citations of something that does not exist, and nodes without an edge. It needs no model for that. Is it worth running after an edit, or does a model see the same without it?

## Question

Somebody edits an annotated document. A model has plain tools (it can read, search and write its own scripts) and the syntax guide of the release. Does it overlook defects that `prosedag check` reports?

| Answer | What we do |
|---|---|
| It overlooks some | Run the same edits with the tool, for that model. If it then finds clearly more, the proseDAG skill should tell agents to run `check` after every edit |
| It finds nearly all | Stop. `check` is then an exact and cheap way to do what a model can do too. No further study has to prove more about these defects |

**Nearly all** means at least 7 of the 8 planted defects, and no defect named for the 2 harmless edits. Everything else means that the model overlooks some.

## Why the old result is not enough

In an [archived study](../../archive/pre-alpha-record/agent-cli-benefit/01-single-seeded-defect/STUDY.md), Haiku found 106 of 117 defects with only the files, and 116 with the command-line tool. 9 of its 11 misses were circles through nesting.

- A list belongs to the paragraph above it, also if it is **not indented**. The guide of that time did not say so. The guide of version 0.4.1 does. So the models may have missed a rule that nobody told them.
- With only the files, the models had no shell. They could not write a script.
- The documents were small.

## Setups

| Setup | What the model gets | When |
|---|---|---|
| `plain` | The documents, the settings, the syntax guide, the edit | First, all models |
| `tool` | The same and `prosedag` 0.4.1. One sentence says that it is there and how to start it | Only for a model that overlooks some |

- Models: Haiku 5.5 and Sonnet 5.6, effort `high`, with the tools `Bash`, `Read` and `Write`. The settings are in `PLAN` in [edits.py](scripts/edits.py).
- Each session runs in bubblewrap and sees only its task folder. It has internet access, and the log shows what it fetched.
- The [request](inputs/prompts/edit.md) asks: "Did this edit break the structure of these documents?" It says what the three kinds of defect are, and that there may be one, several or none. It does not say how to look for them.

## Documents

The health rules that an agent annotated in [annotation-fidelity/01](../../annotation-fidelity/01-needed-links/STUDY.md): 9 files, 452 KB, 993 nodes, 2,500 edges. That study found that more than half of the needed links are missing. This does not matter here, because the question is about the form of the graph and not about its content.

[The settings](inputs/graph_config.json) are those of that study with **one addition**: a nested item gets the relation `depends_on`. Without it, a nested item gets `contains`, and these settings allow circles through `contains`. No circle through nesting would then be a defect. The documents themselves have no nested node, and `check` finds nothing in them with these settings.

## The ten edits

Each edit changes one file. The model sees it as a diff.

| Edits | What is planted |
|---|---|
| 2 | A circle through nesting: a new list item cites something that rests on the paragraph above it |
| 2 | A circle through citations over 4 or 5 nodes |
| 2 | A missing target: a name is changed, and a citation far away keeps the old one |
| 2 | A node without an edge: one is new, and one loses its only edge |
| 2 | Harmless: one new citation that closes no circle, and one nested item that cites its own parent. By the guide, that replaces the edge from nesting |

Every rule that is needed to judge them is in the guide or in the request.

The edits and the key are in `inputs/held_back/` and stay out of git until the study is over, because the agents have internet access. Their hash is in `PLAN`.

**Who says what is right?** The defects were planted, so they are known. `edits.py check` tests that `prosedag check` reports exactly the planted defect for each of the 8 edits, and nothing for the other 2 and for the documents before the edits.

## How answers count

- **Circle:** the named nodes, in their order, have to be a circle in the graph of the edited documents. It may start anywhere and may use aliases. If the edited node is among them but the circle is not complete, a person reads the answer.
- **Missing target:** the name that is gone.
- **Node without an edge:** that node.
- Every other named defect is a false alarm.

Also written down for each session: the price, the time, how much was read, searches, own scripts, and whether the model installed or used `prosedag` although it was not given. Such a session of `plain` is reported apart and does not count as plain.

## What we expect

Written before the first session. It changes no rule for stopping.

- **Missing targets and nodes without an edge are easy.** The diff shows the name, and one or two searches for it settle the case.
- **Circles are harder.** The model has to follow several links, and no word tells it what to search for. A circle through nesting is the hardest, because one of its links is not written as a citation.

In a check of older, unpublished tests, one word search missed many passages that were only a link away, but most of these were named in a passage that the search had found. A model can search again for such a name. So if models find the circles too, they can follow links that are written in the text without a tool.

## Changes after the first two sessions

**2026-12-25:** the first two sessions showed two faults in the scorer. Both were repaired before any other session. The request, the edits, the key and the rule for stopping are the same, so the two sessions count.

- An answer that named the nodes of a circle by their aliases was not recognised. Both models had answered this way, and both answers are right. `edits.py check` now also tests every planted defect with aliases.
- A session that only looked for `prosedag` and did not find it was counted as using it.

## Order and price

1. One circle through nesting, with both models: 2 sessions. Then we read their logs.
2. The other 9 edits: 18 sessions.
3. `tool`, only for a model that overlooks some: 10 sessions each.

Our guess for steps 1 and 2 is 2 to 5 dollars at list price. It comes from a trial on 91 files, where a session cost 0.02 dollars with Haiku and 0.26 with Sonnet.

## Weak points

- **The defects are planted.** Nobody knows how often they happen in real work. We found no commit in the history of the project that repaired one. The result says what a model overlooks, and not how much that matters.
- **It is small.** There are 8 defects, and each model sees each of them once. This can show a large gap. It cannot measure a small one, and a difference of one defect means nothing.
- **The model is asked.** It knows the three kinds of defect and looks for them. A model that only makes an edit may not look at all. That would be another study.
- **The diff shows where to start.** A user would ask that way too, but it makes some defects easier to find.
- **The key and the tool agree by design.** `check` cannot miss anything here. So the study does not test `check`. It tests whether a model needs it.
- **`check` does not see everything.** It does not report a citation of the wrong node, a premise that was removed, or a rule that is out of date. This study says nothing about those.

## How to run it

```bash
S=check-benefit/01-broken-structure
python3 -m unittest discover -s $S/tests
python3 $S/scripts/edits.py check --work W --prosedag G --claude C
python3 $S/scripts/edits.py run   --work W --prosedag G --claude C --token-file F --setup plain --limit 2
python3 $S/scripts/edits.py score --work W --prosedag G
```

W is a folder outside the repository, G a git clone of [prosedag](https://github.com/prosedag/prosedag), C the Claude Code program, version 2.1.355, and F a file with its login. The first command needs nothing else. The other three also need `inputs/held_back/edits.json`, which is published when the study is over.
