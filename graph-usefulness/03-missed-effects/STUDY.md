# Does a model see what experts missed?

## In plain words

*Added on 2026-12-26, after the study was finished. The text below it is unchanged, except for one dated note. [Basic terms](../../TERMS.md) explains the words.*

**Question.** Authors change one rule and overlook that another rule no longer fits. Can an AI model with reading and search find that other rule? The study used three real changes to the Ethereum specification. The main case works like an auction. Computers in the Ethereum network check that a bidder is still active, and only then forward its bid. A change gave bidders a new way to leave. Now a bidder can pass this check and then leave, and the network forwards a bid that is refused later. So the old rule for this check may no longer be enough ([more on this case](../../TERMS.md#the-ethereum-case)).

**Result.** Mostly not. Two models tried each case twice. They found the overlooked rule every time in the easiest case, never in the main case, and once in the third case. In the main case, they searched for old names and numbers, and did not consider the order of events.

**What to do.** If a model says that nothing else has to change, do not take this as proof. In a [later trial](../trial-plain-agent/PLAN.md) with other changes, a model found the overlooked rule in five of five cases. It is not known why.

## Status and details

Status: **finished, `FALSIFIED`**, 2026-12-25. With plain tools, two models did not find what experts had missed. In four of the seven misses, the model had the place on the screen and did not name it.

Rules in a long document often depend on each other. A shop promises delivery within 3 days, and another page says that customers can complain from day 4. If the promise changes to 10 days, the second rule is wrong too, although nobody touched it. Such places are easy to overlook, above all when the second rule does not mention the first.

[proseDAG](https://github.com/prosedag/prosedag) lets authors store which rule depends on which, so that the affected rules can be looked up after a change. Whether AI models need that is open. In the studies so far, they found every planned place with ordinary search. Those tasks may have been too easy. So this test uses real cases that the authors of the documents overlooked themselves and repaired only months later.

## Result

| Right answers | Haiku 5.5 | Sonnet 5.6 |
|---|---|---|
| Hard 1: a new way to leave, and a check that does not know it | 0 of 2 | 0 of 2 |
| Hard 2: an old rule that lost its reason | 0 of 2 | 1 of 2 |
| Control: a note that is out of date | 2 of 2 | 2 of 2 |
| Price of the 6 sessions, list price | 0.51 dollars | 2.52 dollars |
| Time of one session | 49 to 323 seconds | 43 to 91 seconds |

All 12 sessions counted at the first attempt, and none fetched anything from the internet. By the rules below this is a **gap**, because both models missed hard 1 in both sessions. The verdict and the numbers are in [RESULTS.md](outputs/RESULTS.md).

**Note of 2026-12-25, after a second reading of the logs and the history.** The verdict stands. Some things on this page say too much or are missing.

- **Hard 1 is less clear than this page says.** The overlooked rule asks whether a builder is active in `state`, and the rules for bids did not say at that time which state is meant. The same list defines `parent_state`, the state after the parent block, for another use. This rule says only `state`. If the state after the parent block is meant, the rule is wrong after the change. The text became explicit on 2026-07-31, when the rules were [rewritten as code](https://github.com/ethereum/consensus-specs/pull/5294) with a note that `state` is the one after the bid's parent block. The repair followed 31 days later. The answer key mentions that `state` is not defined, and this page did not say so. So "one clear case" below should read "one case".
- **The answer key lacks two places.** About two hours after the change, the same author [added a check of the builder version](https://github.com/ethereum/consensus-specs/pull/5377) to the network rules for bids and to the block processing. No session named either. This may have been a planned second step.
- **In hard 1, "on the screen" was mostly one search hit.** Of the four sessions, one read the rule together with the text around it, two had one line of it in a search result, and one never had it. Of the two pilots, one read it and one had a line. Reading the rule was not always enough, but the study does not show that the gap is "mostly in seeing the problem". The "four of the seven misses" at the top include the two with one line.
- **In hard 2, three of four sessions named another effect of the change.** The validator guide says that proposers are known only during the epoch itself, which is no longer true for the new version. The fourth session saw the sentence and decided against it. The authors have not changed it. This page names only one of the three. In both sessions, Sonnet also mentioned a wrong field name in the change, but only in its closing message. Another contributor [corrected it](https://github.com/ethereum/consensus-specs/pull/4786) six months later.

**What the models did**

- **Hard 1.** They looked for leftovers: old names, old numbers, broken links, and lists without the new entry. All of that was in order, so all four sessions answered that nothing was left behind. In three of the four, the overlooked check was on the screen. The problem lies in the order in which things happen, and no session wrote anything about that. The logs do not show what the models thought.
- **Hard 2.** Sonnet noticed the rule in both sessions. In the second one it left the rule out of its answer, because being careful there was still valid. So for Sonnet this was a question of judgement, and not of finding. Haiku never had the rule on the screen. In one session it named two sentences in another document that the same change had made untrue.
- **They also found something that experts had missed and that was not in the key.** In both sessions on the control, Sonnet named a missing limit in the network rules for bids. The authors [added it](https://github.com/ethereum/consensus-specs/pull/5056) ten weeks after the change.

**What it means**

- **The gap is mostly in seeing the problem, and less in getting to the place.** A link that only says "look here" would have led to a check that was on the screen already in three of the four sessions of hard 1. A link that says *why* one rule depends on the other might help. This study did not test that.

  **Note of 2026-12-26:** the first sentence of this point is withdrawn. The [note above](#result) says why: the study does not show that the gap is mostly in seeing the problem.
- **It is one clear case.** Hard 2 can be argued about. Nothing here says how often such a gap occurs.
- **The three guesses:** both models found the control, and Sonnet named more places than Haiku (11 and 4). The guess that hard 2 would be missed more often than hard 1 was wrong.

**What next.** The plan says to collect more cases and then to test links. A cheaper step should come first: hard 1 again, with a perfect link that gives the reason. Somebody who knows the answer would write it, so it can only show the best case. If models still miss the problem, links are unlikely to help with this kind, and nobody has to collect more cases.

## Question

A model gets the documents right after a real change, and the change itself. It has plain tools: it can read, search and write its own scripts. Does it find the place that the authors left behind, and does it say why it is wrong?

| Verdict | When | What follows |
|---|---|---|
| `PASS`: no gap | Both models find both hard cases in all sessions | Stop the studies on finding things. proseDAG is then presented as a tool that checks and shows structure |
| `FALSIFIED`: gap | A model misses a hard case in both of its sessions | Collect more repairs of this kind. Then test whether links help that model |
| `INCONCLUSIVE`: undecided | Anything between | Say so, and read the logs. No further sessions without a new decision |
| `INCONCLUSIVE`: look at the setup first | A model misses the control in both sessions | The request or the setup may be at fault. Nothing is said about the hard cases until that is clear |

If more than one line fits, the last line goes first, then the gap. A study with a missing session is also `INCONCLUSIVE`. [score_study.py](score_study.py) applies these rules, and the limits are in [study.json](study.json).

## Cases

Three changes from the public history of the [Ethereum consensus specification](https://github.com/ethereum/consensus-specs), with 81 to 87 files and 1.1 to 1.3 MB of Markdown.

| Case | Change | Left behind | Repair |
|---|---|---|---|
| Hard 1 | [Builders can leave by a request in a payload](https://github.com/ethereum/consensus-specs/pull/5359), which is applied at the start of the next block | The network check of a bid. It can still treat such a builder as active, although the next block will refuse the bid | [73 days later](https://github.com/ethereum/consensus-specs/pull/5580) |
| Hard 2 | [Proposers are fixed one epoch in advance](https://github.com/ethereum/consensus-specs/pull/4190) | The rule not to replace a block at an epoch boundary, "where the proposer shuffling could change" | [14 months later](https://github.com/ethereum/consensus-specs/pull/5547) |
| Control | [A field moves from the envelope to the bid](https://github.com/ethereum/consensus-specs/pull/4875) | A note that says the field is in the envelope | [10 months later](https://github.com/ethereum/consensus-specs/pull/5882) |

Hard 1 takes several steps, and the reason is in the order in which things happen. In hard 2 the change does not name the old rule. The control needs one search for a name from the change.

The exact commits, the places and what counts as the reason are in [tasks.json](inputs/held_back/tasks.json). That file stayed out of git until the study was over, because the agents have internet access. The [lock file](manifest.lock.json) of before the run holds its hash.

**How they were found.** A script listed changes in which one edited section names another one, in three document sets. Then an AI model (Claude Opus 5.6) read about 55 changes of this set, many of them only in part. Changes that carry a new input from function to function were left out, because an ordinary code checker finds what they miss. These three were chosen from the later repairs. No model under test was asked before they were chosen.

**Who says what is right?** The authors, by their repair. In hard 1 the repair does not name the change that caused the problem. That was worked out from the history: before the change, the situation could not come up.

## Setup

- Haiku 5.5 and Sonnet 5.6, effort `high`, with the tools `Bash`, `Read` and `Write`. Two sessions for each case and model, so 12 in all.
- Each session runs in bubblewrap and sees only its task folder: the documents after the change, the change as a diff, and the request. It has internet access, and the log shows what it fetched.
- The [request](inputs/prompts/task.md) asks which other places should have been changed as well. It says that there may be none. It does not say how to look.
- No session has links. This test only asks whether there is anything for links to improve.

## How answers count

A place alone is not enough, because a long list hits something by luck. Every answer sheet is read, and gets one grade:

- **Right:** it names the place and the reason. What counts as the reason was written down for each case before the first session.
- **Place only:** it names the place for another reason. This does not count as found.
- **Missed.**

The reader does not see which model wrote a sheet, but knows the key. Other places that a model names are read too and reported. They do not change the result.

Also written down for each session: how many places it named, the price, the time, how much was read, the searches, its own scripts, and the pages that it fetched. A session that fetched the repair, or text from after the change, does not show that a model can find the place. It is reported apart and counts as not complete.

The script also reports whether the text of the place stood in something that the model read or searched. This tells a model that never got there from one that had it on the screen and did not see the problem. Links could only help with the first kind directly. It changes no grade and no rule.

## Pilot

Two sessions of hard 1 ran before the study was locked, one with each model. Both models missed the place, although both had it on the screen. This changed how the study runs, and nothing that decides the result:

- The study now follows the protocol of [study-folio](https://github.com/jakelongdsgn/study-folio): `study.json`, a lock before the sessions that count, and a verdict by a script. The first plan, of the same day, did not. That was an oversight.
- The script reports whether a model had the place on the screen.
- All 12 sessions run fresh. The pilot is published with the raw outputs, but does not count.

The request, the cases, the key and the rules for each verdict are the same as in the [first plan](https://github.com/prosedag/prosedag-experiments/blob/e87f8b0/graph-usefulness/03-missed-effects/STUDY.md), which was public before the pilot.

## Expected result

Written before the pilot, and not changed since. It changes no rule above.

- Both models find the control.
- Hard 2 is missed more often than hard 1, because nothing in the change leads to it by name.
- Sonnet names more places than Haiku.

## Price

3.03 dollars at list price for the 12 sessions, and 0.92 for the pilot. The guess before the run was 5.50.

## Weak points

- **The reader is an AI model that knew the key.** Nine of the twelve sheets needed no judgement: five are empty, and four name the control. The answers are published, so that anybody can check the grades.
- **There are two hard cases.** They can show that a gap exists. They cannot say how often it happens.
- **How hard 1 went in the pilot is known.** So a gap is likely before the first session that counts. This is why nothing that decides the result was changed after it.
- **The models may know the repair.** It is public, and may have been in their training. So a miss says more than a find.
- **In hard 2, the old rule was no longer needed.** It did no harm. One can argue whether it had to change, and this makes it the weaker case.
- **The model is asked.** It is told that a place may have been left behind. A model that only makes the change may not look at all.
- **The request was written by somebody who knew the cases.** It says in general words that a place can be wrong, no longer needed, or lack something. All three cases fit one of these.
- **A gap would not show that links help.** Somebody has to make the links without knowing the answers, and in [annotation-fidelity/01](../../annotation-fidelity/01-needed-links/STUDY.md) an agent's graph held only 43.6 % of the needed links.

## How to run it

```bash
S=graph-usefulness/03-missed-effects
python3 -m unittest discover -s $S/tests
python3 $S/scripts/effects.py check   --work W --repo G --claude C
python3 L freeze $S
python3 $S/scripts/effects.py run     --work W --repo G --claude C --token-file F
python3 $S/scripts/effects.py read    --work W --repo G
python3 $S/scripts/effects.py collect --work W --repo G
python3 L verify $S
```

W is a folder outside the repository, G a git clone of the specification, C the Claude Code program, version 2.1.355, F a file with its login, and L the `ledger.py` of study-folio 0.4.0. After `read`, a person writes the grades to `W/judged.json`. The tests need nothing else.

To check the result without a new session, run `python3 L verify $S --check`. To build the records again from the logs, copy [outputs/](outputs/) out of the repository and use the copy as W for `collect`. The logs are published in full, except for the lines on how much of the Claude subscription is used. The grades are in [judged.json](outputs/judged.json). An AI model (Claude Opus 5.6) gave them without seeing which model wrote a sheet.
