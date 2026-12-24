# Two defects in one edit

**Archived record, not frozen** (the `README.md` at the top of the record says why). The runs took place on 2026-12-03.

## Question

When one edit seeds two structural defects, does an agent with the proseDAG CLI find more of them than the same agent with only the files?

## Answer

**Probably for Sonnet; not shown for Haiku.** No pass or fail rule was set before the runs, so the study is exploratory and its verdict is `INCONCLUSIVE`.

| Arm | Defects found | Edits with every defect found | Cycles through nesting found |
|---|---|---|---|
| `sonnet_files_only` | 83/90 | 38/45 | 12/16 |
| `sonnet_cli` | 89/90 | 44/45 | 16/16 |
| `haiku_files_only` | 88/90 | 43/45 | 14/16 |
| `haiku_cli` | 90/90 | 45/45 | 16/16 |

For Sonnet, p = 0.031 per edit but 0.070 per defect. For Haiku, p = 0.5 on both.

## Setup

`TOPIC.md` in the parent folder explains the kinds of defect and what a cycle through nesting is.

- **Input:** 45 edits with two seeded defects of different kinds and one harmless change, plus 10 edits with harmless changes only.
- **Prompt:** the same as in study 02.
- **Trials:** one per arm and edit.

## Predictions written before the runs

These were written on 2026-12-03, before the first session. A small pilot on other edits came first and informed them.

| Prediction | Result |
|---|---|
| Sonnet with the CLI finds at least 88 of 90 | Held: 89 |
| Sonnet without it finds 75 to 86 | Held: 83 |
| Haiku without the CLI finds 65 to 82, a larger gap than Sonnet's | Missed: 88, a smaller gap |
| At most 1 session per arm makes a structural false report on a harmless change | Missed: up to 6 sessions (explained below) |
| Fewer false entries with the CLI, on edits with defects and leaving out correct consequences | Missed: Sonnet 5 with it and 4 without, Haiku 2 and 2 |

## Reading the result

- Most misses without the CLI are cycles that close through nesting. The agent followed the new citation, saw no way back, and cleared it.
- According to notes made from the session logs, Haiku without the CLI usually read every document whole, while Sonnet mostly searched. This may explain why Haiku missed less. It may not work on larger documents.
- On edits with harmless changes only, Sonnet with the CLI made a structural false report in 3 of 10, against 1 of 10 without it. Most of these called a valid citation dangling, although the CLI had reported no problem. The test's unusual way of writing that citation inflates the number. Both remarks rest on notes made while reading the reports, not on the score.
- The "up to 6 sessions" in the predictions table counts more edits than the "3 of 10" above. All 55 edits contain a harmless change, and the 6 covers all of them. It comes from the original scorer, which is not included. The scorer in this folder counts only the 10 edits that have nothing but harmless changes.

## Versions

| Item | Used in these runs |
|---|---|
| Models | Sonnet 5.5 (`claude-sonnet-5-5`), Haiku 5.5 (`claude-haiku-5-5`) |
| Effort | Not recorded. The harness set no effort level, so either Claude Code's default or a setting of the container applied. |
| Claude Code | Headless mode in a cloud container. A pilot on 2026-11-23 used 2.1.330; the version in these runs was not recorded. |
| proseDAG | Pre-alpha, a build that is not public. It predates the public v0.1.0 release of 2026-12-23, which contains later changes. All runs of the CLI studies used the same product code. |

## Limits

- One trial per edit, so run-to-run variation is unknown.
- The larger documents only, from 58 to 166 nodes.
- The raw session logs are lost, so costs, tool counts and the notes on how agents read are as recorded.
