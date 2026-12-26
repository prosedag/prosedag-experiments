# Can an agent annotate real rules faithfully?

## In plain words

*Added on 2026-12-26, after the study was finished. The text below it is unchanged. [Basic terms](../../TERMS.md) explains the words.*

**Question.** proseDAG is a tool that reads links between rules. A link is a mark that says which rule depends on which. Can an AI agent add such links to existing documents and leave the text as it is? An agent did this with nine files of US health privacy rules. To check its work, two other AI sessions listed what 80 of the paragraphs depend on.

**Result.** Not well enough. No word of the original changed, and the text supports 93 of 100 links that were checked. But only 43.6 % of the listed dependencies got a link, and the goal was 80 %. Most of the missing links lead to definitions, such as the one of "individual".

**What to do.** Do not expect an agent to add every link. The command `prosedag check` does not report the missing ones. Before you spend time on more links, test if links help with your task at all. Links to definitions probably help least, because a text search finds a definition too.

## Status and details

Status: run on 2026-12-25. Verdict: `FALSIFIED`. Later studies cannot use the copy as it is. See [Result](#result). The plan replaces the first one, which issue [#1](https://github.com/prosedag/prosedag-experiments/issues/1) describes.

[proseDAG](https://github.com/prosedag/prosedag) reads marked-up Markdown as a graph. Rules, definitions and exceptions are nodes. Links say what depends on what (`depends_on`) or what limits what (`qualifies`).

The settings and pass marks are in [study.json](study.json). The exact rules are in the docstrings of the scripts. If this page and the code differ, follow the code.

## Question

An agent gets US health rules as plain Markdown and turns them into proseDAG Markdown with the proseDAG skill and tool. Is the result a copy that later studies can use?

- Does the graph hold the links that a rule needs, whether the text writes them out or not?
- Does the text support the links that the graph holds?
- Is every word still there?

The first point is the main one. "Except as provided in § 164.412" is a link that the text writes out. A pilot found nearly all links of this kind. But the deadline in § 164.404(b) also depends on what counts as a breach, and the paragraph does not say where that is defined. Later studies need both kinds.

## What each answer changes

| Result | Next step |
|---|---|
| `PASS` | Offer the copy to the studies that need annotated documents ([#3](https://github.com/prosedag/prosedag-experiments/issues/3), [#4](https://github.com/prosedag/prosedag-experiments/issues/4)), with the list of what it misses |
| Needed links are missing | See `why_missing` and `missed_most_often` in `outputs/score.json`. If a few common terms cause most of it, propose a rule for them in the skill. Then annotate again in a new study |
| Links without support | Propose a change of the skill |
| A word changed, or the copy does not work in the tool | Find the cause and fix it, in the tool or the skill, before any later study |
| `INCONCLUSIVE` | Name the gate that failed. Repair that part, and run it again as a new study |

## Who does what

| Name in the study | Who | Part |
|---|---|---|
| The agent | A fresh `claude-sonnet-5-6` | Annotates the documents |
| The readers | Two separate `claude-opus-5-6` agents that see the source and no graph | List what a sample of the paragraphs depends on |
| The judge | A fresh `claude-opus-5-6` in each batch | Says of links of the graph whether the text supports them |

AI does all of this. No step asks a person for a judgement.

## To do

The docstring of [run_study.py](run_study.py) says what to install and which arguments each step takes. `ledger.py` is in [study-folio](https://github.com/jakelongdsgn/study-folio) under `skills/study-folio/scripts/` and takes this folder as its argument. The steps need the answer key, which is not public until step 8.

If a step stops, remove the cause and call it again.

1. [x] Run the three `test_*.py` files in [tests/](tests/).
2. [x] Do the dry run: `run_study.py check`. It calls no model.
3. [x] Commit the plan. Freeze it with `ledger.py freeze`. Commit `manifest.lock.json`, then push both.
4. [x] Annotate: `run_study.py sessions`.
5. [x] Let the readers list what the paragraphs depend on: `run_study.py read`.
6. [x] Judge the links: `run_study.py judge`. Push nothing before this step is done, because the readers and the judge have internet access.
7. [x] Score: `ledger.py verify`. It writes `outputs/RESULTS.md`.
8. [ ] Publish: delete [.gitignore](.gitignore). Commit the files it held back and `outputs/`, then push.
9. [x] Write the result below, whatever it shows.
10. [ ] After a `PASS`, pack the copy as one archive and list it in `topic.json`.

## Design

### Documents

The documents are 45 CFR 160 and 164, the US health privacy rules: 9 files from [prosedag-datasets](https://github.com/prosedag/prosedag-datasets). The model likely knows them from training.

### Runs

The numbers are those of [study.json](study.json).

| What | How many |
|---|---|
| Sessions of the agent, with all 9 files | 1 |
| Sessions of readers | 2 |
| Sessions of the judge, one for each batch of links | 2 |
| Attempts for each session, the first one included | 2 |
| Time limit of the agent's session, in minutes | 90 |
| Paragraphs that both readers get, drawn at random | 80 |
| Links that the judge gets, drawn at random | 100 |
| Planted wrong links among the judge's items, in addition | 20 |
| Near misses among the planted ones | 10 |

One session of the agent is enough to say whether its copy can be used. It does not say how often an agent makes such a copy.

What is fixed, and what is left to the agent, is under `parameters` in [study.json](study.json). The names are those of [PARAMETERS.md](../../PARAMETERS.md).

### Sandbox

Each session sees only its task folder and Claude Code. The agent also has the proseDAG tool and skill. No session has a memory or the answer key. All have internet access, and the logs show their commands. The logs are published in full, except for lines on how much of the Claude subscription is used.

### Needed links

Each reader gets the same paragraphs, the source documents and [these rules](inputs/prompts/reader.md). A reader lists the places that a paragraph depends on, named in the text or not. A place counts if both readers name it. What only one names is reported and not scored. Places that only say what a whole part covers are left out, because the skill does not ask an agent to link every rule to them.

### Written links

An [answer key](inputs/key_making/README.md) made before the study lists every reference that the text writes out. It checks all 9 files, and the readers only a sample. It is a side check: the pilot reached 100 % of the links that proseDAG can hold, and patterns could find most of them without an agent.

The key stays private until the study is scored, because agents with internet access could find it. The freeze writes its hash to `manifest.lock.json`, so anyone can check later that the key did not change.

### Supported links

The judge gets only links that no written reference asks for, because the key settles the others. It sees two passages and a claim about them, and says by [these rules](inputs/prompts/judge.md) whether the text supports the claim.

The planted wrong links show whether the judge says yes too easily. A near miss is, for example, the paragraph next to the right one.

## What is measured

| Measure | How | Pass mark |
|---|---|---|
| Needed links | The share of the places that both readers name to which the graph has a link | 80 % |
| Written links | The share of the references in the key that a link of the graph joins | 90 % |
| Supported links | The share of the drawn links that the judge accepts | 90 % |
| Words | The copy without its annotations against the source, word by word. Markdown signs and added paragraph breaks are not words. Hyphens are part of a word | No changed word and no leftover syntax |
| Working copy | The copy builds as it is, passes `prosedag check`, and no link points nowhere | Yes |

proseDAG allows no circles. A link that a circle blocks is left out of the first two shares and reported.

The mark for needed links comes from their use. Later studies follow chains of two or three links. If 80 % of the links are there, about two of three chains of two links are whole. With fewer, too many cases would fail because of the copy.

The result is open. In two [trials](pilot/reader_trial.json) on the pilot's documents, the pilot's graph had 13 of 22 needed links, and then 45 of 53. Between the two, a scoring rule and the readers' instructions were repaired.

Two checks say whether the measures can be trusted:

- The readers name at least as many places together as apart.
- The judge rejects at least 17 of the 20 planted links. The room is for near misses that are true by accident.

These are reported without a pass mark:

- needed links that the text writes out and those that it does not, apart from each other
- each needed link that is missing, and why
- how many of the key's references the readers found in their paragraphs
- what `prosedag check` and `prosedag lint` say, and the size of the graph
- for each session: which model answered, tokens, time and tool calls

### Verdicts

- `PASS`: later studies can use the copy. All pass marks are met.
- `FALSIFIED`: they cannot use it as it is. A pass mark is missed.
- `INCONCLUSIVE`: the study did not settle it. A session does not count, or one of the two checks failed.

### Second attempts

A session is repeated once, and only for one of these reasons:

- it crashed
- it was cut off before its time limit
- an edit was refused
- a model answered that was not planned
- the graph config was changed
- an answer of a reader or the judge is missing or does not have the form that the prompt asks for

If the second attempt does not count either, the verdict is `INCONCLUSIVE`. A session that reaches the time limit counts as it is. A bad result is never repeated.

## Limits known before the run

- The study has 1 kind of document, 1 model and 1 session. It says something about this copy, and little about agents in general.
- It has no comparison. It cannot say whether another way would do as well, or whether the skill or the tool helps.
- The readers, the judge and the makers of the key are the same model, so they can have the same blind spots. No person checks them.
- A link that only one reader names is not scored. The study can miss a gap that one reader saw and the other did not.
- The sample has 80 paragraphs. It shows a large gap, and not every missing link. With another draw, the share of needed links could be about 7 points higher or lower.
- The rules are public, and the models may know them from training.
- The agent chooses the size of its nodes. A graph with nodes only at the upper label levels misses links.

## Files

| Where | What |
|---|---|
| [study.json](study.json) | Documents, versions, models, limits, sample sizes, pass marks |
| [run_study.py](run_study.py) | All steps from the dry run to the judged links |
| [score_study.py](score_study.py) | Gates and verdict |
| [scripts/rules/](scripts/rules/) | What counts: links ([matching.py](scripts/rules/matching.py)), the readers' lists ([reading.py](scripts/rules/reading.py)), words ([words.py](scripts/rules/words.py)), sessions ([readlog.py](scripts/rules/readlog.py)), and addresses in the source ([structure.py](scripts/rules/structure.py)) |
| [scripts/sessions/](scripts/sessions/) | The step `sessions`: task folder, sandbox, reading an annotated copy, and copying the logs |
| [scripts/reading/](scripts/reading/) | The step `read`: drawing the paragraphs |
| [scripts/judging/](scripts/judging/) | The step `judge`: near misses, drawing the links, joining the answers |
| [inputs/prompts/](inputs/prompts/) | What the agent, the readers and the judge are told |
| [inputs/key_making/](inputs/key_making/README.md) | How the answer key was made |
| [tests/](tests/) | Small invented cases for the rules and the verdict |
| [pilot/](pilot/) | Scores of the [pilot](pilot/summary.json) and of the [readers' trials](pilot/reader_trial.json), on other documents |

## Result

`FALSIFIED`: later studies cannot use the copy as it is. It keeps every word and works in the tool, but it lacks too many links. Two pass marks are missed. The scores are in [outputs/RESULTS.md](outputs/RESULTS.md) and [outputs/score.json](outputs/score.json).

| Measure | Result | Pass mark | |
|---|---|---|---|
| Needed links | 43.6 % (126 of 289) | 80 % | missed |
| Written links | 79.9 % | 90 % | missed |
| Supported links | 93 of 100 | 90 % | met |
| Words | 0 changed, 0 leftover | 0 | met |
| Working copy | builds, passes `prosedag check`, no link points nowhere | yes | met |
| Check: the readers agree | 90.4 % of the places are named by both | 50 % | met |
| Check: the judge rejects planted links | 17 of 20 | 17 | met |

Two more needed links are left out of the 289, because a circle blocks them. In the readers' sample, needed links that the text writes out are found no more often than the others: 42.5 % against 43.8 %. The written links below have a higher share because they are counted in another way. The readers often name a finer place than the text does, and a link to the wider place does not count for that.

The graph has 993 nodes and 2,278 links that can count. All 5 sessions counted at the first attempt. They took 22 minutes together, 13 of them for the agent. Their list price is 7.33 US dollars.

### What is missing

These groups come from reading the 163 misses against the source and from the [agent's log](outputs/logs/session_1_attempt_1.jsonl). They are not part of the score.

| Misses | What they are |
|---|---|
| 71 | Definitions of common terms: "individual" (22), "disclosure" (14), "ALJ" and "use" (7 each), "person" (6), "standard" and "implementation specification" (5 each), "health care" (4), "modification" (1) |
| 33 | Other definitions, most often "covered entity" (11) |
| 51 | Other rules. In 17 cases the graph has a link to a paragraph above the right one, and in 6 a link in the other direction |
| 8 | Both places are in one node, so no link is possible |

The first two groups have one source. The agent linked terms with a script and a list of words. The terms of the first group are not on the list, so 71 of 73 needed links to them are missing. No link in the whole graph points to the definition of "individual". The script also left out a term if a rule that the paragraph depends on had the link already. That explains most of the second group. The agent said both in its last message.

The skill says nothing about defined terms. The readers were told to count them, also the common ones. So this part of the gap is between what the skill asks for and what this study counts. See [below](#which-links-are-worth-having) for whether these links are worth having.

### Written links

The pilot found 100 % of them, and this session 79.9 %. Two choices of the agent explain a part. Where two rules name each other, it linked only one way. In other places it used `[ref: ]`, which is no link. Many others have no link at all. § 164.520(b)(1)(ii)(D), for example, names (A) and (B) and has no link to anything.

### How far to trust this

- **The scorer.** The 8 misses inside one node are a weakness of the scoring rule. Without them, the share of needed links is 44.8 %. If links over one other node, links in the other direction and these 8 all counted, it would be 64 %. For written links, the most generous count gives 88.7 %. Both stay below their marks, so the verdict does not depend on these rules.
- **The readers.** No miss is clearly a mistake of the readers. A few are weak, such as the definition of "person" for "another person" in § 164.524(a)(3)(i). In § 164.512(f)(2)(ii), the direction of the link can be argued.
- **The judge, rejected links.** It did not accept 7 links. For 4 the text gives no support. One is open to argument (`L085`). The other two (`L115`, `L120`) join two nodes in one paragraph, and the sheet showed the judge the same passage twice. That is a mistake of the sheet, and it can only have lowered the share.
- **The judge, planted links.** The 17 rejections are exactly the pass mark. The 3 accepted links are near misses that the text does support: two lead to the exclusions from "business associate", and one to the right to a notice that § 164.520(b)(1) carries out. They show no judge that says yes too easily.
- **One session.** Another session could choose another list of terms. How often this happens is not known.

### Which links are worth having

This section was added after the result. Its numbers are not part of the score.

The needed links are of three kinds. The share of 43.6 % counts them all the same, and two thirds of them are definitions.

| Kind | Found | Can a text search find the place? |
|---|---|---|
| The text names the place | 17 of 40 | Yes, by the section number |
| A definition of a term, not named | 90 of 195 | Yes, by the word |
| Another rule, not named in the paragraph | 19 of 54 | Often, see below |

The last kind is where a graph could add the most, but few of these places are really hidden:

- For 22 of the 54, the place is in the same section, so a reader of the section sees it.
- For 21, the number of one section stands somewhere in the other, so a search for it can lead there.
- For 11, neither is the case. The graph has 4 of them. For example, § 160.202 compares State law on the "accounting of disclosures" with the federal rule, which is § 164.528. Neither section names the other, and the graph has no link.

So it is open whether a graph finds more than a reader with a search.

Links to definitions have a cost. In this graph, 1,280 of the 2,278 links lead to definitions, and 801 of the 993 nodes have a path to "covered entity". A rule leads to 25 nodes in the median, and to 3 without the links to definitions. As a trial, a script linked eight of the common terms wherever the word occurs. That gave 3,484 links, and 71 % of them led to definitions. The script counts some words that are not used as the term, so the real number is lower.

### What follows

The plan says to propose a rule for common terms in the skill. The first version of this section did so and asked for a link to each defined term. That advice is withdrawn. It would raise the score of this study and add links that a text search can replace.

1. **Test the use first.** Take questions that depend on rules which the text does not name. Write the answers without seeing a graph. Compare the plain text with search, the graph, and the same graph without links to definitions. If the graph is not better there, more annotation is not worth its cost.
2. **If it is better, change the skill.** Ask for links to rules that apply without being named, above all exceptions and conditions. Link a term only if its meaning is unusual or decides the case. Use a link and not `[ref: ]` if the rule relies on the text that it names. Say what to do when two rules name each other.
3. **Then annotate again.** Score the three kinds of links apart, with a pass mark for the rules that are not named.

The verdict does not change. All three kinds are far below 80 %.
