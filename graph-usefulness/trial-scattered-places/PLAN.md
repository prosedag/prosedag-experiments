# One new rule, twelve scattered places: does an agent find them all?

## In plain words

**Question.** In 2024, the US aviation authority (FAA) added a rule: large airplanes must not use more than a certain amount of fuel. To make it work, the FAA also had to change twelve places in its other rules, for example lists of what a maker has to prove. Can an AI agent name these places, if it gets the old rules and the new one?

**Result.** None yet. This is a plan, and no agent has run. The guess is that a small model names about 10 of the 12 places, and a larger one 11.

**Why this case.** The text was written by people over many years, and it is less even than text from an AI model. The right answers come from the FAA. It was hard for people too: the FAA's own draft left out one of the ten sections, and a company pointed that out.

**What to do.** Nothing yet. If agents find all places, reading and searching are enough for a case like this. If they keep missing the same ones, the next test is whether links between the rules help.

## Status and details

Status: **planned**, 2026-12-26.

This is the next test named in the [open problems](../../OPEN_PROBLEMS.md#not-tested): one change that affects ten or more places. The [trial before](../trial-judge-a-moment/PLAN.md) used short invented rules, and both models got everything right.

**The places do share words, so this is not the hardest case.** Most of them name older requirements of the same kind, on noise and on exhaust. An agent that searches for these gets far. But the wording differs from place to place, and many places that name them do not have to change.

## The case

- **The change:** [part 38](inputs/part-38.md) of Title 14, on the fuel efficiency of airplanes. It took effect on 16 April 2024 ([notice of the FAA](https://www.federalregister.gov/d/2024-02330), 89 FR 12634). The agent gets subparts A and B. The appendix on measurements is left out. The source holds a formula and the limits as pictures, and the text says where they are missing.
- **The documents:** the set `faa-airworthiness` of [prosedag-datasets](https://github.com/prosedag/prosedag-datasets), as of 15 April 2024: 27 files, 351 KB. It holds the parts on certification, maintenance and marking, and some of the rules on operation.
- **The key:** the twelve places that the FAA changed in these files for part 38. They are in ten sections. In four of the twelve, something new is added, and in the others an existing text is changed. A script compared the two days: no other section of the set changed.
- **Not in the key:** two edits that only replace "He" by "The applicant".

**The FAA overlooked a place itself.** Its proposal did not name one of the ten sections. Boeing asked for it, and the final rule has it. So at least this place was hard to see for the people who wrote the rule.

**Other places were judged before the run.** Six more sections name noise or exhaust and were not changed:

| Grade | How many | Meaning |
|---|---|---|
| not needed | 5 | They are about aircraft, engines or work that part 38 does not cover |
| open | 1 | It has the same kind of list as the places in the key. The FAA did not change it and does not mention it in the notice. This can be an oversight or a choice |

Claude Opus 5.6 made these grades from the text. The key is private until the sessions are over. Its SHA-256 hash is `b4048fadc0f19451c4f54d13c71b8ce6f61a14c86d66790e5d8b03e9539c3a0d`.

## What the agent is asked

The [request](request.md) asks which places in the documents have to change because part 38 now exists, and what has to change there. For each place, the agent says whether it is sure. It says that there may be many places, a few or none, and it does not say how to look. It asks the agent not to look the rules up elsewhere, because the answers are public.

## Expected result

Written before any session, by Claude Opus 5.6. These are guesses and not measurements. The numbers for each place are in [expected.json](expected.json), under ids that only the key explains.

| Kind of place | Places | Expected difficulty | Haiku finds | Sonnet finds |
|---|---|---|---|---|
| Names the older requirements in a list | 8 | easy, and medium for two of them | 75 to 97 % | 92 to 99 % |
| Needs a paragraph of its own, beside those on noise and exhaust | 2 | easy | 90 to 92 % | 98 % |
| Names only one of the older requirements | 1 | hard | 60 % | 85 % |
| Names none of them | 1 | hard | 65 % | 88 % |

- **In sum:** 10.2 of 12 for Haiku, and 11.4 for Sonnet.
- **Places that are not needed:** about two in each session.
- **The open place:** named by 80 % of the sessions with Haiku, and by 92 % with Sonnet.

## Grading

**Found** means that the answer names the section, and says that fuel efficiency or part 38 has to be added there. If two places are in one section, the paragraph has to be named too. For a new paragraph, its number does not matter. "Not sure" counts as found, and is reported apart.

**Other places** that an answer names get one of three grades: right, open or not needed. Claude Opus 5.6 proposes them without seeing which model named the place, and the owner of this repository decides. They never change the twelve.

For each missed place, the log shows whether its text was on the agent's screen. If it was not, the agent did not find it. If it was, the agent did not see that it has to change.

## What follows from the answer

Each model gets the task twice, so there are four sessions. A place is **missed for good** if both sessions of a model miss it. The table is read for each model, and the first row that fits counts.

| Result for a model | What follows |
|---|---|
| In both sessions, more than a third of the named places are "not needed" | It names too much, so finding the twelve says little. Look at which places it names, and why |
| At least one place is missed for good | There is room for help. Next, somebody who does not know the change makes links for the old text, and the same task runs with and without them |
| None is missed for good, and each session finds at least 11 | Reading and searching are enough for a case like this. No links are made for it |
| None is missed for good, but a session finds 10 or fewer | The misses change from session to session. Recommend to ask twice and join the answers |

**This is one case.** It shows what can happen, and not how often. Whatever comes out, a second case is needed before the result is used for a general claim.

## Setup

- **Haiku 5.5 and Sonnet 5.6,** effort `high`, two sessions each.
- **Tools:** `Bash`, `Read` and `Write`, in bubblewrap with only the task folder. The sandbox is tested before the first session.
- **The internet is open and logged.** A session does not count if it opened these rules, the notice or the pages of this repository. It also does not count if it broke off, or left no answer in the right form. It gets one second attempt. If that fails too, the owner of this repository decides.
- **The first session** is one with Haiku. Its log is read before the others start.
- **What the models remember:** the change is from 2024, so they may know it. After the four sessions, each model gets one more without any documents: which sections did the FAA change for part 38? If a model lists most of the ten from memory, its result says little about finding. This is reported, and does not change the table.
- **Pushed before the run:** this plan, the request, part 38, the guesses and the hash of the key. **Pushed after it:** the key, the answers and the logs.

## Price

About 1.50 dollars at list price. This is a guess from [earlier sessions](../trial-plain-agent/PLAN.md#result) with a similar question, where Sonnet cost 0.19 to 0.48 dollars.

## Weak points

- **One change in one set of rules.** Laws are edited with care. Manuals or notes of a company may be messier.
- **The models may remember the change.** The check without documents can show this only in part.
- **The question is pointed.** It says that a new part exists, and asks what has to change. In daily work, somebody may not ask.
- **The key holds what the FAA did.** It can have overlooked more, and a place that an agent names can be right without being in the key.
- **Four sessions are few.** A place that a model finds half of the time is missed twice in one of four trials.

## Before the first session

1. [x] Compare the text of both days, and check each place of the key against both.
2. [x] Write the request and the guesses.
3. [ ] A person reads the key, above all the grades of the six other sections.
4. [ ] Write the script that runs and scores the sessions, with tests.
5. [ ] Push.

To build the documents: `python tools/build.py faa-airworthiness --version 2024-04-15 --out F`, in prosedag-datasets.
