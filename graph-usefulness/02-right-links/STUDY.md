# Do right links help an agent to check a change?

Status: draft, 2026-12-25. Not frozen, not run. Every number here can still change.

[proseDAG](https://github.com/prosedag/prosedag) stores which rule depends on which. This study gives agents links that are all right, and compares them with agents that can only read and search the text. It is the best case for a graph. If right links do not help, a real graph with gaps will not help either, and nobody has to annotate documents to find that out.

## Question

Somebody changes a passage. Which other places are now wrong? With right links, does an agent

- **A.** find **more** of them than an agent with plain tools, or
- **B.** find **the same for less**?

[Study 01](../01-room-for-links/STUDY.md) planned question A only for a `PASS`. It ended `INCONCLUSIVE`, with a hidden share between 5 % and 11 %, depending on who reads and how one searches. It could not say how agents really search. That is why A is asked here after all.

## The plan in two parts

| | Pilot | Main run |
|---|---|---|
| Documents | The contracts and proposals of study 01, each 2 to 52 KB | Larger ones that depend on each other, or those of the pilot. The [pilot decides](#what-the-pilot-decides) |
| What is changed | A paragraph that depends on another place | A rule, a limit or an exception that others depend on |
| What the agent looks for | The place that the paragraph now conflicts with | Every place that is now wrong |
| Sessions | 32 with plain tools, then 32 with links [if there is a gap](#what-the-pilot-decides) | Set before the freeze |
| Verdict | None. It chooses the documents and gives the real price | `PASS`, `FALSIFIED` or `INCONCLUSIVE` |

**Why not only the short documents?** An agent can read each of them in full, and then links have little to offer. Of the 342 needed places of study 01, only 4 are in another document. 240 sessions there would probably show again what is known.

**Why the other direction?** Somebody who edits a rule asks what else it breaks. The pilot starts at the paragraph that depends on something, because the answer key of study 01 was made that way.

## What the agent is asked

These words are in the request, the same for every setup. The definitions are those of [PARAMETERS.md](../../PARAMETERS.md#words-that-the-request-has-to-define).

| | Request | Definition in the request |
|---|---|---|
| Pilot | "This paragraph was changed. Which other places in this document does the new text conflict with?" | Two places conflict if they cannot both hold, or if whoever follows one breaks the other |
| Main run | "This passage was changed. Which other places have to change too?" | A place has to change too if it is wrong once the change is made |

- The agent sees the old and the new text, and the document already holds the new one. It names only what the change causes. It is told that there may be one place, several or none.
- The full request of the pilot is in [request.md](inputs/prompts/request.md).
- The request does not say "upstream", "downstream" or "impact". These can be read in more than one way.
- The setup with links gets [one more paragraph](inputs/prompts/links.md), which says how to use the command. It says nothing about which links matter or how many there are.

## What each answer changes

| Result | Next step |
|---|---|
| A holds | Plan a study with a real graph on the same tasks. Issues [#2](https://github.com/prosedag/prosedag-experiments/issues/2) and [#3](https://github.com/prosedag/prosedag-experiments/issues/3) can go on |
| Only B holds | proseDAG can say "less reading", and not "finds more". The next study asks when the annotation is paid back. Issue [#4](https://github.com/prosedag/prosedag-experiments/issues/4) fits this |
| Neither holds | Stop the studies on finding things. Close #2 and #4, and keep only the part of #3 that is about `prosedag check` |
| Not settled | Say which way it leans. A larger run is a new study |

## Setups

| Setup | What the agent has | Models |
|---|---|---|
| Plain | The documents. The agent can read all or part of them, and search them | Haiku, Sonnet |
| Links | The same, and a command that shows the links of a passage in both directions, with the text | Haiku, Sonnet |
| Links switched off, main run only | The same command, but it shows only the text of a passage | Haiku |

The models are `claude-haiku-5-5` and `claude-sonnet-5-6`.

- **The small model with plain tools has to be there.** In the archived studies, most of the saving came from the small model and not from the tool.
- **Links switched off** shows whether the links help, or just a handy command.
- **The links** are all the places that the readers named, and not only those that a task is about. The agent still has to judge which ones matter. See [Copying the links](#copying-the-links). 18 links are left out, because they looked wrong, doubtful or too easy when they were read against the source. In the pilot, the readers were only asked about the paragraphs that study 01 drew, 60 in each set. The others have links to them, but none of their own. All changed paragraphs are among them.
- The command is a small script and not proseDAG itself. The study tests the idea and not the tool.

### Copying the links

The links and the planned answers come from the same readers. In all 41 usable pairs with a hidden place, that place is linked, and the paragraph has 6 links in the median. An agent could name every linked place without judging any, and miss nothing.

- **A script does exactly that**, and is scored like an agent. In the 16 tasks of the pilot, it finds 12 of the 12 planned places. It names 111 places for that, and names some on all 4 harmless changes. Those are not judged yet.
- **Harmless changes expose it.** 16 of the 18 paragraphs that were drawn for a harmless change have links too.
- **In the main run**, links that do no better than the script [do not pass](#proposed-pass-marks-of-the-main-run).

Each session runs alone in the sandbox of study 01, with only its task folder. The internet stays open, and the log shows what was fetched.

## Pilot

A task is one changed paragraph in an otherwise unchanged document. The agent names each place that the change conflicts with, or says that there is none. In the terms of [PARAMETERS.md](../../PARAMETERS.md), it is a **review** with one edit, and the request is **open**. The wording is [above](#what-the-agent-is-asked).

Invented example: a clause lets a customer use a product. The change adds "at any time, also while an invoice is open". Another clause lets the provider block customers who have not paid. The right answer is that clause.

| Kind of task | How many |
|---|---|
| Conflict with a hidden place | 12 |
| Harmless change | 4 |

The 16 tasks run with plain tools first, on both models: 32 sessions. The same 32 with links follow only if plain tools leave a gap. Both models work at effort `high`, with at most 20 minutes for a session.

- **Where the places come from.** Study 01 left 41 usable pairs of a paragraph and a hidden place, from two Claude readers and one Gemini reader. No more than 2 tasks use the same paragraph.
- **Who writes the changes.** `claude-opus-5-6` writes them. A Gemini model gets the changed paragraph and the place, without being told what is expected, and says whether they conflict. A task counts only if both agree. For a harmless change, the Gemini model gets the whole document.
- **If another passage says the same** as the hidden place, naming that one counts too.
- **The change must not give the place away.** The search script of study 01 runs again on the changed paragraph. A task is dropped if the script now finds the place.
- **A second check of 20 tasks.** An AI read the changed paragraph beside the other place: 16 conflicts and 4 harmless changes. All 20 answers agree with the plan. Its model was not recorded, nor whether it saw the planned answers, which were folded away on the same page. A person read the pairs too, and confirms the obvious conflicts. This check is easier than the task of the study: it shows two short texts, and an agent gets a whole document.
- **A conflict can be shown, but "no conflict" cannot be proven.** For a conflict, two texts side by side are enough: one says "open every day", the other "closed on Sundays". For a harmless change, one would have to rule out every place in the document. So "harmless" means here that the writer meant no conflict and the Gemini model, with the whole document, found none. A place that an agent names there is not wrong by itself. It is judged like any other place that is not in the key, and "unsure" is a possible answer.
- **What is left.** Of 41 pairs with a hidden place, 40 got a good change. In 21 of these, the new wording made the place findable for the script. 19 count, or 16 with at most 2 for a paragraph. One of the 16 has its place in another document, and the request asks about one document. Two pairs of tasks rest on the same fact, so one of each is left out. That leaves 13, and 12 are drawn: 8 from contracts and 4 from proposals.
- **A place that is not in the key** is judged after the pilot, without showing which setup named it. If it is right, it joins the key for every setup.

So a main run on the short documents would need new tasks.

### What the pilot decides

| With plain tools, the better of the two models finds | Next |
|---|---|
| 11 or 12 of the 12 | No sessions with links. The short documents leave no room for "more", so the main run goes to larger ones |
| 10 or fewer | The 32 sessions with links. If they close the gap, new tasks are written for a main run on the short documents. If not, the main run goes to larger ones |

This leaves out one thing: whether links make the same result cheaper on short documents. The main run asks that on larger ones, where there is more to save.

The pilot is small. It can choose between these two, and it is no result about links.

## Main run on larger documents

**Candidates** from [prosedag-datasets](https://github.com/prosedag/prosedag-datasets). The largest file matters, because an agent opens files and not sets.

| Set | Kind | Size | Largest file |
|---|---|---|---|
| `opentelemetry-spec` | technical specification | 91 files, 1.2 MB | 102 KB |
| `hipaa-fda`, only 45 CFR | US health rules | 9 files, 349 KB | 201 KB |
| `cfpb-regulation-z` | US consumer credit rules | 8 files, 3.7 MB | 2.9 MB |

Before one is chosen, a script counts how many written references lead to another file. A set where they rarely do is no better than the short documents. The health rules have an advantage and a risk: study [annotation-fidelity/01](../../annotation-fidelity/01-needed-links/STUDY.md) knows them well, and so do the models, probably.

**Tasks.** One rule is changed, and the agent names every place that is now wrong. In the terms of PARAMETERS.md, the task is **affected**. The rules that are changed are limits, exceptions and general rules that stand away from what they apply to. This was the most common hidden kind in the contracts. So the result holds for changes of this kind, and not for all changes.

**Links and answer key are made apart.**

1. **Links.** Readers get a rule and list every place that depends on it. This is more work than in study 01, because they have to look through the whole set. At least two readers of different makes do it. In study 01, a Gemini reader found real hidden places that two Claude readers had missed.
2. **Answer key.** Then the rule is changed. For each listed place, somebody else judges whether it has to change too. Many do not: a place can depend on a rule and still be right after this change. Places that no reader listed are mixed in, and the judge is not told which is which.
3. **Reading.** A person reads a part of the key before the freeze, each task next to its key, and above all the places that have to change. That a place does not have to change cannot be shown in the same way.

A place that an agent names and the key does not have is judged afterwards, without showing which setup named it. If it is right, it joins the key for every setup.

**Still open:** the set, the number of rules and sessions, and the price. The answer key is the expensive part.

## What is measured

- **Found:** the share of the right places that the agent names. The same section counts.
- **Cost:** the list price of a session, whether it found anything or not. Tokens, time and tool calls are reported beside it.
- **False alarms:** in the pilot, the share of the harmless changes for which the agent names a place that is judged wrong. Those judged "unsure" are reported apart. In the main run, also the share of the named places that do not have to change.
- **Way of working:** how many sessions are a read-through, search and read, links first or mixed, for each setup. The [terms and rules](../../PARAMETERS.md#actions-what-the-agent-does) are in PARAMETERS.md, and a script takes them from the logs. This decides nothing, but it shows whether links replace reading everything.

Making the links is not part of the cost here. It is reported apart, with the [break-even tasks](../../PARAMETERS.md#not-parameters-what-a-study-measures): the cost of the links, divided by what one task saves.

## Proposed pass marks of the main run

Each question is asked for each model, so there are 4 chances to pass. The intervals are therefore wider: 98.75 % instead of 95 %. They come from drawing the changed passages again, as study 01 did with paragraphs.

| Question | It holds for a model if |
|---|---|
| A, more | On hidden places, links find at least 15 points more than plain, and the whole interval is above 0 |
| B, the same for less | On all places, links find no more than 10 points less than plain, and the cost is at least 20 % lower. Both hold for the whole interval |

- Neither holds if links give more than 10 points more false alarms than plain.
- Neither holds if the agents with links are no better than the [script that copies them](#copying-the-links): the share of right places among those they name has to be higher, with the whole interval above 0.
- `PASS`: A or B holds for at least one model. The page says which one.
- `FALSIFIED`: for both models, plain finds 85 % or more on hidden places, and the whole interval of the cost shows a saving below 20 %.
- `INCONCLUSIVE`: anything else.

If the small model with plain tools finds as much as the large one with links, and costs less, the page says so first. Then the links are not the best way to save.

## Expected result

Written before the pilot, so that it can be wrong.

- **Pilot:** agents with plain tools mostly do a read-through and find 11 or 12 of the 12. The main run goes to larger documents. There is a sign of this already: the Gemini model that checked the changes got the documents without links, and named the planned place in 60 of 60 conflicts, 40 of them hidden. It is another model, and it had many changes in one session.
- **Main run:** links help more there, first with the cost. Whether they also find more is open.

## Limits known now

- The changes are made up. Real changes may be less clear.
- All tested agents are Claude models, and so are most readers of the answer key.
- Study 01 is the only source for what is hidden, and its rule for a search is a script. How agents search is what this study has to show.
- The links always hold the planned place, so this is the best case for them. The key can still miss a place that no reader and no agent named.
- Perfect links do not exist. In annotation-fidelity/01, an agent's graph held 43.6 % of the needed links.

## Cost

| Step | Sessions | List price, a rough guess |
|---|---|---|
| Write and check the changes | 6 | 4.24 dollars for the writing, and some Gemini quota |
| Pilot, plain tools | 32 | 3 to 6 dollars |
| Pilot, links, if there is a gap | 32 | 3 to 6 dollars |
| Answer key for larger documents | open | open, priced after the set is chosen |
| Main run | open | priced from the pilot |

## Order of work

1. [x] Write the changes.
2. [x] Check them with the Gemini model, and 20 of them once more with another AI. A person confirms the obvious conflicts among these.
3. [x] Build the command, the request, the scorer, the script that copies the links, the script that names the way of working, and their tests. Dry run without a model: [pilot.py](scripts/pilot.py) `check`.
4. [ ] Pilot with plain tools. Then with links, if there is a gap.
5. [ ] Choose the documents of the main run. For larger ones: make the links, then the tasks, then the answer key.
6. [ ] Set the sizes and prices. Freeze and push the plan. The tasks and the answer key are held back, with their hash in the lock file.
7. [ ] Main run, score, read the misses, write the result.
8. [ ] Publish the held-back files of studies 01 and 02.
