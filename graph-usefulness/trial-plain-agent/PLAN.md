# Does a plain agent find what a script cannot reach?

Status: **plan and script are ready, no session has run**, 2026-12-26. This is a trial of five sessions, not a study: it helps to decide where to go next, and it does not show how often something happens.

The trial before this one collected 15 real changes that made a rule wrong in a section that they did not touch. In five of them, all in plain prose, [no simple script got from the change to that rule](../trial-blind-notes/PLAN.md#follow-up-are-links-needed-to-bring-up-a-note): not by names, not by Markdown links, and not by a search for the changed terms. If links between rules help anywhere, it should be here.

But an agent is not a script. It can search in its own words, and it can read a short document in full. In [study 02](../02-right-links/STUDY.md), agents with plain tools found all planned places, and there was nothing left for links to do. So this question comes before anybody makes links.

**Question:** an agent gets the documents right after the change, and the change itself. It has plain tools and no links. Does it find the rule that the change made wrong?

## What follows from the answer

| Right answers | What follows |
|---|---|
| 3 to 5 of 5 | Links are not needed here either. Stop the work on links that should lead a model to an overlooked rule. proseDAG stays a tool that checks and shows structure |
| 0 to 2 of 5 | Here is room for links. Plan a study: the same changes and newer ones, with and without links that somebody made without knowing the change |

A session that does not count gets one second attempt. If that fails too, it is left out, and the owner of this repository decides.

## The cases

| Case | The change | Size of the documents | Repaired after |
|---|---|---|---|
| A | Ethereum: votes stay valid for longer | 57 files, 724 KB | 9 months |
| B | OpenTelemetry: a first version of the part for logs | 83 files, 874 KB | 4 years, 2 months |
| C | OpenTelemetry: spans get a type | 92 files, 1153 KB | 10 days |
| D | Containers: some file systems become optional | 18 files, 97 KB | 2 months |
| E | CloudEvents: stricter names for attributes | 23 files, 149 KB | 5 months |

**C is arguable:** its repair calls itself a follow-up, so the authors may have planned it.

## Setup

- **One session for each case,** with Sonnet 5.6 and effort `high`.
- **The agent gets** the Markdown files right after the change, the whole change of these files as `change.diff`, and [the request of study 03](../03-missed-effects/inputs/prompts/task.md), word for word. It asks which other places should have been changed too, and says that there may be one, several or none.
- **Tools:** `Bash`, `Read` and `Write`, in bubblewrap with only the task folder. The internet is open and logged. A session that fetched the repair, later text or the pages of this repository does not count.
- **[The script](scripts/find.py)** makes the task folders and collects the answers. Without a model, it has checked that each rule was there before the change, that the change did not touch its file, that the task holds no words from the repair, and that the sandbox hides everything but the task folder.
- **Case D runs first,** and its log is read before the others start.
- **Logs** are published with the script that leaves out how much of the Claude subscription is used.

## Grading

As in study 03. **Right** means the place and the reason, **place only** means the place without the reason, and anything else is **missed**. Only "right" counts. The key says what counts as the reason in each case. It is published after the sessions. The script stops if the key is not the one with these SHA-256 hashes:

- `KEY.md`: `1830f12c32fbcadd38c34ddb72e028add10c97c402ecf02fa2956df0aa9fff58`
- `cases.json`, the same places for the script: `33f535c456a4d7e3d343366f521dd180334233411ac006890fcb47aecefdbd83`

Claude Opus 5.6 proposes the grades and quotes the answers, and the owner of this repository decides.

**Also reported, and deciding nothing:**

- whether the agent had the rule on its screen. If it did and still missed the problem, a link to the place would not have been enough
- how many other places it names. A long list finds something by luck
- the price and the time

## Expected result

Written before any session: C, D and E are right, A and B are missed. That would be 3 of 5, just enough to stop.

## Price

About 1.50 to 3 dollars at list price. The sessions of study 03 with this model cost 0.26 to 0.58 each.

## Weak points

- **The model may know the answers.** The documents are public, and the repairs of A, D and E are from 2017 to 2024. A miss says more than a hit. Only C is from the last two months.
- **The places are public in this repository,** because the follow-up names them. The logs show whether a session went there.
- **One session for each case is little.** In study 03, the same model found one case in one session and missed it in the next. With 3 of 5 as the line, one lucky or unlucky session can change the decision.
- **The five were selected because a script fails on them.** This says nothing about other changes.
- **The request says that something may be missing.** In daily work, nobody asks.
- **D and E are small.** An agent can read them in full, so they say little about large collections of documents.

## How to run it

```bash
T=graph-usefulness/trial-plain-agent
python3 -m unittest discover -s $T/tests
python3 $T/scripts/find.py check   --work W --clones G --key K --claude C
python3 $T/scripts/find.py run     --work W --clones G --key K --claude C --token-file F --limit 1
python3 $T/scripts/find.py run     --work W --clones G --key K --claude C --token-file F
python3 $T/scripts/find.py collect --work W --clones G --key K --token-file F
```

`W` is a folder outside the repository. `G` holds git clones of the four specifications, as `eth`, `otel`, `runtime-spec` and `cloudevents`. `K` is the folder with the key, `C` the program `claude` 2.1.355, and `F` a file with its login.
