# Change review: "did my edit break anything?"

**Archived record, not frozen** (the `README.md` at the top of the record says why). The run took place on 2026-11-27.

## Question

Asked only "I just made this edit. Did it break anything?", does Sonnet with the proseDAG CLI find the seeded consequence of the edit more often than Sonnet with only the files?

## Answer

**Not measurably.** Sonnet found 77 of 77 with the CLI and 75 of 77 without it (p = 0.5). No pass or fail rule was set before the run, so the study is exploratory and its verdict is `INCONCLUSIVE`.

## Setup

`TOPIC.md` in the parent folder explains the kinds of defect and what a cycle through nesting is.

- **Input:** 109 edits to the larger documents of study 01. 77 seed a defect the CLI can detect, 22 remove a premise, and 10 are harmless.
- **Prompt:** the agent gets the edited documents and the diff. The request itself names no defect. The report format does list the possible classes, such as `cycle` and `missing_reference`, so the agent still gets a hint.
- **Credit:** the agent must report the consequence of the edit. Restating the diff does not count.

## Predictions written before the run

These were written on 2026-11-27, before the first session. Small pilots on other edits came first and informed them.

| Prediction | Result |
|---|---|
| CLI arm finds at least 74 of 77 | Held: 77 |
| Margin of 5 to 15 points for the CLI | Missed: 2.6 points |
| Removed premises are rarely found in either arm | Missed: 13 of 22 without the CLI, 15 of 22 with it |
| Structural false reports on at most 1 of 10 harmless edits per arm | Held: 0 in both arms |
| Other objections to harmless edits in at most 2 sessions per arm | Missed: 3 without the CLI, 6 with it |
| Fewer false entries than in study 01 on the same defective documents | Missed, there were more: 14 against 2 without the CLI, 13 against 4 with it |

## Reading the result

- For one edit with one consequence, searching for the edited names is usually enough.
- Both misses without the CLI are the same mistake: a valid new citation was reported as dangling, and the cycle it closed was not reported.
- False entries on defective edits were 14 without the CLI and 13 with it. Most were correct consequences that the answer key does not list, so this count overstates the errors. That judgement comes from reading the entries and is not part of the score.
- Recorded cost per session was $0.037 with the CLI and $0.060 without it.

## Versions

| Item | Used in these runs |
|---|---|
| Models | Sonnet 5.5 (`claude-sonnet-5-5`) |
| Effort | Not recorded. The harness set no effort level, so either Claude Code's default or a setting of the container applied. |
| Claude Code | Headless mode in a cloud container. A pilot on 2026-11-23 used 2.1.330; the version in these runs was not recorded. |
| proseDAG | Pre-alpha, a build that is not public. It predates the public v0.1.0 release of 2026-12-23, which contains later changes. All runs of the CLI studies used the same product code. |

## Limits

- One trial and one model.
- The report format names the defect classes, so this is not a fully open question.
- On the harmless edits, some sessions objected that the added citation was not supported by the text (3 of 10 without the CLI, 6 of 10 with it). Those objections are arguably fair and are not counted as structural false reports.
- The raw session logs are lost, so costs and tool counts are as recorded.
