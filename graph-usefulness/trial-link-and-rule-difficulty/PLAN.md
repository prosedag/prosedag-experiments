# Which links are hard to find, and which rules are hard to judge?

## In plain words

**Question.** Somebody changes one rule in a handbook, and another rule is now wrong. An AI agent has to find this other rule, and to see that it is wrong. Which of the two steps fails more often? The trial makes nine changes to an invented handbook. The rules that become wrong are of three kinds: a list that is no longer complete, a number that no longer fits, and a statement about what is already done at some moment.

**Result.** None yet. This is a plan, and no agent has run. The guess is that a small model gets about 6 of 9 right and a larger one about 8. Lists should be the easiest, and statements about a moment the hardest.

**What to do.** Nothing yet. The next step is to write the handbook. It starts as a list of rules and of what depends on what, so the right answers are known from the start. If agents miss rules of one kind, more tests of that kind are worth making in this way. If they get nearly all of them right, tests like these are too easy to be useful.

## Status and details

Status: **planned**, 2026-12-26.

In earlier studies, an agent tried to add the links to documents that somebody else had written. It added [43.6 % of the needed ones](../../annotation-fidelity/01-needed-links/STUDY.md). This trial goes the other way: the links come first, and the text is written from them.

[proseDAG](https://github.com/prosedag/prosedag) holds only the structure: rules, links, and values such as `> [meta: max_days] 60`. It does not calculate. A script in this folder reads its JSON export and works out which rules are wrong after a change.

**Question:** an agent gets the handbook after a change, and the change. It has plain tools and no links. Does it miss places because it does not find them, or because it finds them and judges them wrongly?

## Two kinds of difficulty

[PARAMETERS.md](../../PARAMETERS.md#words-that-the-request-has-to-define) keeps two things apart: a rule *depends on* another one, and a rule *is affected* by a change. To see the first, the agent has to find a link. To see the second, it has to judge a rule.

The examples are about a shop and are not used in the trial.

| Link | Meaning | Example | Expected |
|---|---|---|---|
| **Written out** | The rule names the other place | "Four days after the delivery time in section 2, customers can complain" | easy |
| **No shared words** | The rule depends on the other place, but shares no telling word with it | Delivery takes 3 days. Elsewhere: "Flowers are cut on Monday and are with the buyer by Thursday" | medium |
| **Lacks the new thing** | The change adds something, and the rule still speaks only of the old ones | The shop now also takes payment by invoice. Elsewhere: "Refunds go back to the card or the voucher" | hard |

| Rule | Meaning | Example | Expected |
|---|---|---|---|
| **List** | It names all members of a group | "Refunds go back to the card or the voucher" | easy |
| **Number** | It gives a value that follows from another value | "within 90 days in total" | medium |
| **State** | It says what holds at a stated moment | "When the parcel leaves the store, the order is already paid" | hard |

**Why this order.** The evidence is thin, mostly one or a few sessions for each case.

- **Written out:** a search for the name or number leads to it. But when an agent had to add such links to a whole set of documents, it added [79.9 %, after 100 % in the pilot](../../annotation-fidelity/01-needed-links/STUDY.md). A part of the gap came from how it chose to write them.
- **No shared words:** in [study 02](../02-right-links/STUDY.md#result-of-the-pilot), two models found all 12 places that a search script did not find. But they were asked for one kind of conflict, in one document.
- **Lacks the new thing:** in the [trial on unasked edits](../trial-unasked-edit/PLAN.md#result), an agent overlooked such a place even with a reminder. It had searched for the new thing, and the page did not mention it. When asked directly, [an agent found it](../trial-plain-agent/PLAN.md#result).
- **List:** in the [trial on stale lists](../trial-stale-lists/PLAN.md#result), an agent repaired 10 of 11 and reported the last one.
- **Number:** it takes one step of arithmetic. In the only similar case, an agent [found the outdated time limit](../trial-plain-agent/PLAN.md#result) when asked.
- **State:** in [study 05](../05-place-or-reason/STUDY.md#structure-and-validity), three sessions saw the dependency, and none called the overlooked rule wrong. That rule does not say which moment it means. Here every rule does, so this kind should be easier than there.

### Expected result

Written before the handbook, the cases and any session, by Claude Opus 5.6. The numbers are in [expected.json](expected.json). They are guesses and not measurements.

Each cell gives the expected share of sessions that find the place **and** judge it rightly, for Haiku / Sonnet:

| | List | Number | State |
|---|---|---|---|
| **Written out** | 92 / 97 % | 87 / 96 % | 68 / 84 % |
| **No shared words** | 76 / 90 % | 72 / 89 % | 56 / 78 % |
| **Lacks the new thing** | 71 / 88 % | 68 / 87 % | 52 / 76 % |

Over nine cases, this is 6.4 right answers for Haiku and 7.9 for Sonnet. Haiku is expected to find 7.6 of the nine places, and Sonnet 8.4. So most of Haiku's misses are expected in finding, and only for states in judging.

**Each case gets its own guess too,** once it is written and before the first session, because a case can be easier than its kind. It goes into `expected.json` under `cases`. The owner of this repository can add a second guess, made without looking at the first.

### Kinds that are left out

They may be the hardest ones. A good result in this trial says nothing about them.

| Kind | Expected | Why it is not in the trial |
|---|---|---|
| A condition that the text does not state, such as the moment in [the Ethereum case](../../TERMS.md#the-ethereum-case) | hardest | No program can settle the right answer |
| A rule whose purpose or wording has to be judged ("still works as a filter") | hardest | The same |
| A rule two or more steps from the change | unknown, not tested so far | It comes later. First it has to be clear what one step does |
| Ten or more scattered places | unknown, not tested so far | The same |

## The handbook and the cases

**One invented handbook,** so that no model knows it: about 15 pages and 100 KB of plain Markdown. The planned rules are a small part of it.

1. The rules are written as a proseDAG graph, with the values and states as metadata.
2. A model writes the pages from it. The rules get their final wording here, and the text around them must not touch their subjects.
3. The agents get the clean export (`prosedag export --format markdown`), without types, links and values.

**Nine cases,** one for each pair of a link and a rule. Each one is a separate change to the same handbook. It has

- **one target:** a rule that depends on the changed one and is now wrong
- **one rule that still holds:** it depends on the changed one too, and is right after the change. Without it, an agent could call everything wrong and look good.

**Three harmless changes,** one for each kind of rule. Rules depend on the changed one, and all still hold.

Each change touches one page. No target stands on that page.

### The right answers

| Question | Where the answer comes from |
|---|---|
| Which rules depend on the changed one? | The planned graph |
| Which of them are now wrong? | The script. It compares numbers, members of groups and states before and after |

**A place that lacks the new thing** depends on the group, and the group holds its members. `prosedag diff` does not name such a place when a member is added ([#269](https://github.com/prosedag/prosedag/issues/269)). So the script has to compare the members.

**The graph is the plan, and the text can differ from it.** A sentence can lose a planned link, or bring in one that nobody planned. So before any session:

- A model of another make, which has not seen the graph, reads the handbook and each change. It lists what depends on the changed rule and what is wrong now.
- Each difference from the plan is read against the text. Then the text is repaired, or the key.
- The [search script of study 01](../01-room-for-links/STUDY.md#the-kinds) runs on each case. It must not find a target of the kind "no shared words".
- A person reads all nine targets beside their changes.

A place that an agent names and the key does not have is judged after the run, without showing which model named it.

## What the agent is asked

The request gives the old and the new text of the changed rule and asks two separate questions, with the definitions of PARAMETERS.md:

1. **Which other rules depend on it?** A rule depends on another one if it could become wrong, or mean something else, when the other one says something else.
2. **Which of these are wrong now?** Yes, no or unsure, with the reason.

It says that there may be none. It does not name the kinds, and it does not say how to work.

## What follows from the answer

**Right** means that the agent names the target and calls it wrong, for the right reason. First, each model gets each of the 12 changes once.

| Right, of nine | What follows |
|---|---|
| 8 or 9 for both models | These kinds are too easy. Do not make tests this way for them. One last trial with many scattered places or longer chains, then drop the idea |
| 7 or fewer for a model | This model gets all 12 changes a second time. A case is **hard** for it if both sessions miss the target |

After a second round:

| Hard cases | What follows |
|---|---|
| At least two of the same kind of link, or of the same kind of rule | Write six more cases of that kind, before anything larger is planned |
| Anything else | The misses do not point to a kind. Write down what happened, and stop |

**If a model calls more than 3 of the 12 or more rules that still hold wrong,** its right answers count for little. Then the request is repaired first, and nothing above applies to this model.

A session that does not count gets one second attempt. If that fails too, the case is left out for this model, and the owner of this repository decides.

## Where a miss comes from

For each miss, the log shows which of these happened. This decides nothing by itself, but it is the main thing to learn.

| What happened | What was hard |
|---|---|
| The target was never on the agent's screen | finding the link |
| It was on the screen, and the agent did not name it | seeing the link |
| The agent named it and called it right, or was unsure | judging the rule |
| The agent called it wrong for another reason | judging the rule |

**The guess and the result stand side by side:** for each kind and each case, the expected share and what the sessions did. Two questions are answered in words. Was the order easy, medium, hard right on both scales? Which case was the biggest surprise? With three cases for each kind, a difference of one case means nothing.

## Setup

- **Haiku 5.5 and Sonnet 5.6,** effort `high`, as in [study 03](../03-missed-effects/STUDY.md).
- **Tools:** `Bash`, `Read` and `Write`, in bubblewrap with only the task folder. The sandbox is tested before the first run. The internet is open and logged. A session that opened the pages of this repository does not count.
- **The first session** is one easy case. Its log is read before the others start.
- **Pushed before the run:** this plan, the request, the scripts, `expected.json` with the guess for each case, and the SHA-256 hash of the key. **Pushed after it:** the graph, the handbook, the key and the logs.
- **Grading:** a script compares places and yes or no. Claude Opus 5.6 proposes a grade for the reasons, and the owner of this repository decides.

## Price

About 4 dollars at list price for the first 24 sessions, and as much again if both models need a second round. This is a guess from earlier sessions: Sonnet cost 0.07 to 0.64 dollars each, and Haiku 0.02 to 0.50. Writing and checking the handbook is not included.

## Weak points

- **One case for each pair.** A case can be hard for its own reasons, and not because of its kind.
- **Two hard cases can share a kind by chance.** Any two of the nine do so in half of all pairs. That is why the next step is only six more cases.
- **The handbook is invented.** Its rules are clearer than real ones, and planted mistakes were [found nearly always](../02-right-links/STUDY.md#result-of-the-pilot) so far. A good result does not carry over to real documents.
- **The agent is told that something may depend on the change.** In daily work, nobody asks.
- **Short enough to read in full.** An agent can read 100 KB. Then finding is easier than in a large collection.
- **The same model** makes the guess, writes the cases and proposes grades. It can make cases that fit its guess.

## To do before the first session

1. [ ] Write the graph, the nine cases and the three harmless changes.
2. [ ] Write the script that works out the wrong rules, with tests.
3. [ ] Write the pages and export them.
4. [ ] Check the text against the graph, as [above](#the-right-answers).
5. [ ] Write the request.
6. [ ] Add a guess for each case to `expected.json`.
7. [ ] Push what belongs before the run.
