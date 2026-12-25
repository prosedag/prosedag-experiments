# Do right links help an agent to check a change?

Status: draft, 2026-12-25. Not frozen, not built, not run. Every number here can still change.

[proseDAG](https://github.com/prosedag/prosedag) stores which rule depends on which. This study gives agents links that are all right, and compares them with agents that can only read and search the text. It is the best case for a graph. If right links do not help, a real graph with gaps will not help either, and nobody has to annotate documents to find that out.

## Question

Somebody changes one paragraph. Does it now conflict with something elsewhere in the document, and with what? With right links, does an agent

- **A.** find **more** of the conflicts than an agent with plain tools, or
- **B.** find **the same for less**?

[Study 01](../01-room-for-links/STUDY.md) planned question A only for a `PASS`. It ended `INCONCLUSIVE`, with a hidden share between 5 % and 11 %, depending on who reads and how one searches. It could not say how agents really search. That is why A is asked here after all.

## What each answer changes

| Result | Next step |
|---|---|
| A holds | Plan a study with a real graph on the same tasks. Issues [#2](https://github.com/prosedag/prosedag-experiments/issues/2) and [#3](https://github.com/prosedag/prosedag-experiments/issues/3) can go on |
| Only B holds | proseDAG can say "less reading", and not "finds more". The next study asks when the annotation is paid back. Issue [#4](https://github.com/prosedag/prosedag-experiments/issues/4) fits this |
| Neither holds | Stop the studies on finding things. Close #2 and #4, and keep only the part of #3 that is about `prosedag check` |
| Not settled | Say which way it leans. A larger run is a new study |

## Tasks

A task is one changed paragraph in an otherwise unchanged document. The agent names each place that the change conflicts with, or says that there is none.

In the terms of [PARAMETERS.md](../../PARAMETERS.md), the task is a **review** with one edit, and the request is **open**: "Does this change conflict with anything in the document?" The agent sees the old and the new version of the paragraph. It is told that a change may conflict with something or with nothing.

Invented example: a clause lets a customer use a product. The change adds "at any time, also while an invoice is open". Another clause lets the provider block customers who have not paid. The right answer is that clause.

| Kind of task | How many | What it shows |
|---|---|---|
| Conflict with a hidden place | 24 | Question A |
| Conflict with a place that a search finds | 12 | Whether links change anything in the common case |
| Harmless change | 12 | False alarms |

- **Where the places come from.** Study 01 left 41 usable pairs of a paragraph and a hidden place, from two Claude readers and one Gemini reader. The places that a search finds come from the same lists. No more than 2 tasks use the same paragraph.
- **Who writes the changes.** `claude-opus-5-6` writes them. A Gemini model gets the changed paragraph and the place, without being told what is expected, and says whether they conflict. A task counts only if both agree. For a harmless change, the Gemini model gets the whole document.
- **A person reads 20 tasks before the freeze.** So far only AI has judged these pairs.
- **The change must not give the place away.** The search script of study 01 runs again on the changed paragraph. A task with a hidden place is dropped if the script now finds it.

## Setups

| Setup | What the agent has | Models |
|---|---|---|
| Plain | The document. The agent can read all or part of it, and search it | Haiku, Sonnet |
| Links | The same, and a command that shows what a paragraph depends on, with the text | Haiku, Sonnet |
| Links switched off | The same command, but it shows only the text of a paragraph | Haiku |

The models are `claude-haiku-5-5` and `claude-sonnet-5-6`. 48 tasks in 5 setups make 240 sessions.

- **The small model with plain tools has to be there.** In the archived studies, most of the saving came from the small model and not from the tool.
- **Links switched off** shows whether the links help, or just a handy command.
- **The links** are all the places that the readers named for the paragraph, and not only the one that the task is about. The agent still has to judge which one conflicts. In the median there will be only a few, so this is an easy case, and it is meant to be.
- The command is a small script and not proseDAG itself. The study tests the idea and not the tool.

Each session runs alone in the sandbox of study 01, with only its task folder. The internet stays open, and the log shows what was fetched.

## What is measured

- **Found:** the share of the conflicts that the agent names. The same section counts.
- **Cost:** the list price of a session, whether it found the conflict or not. Tokens, time and tool calls are reported beside it.
- **False alarms:** the share of the harmless changes for which the agent names a conflict.
- **Way of working:** how many sessions are a read-through, search and read, links first or mixed, for each setup. The [terms and rules](../../PARAMETERS.md#actions-what-the-agent-does) are in PARAMETERS.md, and a script takes them from the logs. This decides nothing, but it shows whether links replace reading the whole document.

Making the links is not part of the cost here. It is reported apart, with the number of tasks after which it would be paid back.

## Proposed pass marks

Each question is asked for each model, so there are 4 chances to pass. The intervals are therefore wider: 98.75 % instead of 95 %. They come from drawing paragraphs again, as in study 01.

| Question | It holds for a model if |
|---|---|
| A, more | On hidden places, links find at least 15 points more than plain, and the whole interval is above 0 |
| B, the same for less | On all conflicts, links find no more than 10 points less than plain, and the cost is at least 20 % lower. Both hold for the whole interval |

- Neither holds if links give more than 10 points more false alarms than plain.
- `PASS`: A or B holds for at least one model. The page says which one.
- `FALSIFIED`: for both models, plain finds 85 % or more on hidden places, and the whole interval of the cost shows a saving below 20 %.
- `INCONCLUSIVE`: anything else.

If the small model with plain tools finds as much as the large one with links, and costs less, the page says so first. Then the links are not the best way to save.

## Expected result

Written before anything is built, so that it can be wrong.

- The documents have 2 to 52 KB. An agent with plain tools will often do a read-through. Then plain finds most conflicts, and A does not hold.
- B may hold, since reading the whole file is what costs.

## Limits known now

- 24 hidden places show only large differences, of about 25 points or more.
- The documents are short. With documents that do not fit into one reading, links could help more. That would be the next thing to vary.
- The changes are made up. Real changes may be less clear.
- Most readers of the answer key and all tested agents are Claude models.
- Perfect links do not exist. In [annotation-fidelity/01](../../annotation-fidelity/01-needed-links/STUDY.md), an agent's graph held 43.6 % of the needed links.

## Cost

| Step | Sessions | List price, a rough guess |
|---|---|---|
| Write and check the changes | about 6 | 5 to 10 dollars, and some Gemini quota |
| Pilot: 6 tasks that are not used later | 30 | 3 to 6 dollars |
| Main run | 240 | 25 to 45 dollars |

The pilot measures the real price. The guess for the main run is replaced before the freeze. If plain finds all or none of the pilot's conflicts, the tasks are changed and not the number of sessions.

## Order of work

1. [ ] Agree on this plan.
2. [ ] Write and check the changes. A person reads 20.
3. [ ] Build the command, the scorer, the script that names the way of working, and their tests. Dry run.
4. [ ] Pilot. Fix the prices and the marks.
5. [ ] Freeze and push the plan. The tasks and the answer key are held back, with their hash in the lock file.
6. [ ] Main run, score, read the misses, write the result.
7. [ ] Publish the held-back files of studies 01 and 02.
