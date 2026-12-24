# One seeded defect: CLI against reading the files

**Archived record, not frozen** (the `README.md` at the top of the record says why). The runs took place on 2026-11-26 and 2026-11-27.

## Question

On annotated Markdown with one seeded structural defect, does Sonnet with the proseDAG CLI find at least 20 points more of the defects than Sonnet with only the files, with no more false reports?

## Answer

**No.** Sonnet found 77 of 77 defects in the headline set with the CLI, with only the files, and with a general shell. The margin is 0 points and 20 were needed, so the verdict is `FALSIFIED`.

Two of the other three checks held. The third, on false reports, depends on which clean documents count:

| Clean documents counted | False reports with the CLI | False reports with only the files | Check (at most 5 points more) |
|---|---|---|---|
| The 10 large ones, as the method written before the run says | 1 of 10 | 0 of 10 | Fails, 10 points |
| All 16, as the scorer does | 1 of 16 | 1 of 16 | Passes, 0 points |

`score_study.py` counts all 16, so it reports this check as passed. The verdict is `FALSIFIED` either way, because the margin check fails.

## Setup

`TOPIC.md` in the parent folder explains the kinds of defect and what a cycle through nesting is.

- **Documents:** 163 variants of 20 annotated documents, 147 with one seeded defect and 16 clean.
- **Headline set:** the 77 variants of the larger documents that have a defect the CLI can detect.
- **Prompt:** it names the kinds of defect to look for, but not which one was seeded.

| Arms | Tools | Role |
|---|---|---|
| `sonnet_files_only`, `sonnet_cli` | read and search files; the same plus the CLI | Decide the verdict |
| `sonnet_shell` | read and search files plus a general shell | Shows whether any shell would do |
| `sonnet_files_only_repeat`, `sonnet_cli_repeat` | as the first two, 2 more trials on 32 variants | Run-to-run variation |
| `haiku_files_only`, `haiku_cli` | as the first two | A weaker model |

## What was fixed before the results

The thresholds in `study.json` were set on 2026-11-21, before the 12 larger test documents existed. The 8 small documents are older: they are proseDAG's own samples.

1. Recall with the CLI is at least 20 points higher, with p under 0.05.
2. False reports on clean documents are at most 5 points higher.
3. At least 90 % of the defects found with the CLI come with valid evidence, such as the full cycle.
4. Recall on removed premises is at most 10 points lower.

The rule was set for Sonnet only. The Haiku and repeat arms do not affect the verdict.

## Predictions written before the run

These were written on 2026-11-26, before the first session. A small pilot came first. In it, Sonnet without the CLI had already found 7 of 7 defects in larger documents.

| Prediction | Result |
|---|---|
| The claim is more likely to fail than to hold | Held: it failed |
| Sonnet without the CLI finds 80 to 95 % of the headline set | Missed: 100 % |

## Results

| Arm | Headline set | All documents | Removed premise | Clean documents with a false report | False entries on defective documents |
|---|---|---|---|---|---|
| `sonnet_files_only` | 77/77 | 116/117 | 7/30 | 1/16 | 19 |
| `sonnet_cli` | 77/77 | 117/117 | 11/30 | 1/16 | 4 |
| `sonnet_shell` | 77/77 | 114/117 | 6/30 | 2/16 | 51 |
| `haiku_files_only` | 76/77 | 106/117 | 3/30 | 5/16 | 74 |
| `haiku_cli` | 77/77 | 116/117 | 2/30 | 1/16 | 23 |

In the repeats, both arms found 28 of 28 in the headline set.

These points were noticed after the results, so they are leads and not findings:

- Over all documents, Haiku found 106 of 117 defects without the CLI and 116 with it (p = 0.002).
- Haiku without the CLI missed 9 cycles, and all of them run through nesting.
- On the small documents, agents without the CLI made more false entries. On the larger ones they made slightly fewer. The table below counts entries on documents with a defect. Much of the difference comes from one small document, `argument`: 16 of Sonnet's 17 entries and 34 of Haiku's 60.
- Most of these false entries misread nested list items. This rests on notes made while reading the reports, not on the score.
- Recorded cost per Sonnet session was $0.112 with the CLI and $0.139 with only the files.

| False entries on defective documents | Larger documents | Small documents |
|---|---|---|
| `sonnet_files_only` | 2 | 17 |
| `sonnet_cli` | 4 | 0 |
| `haiku_files_only` | 14 | 60 |
| `haiku_cli` | 20 | 3 |

## Versions

| Item | Used in these runs |
|---|---|
| Models | Sonnet 5.5 (`claude-sonnet-5-5`), Haiku 5.5 (`claude-haiku-5-5`) |
| Effort | Not recorded. The harness set no effort level, so either Claude Code's default or a setting of the container applied. |
| Claude Code | Headless mode in a cloud container. A pilot on 2026-11-23 used 2.1.330; the version in these runs was not recorded. |
| proseDAG | Pre-alpha, a build that is not public. It predates the public v0.1.0 release of 2026-12-23, which contains later changes. All runs of the CLI studies used the same product code. |

## Limits

- Recall was at the ceiling, so this test could not separate the arms.
- The prompt tells the agent what to look for. Study 02 asks a more natural question.
- The small document `adr-agent-transduction` says "0 cycles, 1 orphan" in its own header, even in the versions with a seeded cycle. This may mislead an agent. Two of the 9 cycles that Haiku missed are in this document. It is not in the headline set.
- The raw session logs are lost. Costs, tool counts and the check that each session kept to its allowed tools are as recorded.
