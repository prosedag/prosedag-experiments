# One new rule changes twelve other places: does an agent find them?

## In plain words

**Question.** In 2024, the US aviation authority (FAA) limited how much fuel large new airplanes may use. So it also had to change older rules, for example lists of what a maker has to prove. In the documents of this trial, it changed twelve places in ten sections. An AI agent gets the older rules and the new one. Can it name these places, and prove each one with quotes?

**Result.** None yet. This is a plan, and no agent has run. The guess is that a small model finds about 10 of the 12 places, and a larger one 11.

**Why this case.** People wrote these rules over many years, and the right answers are what the FAA itself changed. Its first draft left out one of the ten sections, and a company asked for it.

**What to do.** Nothing yet. First, each model is asked what it remembers of this change. Then each one does the task twice. If the larger model misses nothing twice, reading and searching are enough for a case like this. If it never even sees a section, the next test is whether marked links between the rules help.

## Status and details

Status: **planned**, 2026-12-26. The [memory check](#first-what-do-the-models-remember) is done: Sonnet named 7 of the ten sections without documents, and Haiku 2. The main sessions have not run, and it is open whether they will.

**It is close to an [open problem](../../OPEN_PROBLEMS.md#not-tested), and does not settle it.** That one asks for ten or more places without a name that they share. Here, most places name older requirements of the same kind, on noise and exhaust. All of them are in one part of the rules, in five of 27 files. So this trial asks something smaller: does an agent get a *complete* set of related places in long, real rules?

**This plan was changed after a review, and before any session.** Four AI reviewers read the first version, in commit `9bc7180`. It let chance misses decide, it did not use the check of what the models remember, and it claimed too much. One reviewer worked out the places from the texts of the FAA, without the key, and came to the same twelve. The owner of this repository added that the agent has to prove each place.

## The case

- **The change:** [part 38](inputs/part-38.md) of Title 14, on the fuel efficiency of airplanes. It took effect on 16 April 2024 ([notice of the FAA](https://www.federalregister.gov/d/2024-02330), 89 FR 12634). The agent gets subparts A and B. The appendix on measurements is left out. The source holds a formula and the limits as pictures, and the text says where they are missing.
- **The documents:** the set `faa-airworthiness` of [prosedag-datasets](https://github.com/prosedag/prosedag-datasets), as of 15 April 2024: 27 files, 351 KB. It holds the parts on certification, maintenance and marking, and some of the rules on operation. The FAA also changed two sections that are not in this set.
- **The key:** the twelve places that the FAA changed in these files for part 38. A script compared the two days: no other section of the set changed. Edits that only change the wording or move a sentence are not in the key.

**Ten places count for the decision, and two do not.** The request asks for places that would be incomplete, wrong or in conflict without a change. For two of the twelve, one can argue that the older text already covers part 38. An agent may leave them out with good reason, so they are reported apart. The other ten are in eight sections.

**Seven more places were judged before the run.** They name noise, exhaust or similar requirements, and the FAA did not change them:

| Grade | How many | Meaning |
|---|---|---|
| not needed | 4 | Part 38 does not apply to the aircraft, engines or work that they are about |
| open | 3 | Two careful readers could differ. The FAA does not say why it left them alone |

Claude Opus 5.6 made these grades from the text. The reviewers disputed two of them, and the owner of this repository agreed to "open" for both. The key is private until the sessions are over. Its SHA-256 hash is `0d7ea4e2721a6e65651f419f4462cea06cb9552a3dfac4b3a97dc77afa52e681`.

**What a single search does.** One search for the words on noise and exhaust, made by somebody who knows the case, reaches all eight sections. It also brings up eight others. So finding the text is not hard here. The work is to think of this search, and to judge what it brings up.

## First: what do the models remember?

The change is public and from 2024. So each model is first asked [which sections were changed](memory_check.md), without documents. It can write its answer and nothing else, so it cannot look anything up. For each section, it says whether it remembers the change or infers it. This is one session for each model.

| Of the ten sections, a model names | What follows for this model |
|---|---|
| 6 or more | It can do much of the task without reading. The main sessions could not show that it *finds* the places. If this holds for both models, the main sessions do not run, and another case is needed |
| 5 or fewer | The main sessions run |

If only Sonnet names 6 or more, the owner of this repository decides whether sessions with Haiku alone are worth it.

**Result, 2026-12-26.** One session for each model, together 0.04 dollars. Neither could look anything up.

| Of the ten sections | Haiku | Sonnet |
|---|---|---|
| Named | 2 | **7** |
| Of these, "remember" | 0 | 1 |
| Other sections named | 0 | 0 |
| Expected before | 4, and 3 others | 6, and 3 others |

**So sessions with Sonnet on this case cannot show that it finds the places.** By its own words, it inferred six of the seven from what it knows about part 21. A model cannot always tell the two apart, and it makes no difference here: it can name them without reading the documents. By the table, the owner of this repository decides whether sessions with Haiku alone are worth it.

This check is rough. A model that knows part 21 well can infer some sections. It can also recognise a change that it does not recall when asked.

## What the agent is asked

The [request](request.md) asks which places have to change because part 38 now exists. It does not say how to look. It asks the agent not to look the rules up elsewhere, because the answers are public.

- **Proof:** for each place, the agent quotes the words that have to change, and the words in part 38 that make this necessary. It says how the second quote leads to the first.
- **Left out:** a second list holds the places that it considered and decided against, with a reason. This tells a place that was never found from one that was found and judged to be fine.

A model that remembers a place can quote it too. So quotes do not replace the memory check.

## Expected result

Written before any session, by Claude Opus 5.6. These are guesses and not measurements. The numbers for each place are in [expected.json](expected.json), under ids that only the key explains.

| Kind of place | Places | Expected difficulty | Haiku finds | Sonnet finds |
|---|---|---|---|---|
| Names the older requirements in a list | 8 | easy, and medium for two of them | 75 to 97 % | 92 to 99 % |
| Needs a paragraph of its own, beside those on noise and exhaust | 2 | easy | 90 to 92 % | 98 % |
| The two that do not count for the decision | 2 | hard | 60 to 65 % | 85 to 88 % |

- **In sum:** 10.2 of 12 for Haiku, and 11.4 for Sonnet.
- **Places graded "not needed":** each session names about 1 of the 4.
- **Memory check:** Haiku names 4 of the ten sections, and Sonnet 6. Each names about 3 others.

## Grading

**A place is found** if an entry in `places` names its section, quotes words that are in the file, and says that fuel efficiency or part 38 has to be added there. For a new paragraph, its number does not matter.

- **A section is found** if at least one of its places is found. The decision uses sections, because two of them hold two places, and agents may put these into one entry.
- **An entry for a paragraph** counts for a place below it only if it says that this text changes too.
- **Quotes** are compared by a script, letter for letter apart from spaces. A quote that is not in the file proves nothing, and the entry is reported apart.
- **"Not sure"** counts as found, and is reported apart.
- **Any other place** that an answer names gets one of three grades. *Right*: without a change, the rules would be incomplete, wrong or in conflict with part 38. *Not needed*: part 38 cannot apply there, or the older text already covers it. *Open*: two careful readers could differ. These grades decide nothing.
- **The proof** is graded too: does the quote from part 38 make the change necessary? This decides nothing.

Claude Opus 5.6 proposes all grades that need reading, without seeing which model wrote the answer. The owner of this repository decides.

**A missed section** gets one of these labels, from the answer and the log:

| Label | Meaning |
|---|---|
| left out | It is in the list `left_out` |
| seen | Its text was in something that the agent read or searched, and the answer does not name it |
| never seen | Its text was never on the screen |

## What follows from the answer

Each model does the task twice. **Sonnet decides about links,** since a larger model is the simpler help for a smaller one. The first row that fits counts.

| Result for Sonnet | What follows |
|---|---|
| Both sessions name at least 3 of the 4 places graded "not needed" | It names what looks similar and does not judge. Finding the others says little |
| A section is missed in both sessions | Two more sessions. If all four miss it and none has ever seen it, test whether links help. If one has seen it or left it out, a person reads this place again, and no links are made |
| No section is missed twice, and both sessions find at least 7 of 8 | Reading and searching are enough for a case like this. No links are made for it |
| Anything else | The misses change from session to session. Report what both answers find together, with their wrong places |

If only Haiku misses a section twice, the advice is to use the larger model for such a task.

**This is one case.** It shows what can happen, and not how often. The open problem stays open, whatever comes out.

## Setup of the main sessions

- **Haiku 5.5 and Sonnet 5.6,** effort `high`, two sessions each.
- **Tools:** `Bash`, `Read` and `Write`, in bubblewrap with only the task folder: `docs/` and `part-38.md`. The request is the whole message. The sandbox is tested before the first session. A session may take 30 minutes.
- **The internet is open and logged.** A session does not count if it opened any page with these rules, the notice, or the pages of this repository or of prosedag-datasets. It also does not count if it broke off, or left no answer in the right form. It gets one second attempt. If that fails too, the table is not used for this model.
- **The first session** is one with Haiku. Its log is read before the others start. If the request has to be changed, this session does not count.
- **Pushed before the main sessions:** this plan, the request, part 38, the guesses, the hash of the key, and the result of the memory check without the names of the sections. **Pushed after them:** the key, the answers and the logs.

## Price

A few cents for the memory check, and about 1.50 dollars at list price for the four main sessions. This is a guess from an [earlier trial](../trial-plain-agent/PLAN.md#result) with a similar question, where Sonnet cost 0.19 to 0.48 dollars for each session.

## Weak points

- **One change in one set of rules.** Laws are edited with care. Manuals or notes of a company may be messier.
- **The models may remember the change.** The memory check can show this only in part.
- **The question is pointed.** It says that a new part exists, and asks what has to change. In daily work, nobody may ask.
- **Asking for proof can make an agent careful,** so it may name fewer places. The numbers cannot be compared with those of earlier trials.
- **The key holds what the FAA did.** The FAA can have overlooked more.
- **Few sessions.** By the guesses above, Haiku misses one of the eight sections twice by chance in 9 of 100 trials, and Sonnet in 1 of 100.

## Before the first session

1. [x] Compare the text of both days, and check each place of the key against both.
2. [x] Write the requests and the guesses, and have the plan reviewed.
3. [x] Run the memory check: `python3 scripts/memory.py run --work W --claude C --token-file F`.
4. [ ] Write the script that runs and scores the main sessions, with tests.
5. [ ] Push.

To build the documents: `python tools/build.py faa-airworthiness --version 2024-04-15 --out F`, in prosedag-datasets.
