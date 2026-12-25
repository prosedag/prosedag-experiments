# Does a graph lead to what everybody overlooked?

Status: **planned and locked, not run**, 2026-12-25. Locked a second time before the first session, see [below](#checked-before-the-lock). The question was announced in [#19](https://github.com/prosedag/prosedag-experiments/issues/19).

[proseDAG](https://github.com/prosedag/prosedag) stores which rule depends on which. After a change, one can list the rules that depend on the changed ones. In [study 03](../03-missed-effects/STUDY.md), the authors of the Ethereum specification and two AI models overlooked such a rule. Would a graph have led to it?

The graph has to come from somebody who does not know the answer. A link drawn by somebody who knows it would only repeat the answer.

## Question

This study follows study 03 and [annotation-fidelity/01](../../annotation-fidelity/01-needed-links/STUDY.md). In the second one, an agent annotated US health privacy rules. This page calls them the health rules.

An agent annotates a specification as it was before a change: it marks the rules as nodes and adds links between them. It is not told that a change will follow. Do its links lead from the change to the overlooked rule, and is that list at most half as long as the list that a script gets by following names?

## Arms

An arm is one setup that the study compares.

| Arm | What makes the list |
|---|---|
| `names` | A script that follows names from section to section, in the text after the change. No model |
| `graph` | The links of an agent's graph, made on the text before the change. Three sessions, so three graphs |

This is what somebody has at hand when a change arrives: a graph from before, and the new text, which a script can search at once. Both arms use the same change. `names` only shows how long a list gets without a graph. It is not a rival of a model, because any model can follow names itself. No model looks for anything in this study, so no result can say that links help a model.

## The case

**One case**, called hard 1 in study 03. It comes from the [Ethereum consensus specification](https://github.com/ethereum/consensus-specs). A *builder* offers to make the contents of a block, called the *payload*. The offer is a *bid*. Computers in the network check a bid before they pass it on, and one rule asks whether its builder is active. A change gave builders a new way to leave. After it, a builder can still count as active although the next block will refuse the bid.

The documents are the folder of the new version, `specs/gloas`. The graph is made on the last commit before the change (`bc8470b67^`, 13 files, 207 KB). The names are followed in the commit of the change (`bc8470b67`, 13 files, 213 KB). The overlooked rule reads the same in both. The change also touched a few lines of other versions (`heze`, `eip8025`, `eip8148`). They are left out.

| Place | Role |
|---|---|
| The network check of a bid, corrected 73 days later | Decides |
| The check of a bid in the block, extended by the same author about two hours after the change | Reported |

The sections, the changed lines and the places are in [case.json](inputs/case.json), which [a script](scripts/make_case.py) makes from the git history. The record of each graph holds its nodes with their lines, its links and the judge's answers. The [scorer](score_study.py) works out everything else.

## Verdict and next step

The limit is half of the list that the `names` script gives for the place that decides, rounded down, in sections **and** in text. That list has 35 sections and 44.7 KB, after two steps. **So the limits are 17 sections and 22 KB** (1 KB is 1000 bytes). The scorer stops if [study.json](study.json) says anything else.

| Verdict | When | What we do |
|---|---|---|
| `PASS` | At least two of the three graphs each have one path that has to do with the real reason and reaches the place within both limits | Give these links to models: the same task with the links, with the links switched off, and with plain tools |
| `PARTIAL` | Less than a `PASS`, but at least one graph has one of the three near results below | Read the graphs, then the owner of this repository decides. No further session on its own |
| `FALSIFIED` | No graph has any of these | Stop this line for now: no further study on finding overlooked rules with graphs made by this skill, unless there is a new reason. The page says "in this one case". Until then, present proseDAG as a tool that checks and shows structure |
| `INCONCLUSIVE` | A session does not count, and its second attempt does not count either. Or the judge gives no usable answer in two attempts | Say why |

`INCONCLUSIVE` is checked first, unless two graphs already meet the line for `PASS`.

**The near results:**

- The graph reaches the place within both limits, on any path.
- Its list is within both limits and holds the section of the place, but the links do not reach the exact lines.
- It reaches the place by a path that has to do with the real reason, and only the list is too long.

A `FALSIFIED` says only that these graphs did not lead there. The page names the cause for each graph: no node, no path, a link in the other direction, the change and the place in one node, or a list that is too long. The stop is a decision about where to spend effort, and no proof that graphs cannot do it. A second, independent case, a new skill, or graphs made by people would be a reason to look again.

## How the list is counted

**Sections.** A section runs from one heading to the next heading of any level. Tables of contents are left out. A section is **changed** if the other version has no section with the same heading and the same text. That gives 15 sections before the change and 22 after it. Changed sections are left out of the count in both arms. The only exception is under "Gaps make the list longer".

**Following names.** A name is a word in code marks in a heading, or the name of a function or class in the code of a section. A section uses it if the word stands anywhere in its text. One step goes from a section to all sections that use a name defined there. The script starts at the changed sections. Names from outside the folder are ignored. If two sections define a name, both count.

**What a node holds.** A node holds the lines that `prosedag show` prints for it. A node with a heading holds all text below it that no other node holds, also under plain subheadings.

**Following links.** The script starts at every node that holds a line that the change altered or removed. Where the change only added lines inside a section, it starts at the node that holds the last line with text before them. A whole new section starts nothing, because the graph cannot know it. A changed line that is in no node is not a starting point. One step is one link, in the direction of `prosedag ancestors`, which lists the rules that depend on a node:

- to each node that cites this one, whatever the relation
- to the node that this one is nested in
- from an exception to the rule that it limits. `prosedag ancestors` does not do this, so our script adds it

**The place** is a fixed range of lines. It is reached when links lead to a node that holds one of them. It is not reached if:

- no node holds these lines
- the node that holds them is itself a start
- the links lead only to the node that it is nested in
- the links lead there only against the direction above

**Length.** With links, the list holds all sections with a node that is at most as many steps from a start as the place. If only the section of the place is reached, the list ends at the step that brings it in. With names, it holds all sections that are at most as many steps away as the section of the place. The place's own section counts in both arms. A node that covers several sections counts as all of them, so a few huge nodes do not make a short list. Nobody has to choose a number of steps, and ties make the list longer.

**Gaps make the list longer.** Every section of the old text that is changed and has no node is added to the graph's list, because a reader would have to check it by hand.

**Also reported. These numbers decide nothing:**

- the number of nodes
- the list when links are followed in both directions
- the list by names without the names that more than a tenth of the sections use

## The judge

An AI model (`claude-opus-5-6`, effort `high`) judges every graph that reaches the place. It did not make the graph. It sees the nodes and links of the shortest paths, the change, and the authors' repair. If there are more than 10 shortest paths, it sees the first 10 in the order of their IDs. Of a node with more than 6000 characters it sees the part around the changed lines or the place. It does not see the length of the list. Only shortest paths count, because the list ends there. It answers two questions:

- **Does the text support each link?** A path with a link that the text does not support does not count.
- **Does the path have to do with the real reason?** It does if it shows why the change can alter whether a builder is active when the next bid is checked. That can be through how a builder leaves, or through what a block does with its parent's payload before the bid. A path over the definition of `is_active_builder` is fine if its other links show this.

An AI model that knows the answer (Claude Opus 5.6) wrote this description of the real reason. [The request to the judge](inputs/prompts/judge.md) is locked with the rest.

## The annotating sessions

- `claude-sonnet-5-6`, effort `high`, with proseDAG 0.4.1 and its full skill, as in `annotation-fidelity/01`. Three sessions.
- The first session runs alone, and its log is read for faults of the setup. Its graph is not a reason to change anything. If the setup has a fault, it is repaired and noted as a deviation, and all three sessions run fresh.
- [The request](inputs/prompts/annotate.txt) is the one of that study, with "a technical specification" instead of "US health rules". It does not mention a change, an error or a later use.
- The settings are the same too: the types `Definition`, `Rule` and `Exception`, and the relations `depends_on`, `qualifies` and `contains`.
- Each session runs in bubblewrap and sees only its task folder. The internet stays open and is logged. The time limit is 90 minutes.

**When a session does not count:**

- It crashed, or was cut off for another reason than the time limit.
- Another model answered, or the session changed the settings.
- It fetched something that gives the answer away: this repository, or any text of or about the specification that shows the change or anything later, search results included. The script looks for words that exist only after the change, in everything that a tool returned to the agent. The logs are read for the rest.

It then gets a second attempt, and no third.

**A bad graph counts.** A session that ended by itself or reached the time limit is scored, also if it annotated only a part, changed words, or fails `prosedag check`. If the tool cannot load the graph because an ID exists twice, a script numbers the IDs in a copy, as in `annotation-fidelity/01`. A graph that still does not load counts as not reaching the place. All of this is reported, with the share of sections that have a node.

**How the agent works is written down** from the logs, in the words of [PARAMETERS.md](../../PARAMETERS.md#actions-what-the-agent-does): what it read, whether it linked by reading or with a script, and what it says it left out. In the health rules, the agent linked terms with a script and a list of words, and that explained most of the missing links. This decides nothing.

**How good the graphs are.** The study judges only the links on the paths. How many of the others are wrong or missing is not known, and the page says so. In the health rules, 93 of 100 judged links had support in the text. Those were links that no written reference asks for.

In the terms of [PARAMETERS.md](../../PARAMETERS.md):

| Parameter | Value |
|---|---|
| Links | varied: names only, or the graph |
| Annotator | one model with the full skill |
| Repeats | 3 sessions |
| Task | none for a model. The list shows what depends on the change, and not what is wrong |
| Steps | no limit. The distance is measured |
| Kind, Size | technical specification, 13 files, 207 KB |
| Coverage | all files of the folder, and nothing outside it |
| Left to the agent | Link rule, Node size, Topic wording |
| Updates | none. The graph is older than the change |
| Source of the key | real edits |
| Shared with the graph | no |
| Known to the model | likely. The specification is public |

## What is known already

Some free counts, made while planning:

- **The list by names is no burden.** Its 44 KB are less than what the models read anyway in this case in study 03: 157 to 300 KB. So a shorter list saves reading, but a model may still not see the problem. Only the study after a `PASS` could show that.
- **In the text before the change, names do not lead to the place.** No chain of names goes from the changed sections to the overlooked rule, in the direction of dependence. In the text after the change it takes two steps, because a new section makes the connection. So a graph from before can only get there with a link that this script does not find. Followed in both directions, names get there in two steps too, but the list then has 93 sections and 95 KB.
- **The limits can be met.** By names, the 22 changed sections lead to 11 others after one step (18 KB), and to 35 after two. So one step stays within 17 sections.
- **Leaving out the older versions does not distort the limits.** The new version builds on the folders of older ones. With all of them included, the list by names still holds the same 35 sections of this folder.
- **The graph that we have gives long lists.** As a trial, a script drew 15 nodes of the health rules at random, 500 times, and treated them as changed. In the median, they lead to 29 other nodes after one step and to 89 after two. With 30 nodes it is 61 and 191. These are nodes and not sections, and laws have many definitions, so the specification may differ.

**What we expect:** `FALSIFIED`. The path needs at least one link that the script does not find, and it must be short.

## Why not a perfect link first?

Study 03 recommends that: hard 1 again, with a link that gives the reason, written by somebody who knows the answer. If models still miss the problem, links are unlikely to help with this kind. That is a fair argument. This study goes first for three reasons:

- **It is more likely to end the question.** We expect a no here. With a perfect link we expect a yes, because the reason is almost the answer. A yes would still leave open whether anybody would draw that link.
- **The perfect link would add a fact.** The rule does not say which `state` it means, and the reason does. A yes could come from the clearer rule.
- **In study 03, most sessions had not read the place.** Only one of the four had read the rule together with the text around it, and one of the two pilots. So a list that leads there can still be worth something.

After a `PASS` here, the perfect link is one of the setups to try.

## Price

About 5 dollars at list price for the three sessions, and less than 1 for the judge. The health rules cost 2.60 for 349 KB. Specifications hold much code, so it can be more. The owner of this repository is asked again before it costs more than 10 dollars.

## Weak points

- **One place in one case decides.** The study can say that these graphs did or did not lead there. It cannot say how often graphs do. The second place does not help much: it was changed for another reason, may have been a planned second step, and is a similar check of the same bid.
- **It can stop too early.** In the health rules, the graph held 19 of 54 links to rules that the text does not name. If one such link is all it takes, all three graphs miss it about 1 time in 4 if the sessions are independent, and more often if they share blind spots.
- **One can argue about whether the overlooked rule was wrong.** It names a `state` and does not say which one. The dependency holds either way: whether a builder is active depends on what the next block does first.
- **A model wrote what counts as the real reason, and a model judges it.** The place itself comes from the authors. The paths are published, so a person can check them.
- **The AI session that plans this knows the answer.** It uses the request of an older study, so it has little room to steer the result.
- **The two lists come from two versions of the text.** That is how it would be in real use, but the sections are not quite the same ones.
- **The agent sees only one folder.** A path that runs through a rule of an older version cannot be found.
- **Half is a choice.** It is fixed before the run, and the lengths are published.
- **One model makes the graphs.** A person, or a better skill, could link more.
- **Only links between rules are tested.** A sentence that says what a rule assumes is another idea. The request forbids new words, so it cannot show up here. It needs no graph either, and would be a study of its own.

## What is published

This page, the requests, the settings, the scripts and the limits are published before the sessions. Afterwards, we publish the three annotated copies, the full logs, the paths, the judge's answers, any surprises and the result, also if no graph leads there. Lines on the use of the Claude subscription are left out of the logs.

The place is not kept secret until then, because study 03 has already published it. A session that fetches it does not count.

The specification is in the public domain (CC0), so the annotated copies can be published.

## Checked before the lock

No model ran for this.

- **The reader of the annotated copies.** On the published copy of the health rules, it finds the same 993 nodes with the same lines, and the same links, as the script of `annotation-fidelity/01`.
- **A copy with a known path.** A script annotated three sections of the specification. The scorer finds the path, its two steps and the right number of sections, also if an ID exists twice.
- **The sandbox.** It hides this repository, the home folder, the clones and the history. The task folder holds no word that exists only after the change.
- **A dry run** with faked sessions went through every step after the sessions, the judge's sheet and the verdict included. A faked leak was noticed.

**Why it was locked twice.** The first version of `make_case.py` broke a rule of this page at one spot: a whole new section below "Withdrawal prefixes" made the table row above it a start, because that section had also changed for another reason. This was found and corrected before any session. The limits did not change.

## How to run it

```bash
S=graph-usefulness/04-blind-links
python3 -m unittest discover -s $S/tests
python3 $S/scripts/study.py check    --work W --repo G --prosedag P --tool T --claude C
python3 L freeze $S
python3 $S/scripts/study.py sessions --work W --repo G --prosedag P --tool T --claude C --token-file F
python3 $S/scripts/study.py judge    --work W --repo G --tool T --claude C --token-file F
python3 $S/scripts/study.py collect  --work W --repo G --tool T --token-file F
python3 L verify $S
```

W is a folder outside the repository, G a git clone of the specification, P one of proseDAG, T a Python environment with proseDAG 0.4.1, C the Claude Code program, version 2.1.355, F a file with its login, and L the `ledger.py` of study-folio 0.4.0. `--limit 1` runs only the first session. T has to work under another path, so make it with `uv venv --relocatable`. The tests need nothing else. The scripts use parts of `annotation-fidelity/01`, which is finished.
