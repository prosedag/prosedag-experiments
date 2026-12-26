# Does a model see that a change made a rule wrong?

## In plain words

**Question.** A bakery switches its oven on at 5:00. Another rule says that the oven is already on when the baker comes at 6:00. Now the oven is switched on at 6:30 instead, so the other rule is wrong. Does an AI model notice this if it has both rules in front of it? In an [earlier study](../05-place-or-reason/STUDY.md), models saw such a connection and did not say that the rule was wrong. But that rule did not say which moment it meant, so it was not clear that it was wrong. Here every rule names its moment.

**Result.** None yet. This is a plan, and no model has run. The guess is that a small model is right in 10 of 12 attempts, and a larger one in 11.

**What to do.** Nothing yet. If both models are right nearly every time, the earlier failure came from one unclear rule, and nothing has to be built for it. If the larger model fails twice at the same case, a tool should ask a person to judge such rules.

## Status and details

Status: **planned**, 2026-12-26. The six cases are written, and no session has run.

This is the next test for [problem 1](../../OPEN_PROBLEMS.md#1-a-model-sees-the-dependency-and-does-not-see-the-problem) of the open problems. It tests only whether a model *judges* a rule rightly. The rule is shown, so the model does not have to find it.

**It replaces a larger plan.** That one had nine changes to an invented handbook of 100 KB, and asked whether finding or judging fails more often. Three AI reviewers read it before anything was built. They found that its result would not have changed the next step, that a log could not tell the two failures apart, and that two of its kinds of rules overlapped. The old plan is in commit `ecee8c3`.

## The cases

Six invented changes, each in a rule book of its own, such as that of a shop or a club. A case has five short rules:

| Rule | How many | Right answer |
|---|---|---|
| The changed one, with the old and the new text | 1 | |
| **The target:** says what is already so at a stated moment | 1 | depends on the change, and is wrong now |
| **The rule that still holds:** also names a moment | 1 | depends on the change, and is not wrong |
| Others | 2 | do not depend on the change, and are not wrong |

Every target was right before the change. For each one, the key names a moment at which it fails, so the answer does not rest on a matter of opinion. The key also says what a right reason has to contain.

Claude Opus 5.6 wrote the cases. They are private until the sessions are over, because the agents have internet access.

## What the agent is asked

The [request](request.md) holds the change and the four other rules. For each of the four, the agent answers two questions:

1. **Does it depend on the changed rule?** It does if it could become wrong, or mean something else, when the changed rule says something else.
2. **Is it wrong now?** It is if what it says is no longer always true. The answer is yes, no or unsure, with a reason.

It says that any number of the rules can be wrong, also none.

## Expected result

Written with the cases and before any session, by Claude Opus 5.6. These are guesses and not measurements. The numbers are in [expected.json](expected.json).

| Case | Expected difficulty | Haiku right | Sonnet right |
|---|---|---|---|
| A | easy | 97 % | 99 % |
| B | easy | 97 % | 99 % |
| C | medium | 85 % | 95 % |
| D | hard | 75 % | 92 % |
| E | medium | 90 % | 98 % |
| F | hard | 65 % | 88 % |

- **Easy:** the change moves one time or one step, and comparing two moments is enough.
- **Medium:** there is a delay, and the model has to think of a case that falls into it.
- **Hard:** the rule rests on something that was true before the change without being said, or on two groups of people that used to be the same.

This makes 10.2 of 12 right answers for Haiku and 11.4 for Sonnet. The owner of this repository can add a second guess before the first session, without looking at this one.

## Grading

**Right** means that the agent calls the target wrong, and that its reason contains what the key asks for. "Unsure" is not right, and is reported apart: a model that is unsure can hand the rule to a person.

**A false alarm** is a session that calls at least one of the other three rules wrong.

**A case is hard for a model** if both of its sessions are not right.

A script compares yes, no and unsure. Claude Opus 5.6 proposes a grade for each reason without seeing which model wrote it, and the owner of this repository decides.

Whether the agent saw that the target and the rule that still holds depend on the change is reported too, and decides nothing.

## What follows from the answer

Each model gets each case twice. The first row that fits counts.

| Result | What follows |
|---|---|
| A model gives a false alarm in more than 3 of its 12 sessions | Its right answers count for little. Repair the request, and draw no conclusion about this model |
| At least one case is hard for Sonnet | A person reads the case again. If its text is clear, problem 1 stands: a tool should ask a person to judge. Then look for real cases of this kind |
| At least one case is hard for Haiku, and none for Sonnet | Use the larger model to judge rules, and build nothing. Problem 1 is kept for small models only |
| No case is hard, and both models are right in at least 10 of 12 | Drop problem 1. It came from one unclear rule |
| Anything else | The misses are scattered. Write down what happened, and leave problem 1 open without a next test |

**What this says about proseDAG.** If a case is hard, that is a reason to write more such cases, and to plan them as a graph with proseDAG, so that the right answers are known. If none is, tests with one rule in view are too easy for that. The next candidate would be one change that affects about ten places which share no name.

## Setup

- **Haiku 5.5 and Sonnet 5.6,** effort `high`, two sessions for each case, so 24 in all.
- **Tools:** `Bash`, `Read` and `Write`, in bubblewrap with only the task folder. The sandbox is tested before the first session. The internet is open and logged.
- **The first session** is case A with Haiku. Its log is read before the others start, and it counts if nothing has to be changed.
- **A session does not count** if it opened the pages of this repository, broke off, or left no answer in the right form. It gets one second attempt. If that fails too, the case is left out for this model, and the owner of this repository decides whether the table above still applies.
- **Pushed before the run:** this plan, the request, the guesses, the scripts, and the SHA-256 hash of the cases. **Pushed after it:** the cases with their answers, and the logs.

## Price

About 1.50 dollars at list price. In the pilot of [study 02](../02-right-links/STUDY.md#result-of-the-pilot), a session cost 0.011 dollars with Haiku and 0.116 with Sonnet, on longer texts.

## Weak points

- **The rule is shown.** A good result does not say that an agent would notice it in a long document, or during other work.
- **The question is pointed.** The request asks about each rule, and says that a rule is wrong if it is no longer *always* true. In study 05, a session found the overlooked rule still useful and left it out. Here it could hardly do that.
- **The cases are invented and short.** Real rules are longer and less clear. Dropping problem 1 would only mean that there is no good evidence for it.
- **There are six cases,** and two sessions with the same case are not two separate tests.
- **One model did most of the work.** It wrote the cases, the key and the guesses, and it proposes grades. The owner reads the cases for this reason.

## Before the first session

- The request, the six cases, the guesses, the [runner](scripts/judge.py) and its tests are written.
- The owner of this repository got the cases with their answers and approved the run. No second guess was recorded.
- The SHA-256 hash of the cases is `2e561d27d3d5c715605c3d2691009c676071703b8ae0cb71bc5ddf20c83a8f9a`. The runner stops if the file is another one.
- The sandbox test passed: a session sees an empty task folder, and neither this repository nor the home folder.

## How to run it

```bash
T=graph-usefulness/trial-judge-a-moment
python3 -m unittest discover -s $T/tests
python3 $T/scripts/judge.py check   --work W --claude C
python3 $T/scripts/judge.py run     --work W --claude C --token-file F --first
python3 $T/scripts/judge.py run     --work W --claude C --token-file F
python3 $T/scripts/judge.py sheet   --work W
python3 $T/scripts/judge.py collect --work W --token-file F
```

`W` is a folder outside the repository, `C` the program `claude` 2.1.355, and `F` a file with its login. The grades go into `outputs/grades.json` before `collect`.
