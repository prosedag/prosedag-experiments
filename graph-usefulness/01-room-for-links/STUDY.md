# Is there anything for a graph to find?

Status: draft, not frozen, not run.

proseDAG stores which rule depends on which. An agent with a text search can already follow a reference that the text writes out, and it can look up a defined term. A graph adds something only where neither helps. Before more documents are annotated, this study checks whether such places exist, whether an agent misses them, and whether right links would help.

## Question

A rule is changed. Which other places are now wrong? Does an agent with plain search miss places that a right graph would show it?

## Four steps, cheapest first

Each step can end the study. No document is annotated before step 4.

| Step | What it finds out | Stop if | What a stop means |
|---|---|---|---|
| 1. Count | How many of the places that a paragraph depends on are hidden? | under 10 % in both sets | Links can add little for finding things. Drop this claim for proseDAG |
| 2. Gap | How many hidden places does an agent with plain search find after an edit? | 85 % or more | The agent does not need the links |
| 3. Best case | Does it find more with links that are all right? | less than 15 points more | Even a perfect graph does not help. Do not improve the skill for this purpose |
| 4. Real graph | Does a graph made by an agent do the same? | a study of its own | Issues [#2](https://github.com/prosedag/prosedag-experiments/issues/2), [#3](https://github.com/prosedag/prosedag-experiments/issues/3) and [#4](https://github.com/prosedag/prosedag-experiments/issues/4) take over, with tasks that are known to leave room |

In study [annotation-fidelity/01](https://github.com/prosedag/prosedag-experiments/blob/9fa8d8c/annotation-fidelity/01-needed-links/STUDY.md), 11 of 289 needed places were hidden in this sense, which is 4 %. Those rules name each other very often. This study starts with documents that do not.

## What "hidden" means

A place is hidden from a paragraph if a script finds that all of this is true:

1. It is in another section.
2. Neither section links to the other or names it.
3. It is not the definition of a term that the paragraph uses.
4. A search with the names in the paragraph (headings, terms, code names) does not list it among the first 20 hits.

The fourth point is stricter than the count in study 01.

## Documents

| Set | Kind | Size | Written references per 10 KB | Role |
|---|---|---|---|---|
| `kubernetes-keps-auth` | design decisions | 12 files, 457 KB | 0.7 | few references |
| `common-paper` | contracts | 12 files, 250 KB | 7.6 | another kind |
| `hipaa-fda`, 9 files | law | 349 KB | 18.6 in the whole set | counted already in study 01, without point 4 |

The reference counts come from a simple pattern search and are rough. A reader can go through each set in full, so a hidden place can be noticed at all.

Real edits are not used as the answer. The first two sets have no recorded changes. By their titles, most changes in `laravel-docs` and `winget-cli` add a feature in two places, or pair a change with its release note. They show what changed together, and not what depends on what.

## Step 1: count

- A script draws 60 paragraphs from each set.
- Two readers (`claude-opus-5-6`) list what each paragraph depends on. The rules are those of study 01. The code that gives each paragraph an address has to be written anew, because it only knows the form of US regulations.
- A place counts if both name it. A script sorts it into: written out, definition, same section, findable, hidden.

This gives about 200 places in each set, if the readers name as many as in study 01. A share of 10 % is then known to about 4 points.

## Step 2: gap

- **Tasks.** 20 edits, each to a rule with at least one hidden place, and 6 harmless edits. If step 1 gives too few, readers look for more.
- **An edit** changes what a rule says, such as a limit, a default or who may do something. The agent sees the paragraph before and after.
- **Request.** "This paragraph was changed. Which other places are now wrong or must be checked?" It does not mention hidden places. At most 10 places may be named.
- **Agents.** `claude-sonnet-5-6` decides. `claude-haiku-5-5` is reported only, because a weaker model may need more help.
- **Start small.** 6 tasks first. Read every answer before the rest is run.

## Step 3: best case

The same tasks and the same agents, in two setups:

| Setup | What the agent has |
|---|---|
| Plain | The documents and a text search |
| Right links | The same, and a command that lists the links of a place |

The links are those that both readers named, for all paragraphs that were read. They hold the hidden places and also many others, so the agent still has to choose. There are no links to definitions, because study 01 showed that these make a few places hubs.

## The answer key

- The readers' places are the start. The readers see no graph, and they do not take part in steps 2 and 3.
- If a tested agent names a place that is not in the key, a judge (`claude-opus-5-6`) decides whether the edit really affects it. The judge does not see who named it. This way the key also gets what the readers missed.
- The key stays private until the last step is done.

## What is measured

| Measure | Role |
|---|---|
| Share of the hidden places that were found | decides steps 2 and 3 |
| The same for places that are written out | control: should be high in both setups |
| Named places that are wrong, and harmless edits reported as a problem | links may not raise either by more than 5 points |
| Tokens, time, and whether the agent used the links at all | reported |

## Sessions

| Step | Sessions | Cost |
|---|---|---|
| 1 | 4 of Opus | About 8 dollars list price, by the readers of study 01 |
| 2 | 6 to start, then up to 46 more (26 tasks, 2 models), and the judge | Known after the first 6 |
| 3 | Up to 52, and the judge | Known after step 2 |

## Limits known before the run

- The readers can miss a hidden place too, and they are the same model as the judge. The judge only adds what a tested agent found.
- The links in step 3 come from the same readers as the key. So step 3 is a best case on purpose. If it fails, that says much. If it passes, it only says that a test with a real graph is worth its cost.
- 20 tasks show a large difference and not a small one.
- The edits are invented, and the documents are public.
- The study is about finding places. It says nothing about `prosedag check`, which finds circles and broken links.
