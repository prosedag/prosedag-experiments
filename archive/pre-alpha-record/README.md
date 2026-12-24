# Pre-alpha record

This folder keeps four finished experiments from November and December 2026. They tested a pre-alpha build of proseDAG, a command-line tool (CLI) that checks the structure of annotated Markdown, with Sonnet 5.5 and Haiku 5.5. They are a record of what was tried, and they can suggest what to test next. They are not evidence about the released versions.

| Study | Question | Result |
|---|---|---|
| `agent-cli-benefit/01-single-seeded-defect` | Does the CLI help find one seeded defect? | No gain: 77 of 77 with and without it. The rule was set beforehand, and the claim failed. |
| `agent-cli-benefit/02-change-review` | Does it help with "did my edit break anything?" | 77 of 77 with it, 75 of 77 without. Exploratory. |
| `agent-cli-benefit/03-two-defects-per-change` | Does it help when one edit causes two defects? | Sonnet: 89 of 90 with it, 83 of 90 without. Haiku: 90 and 88. Exploratory. |
| `annotation-comprehension/01-corrected-syntax-guide` | Does the corrected guide stop agents from calling nested nodes disconnected? | Sessions with the mistake fell from 12 to 0 of 50 for Sonnet, and from 33 to 1 of 50 for Haiku. Exploratory. |

## Why they are not frozen

The folders use a layout for frozen studies. In a frozen study, the files are locked, and the question and the pass or fail rule are fixed before the results exist. These folders were made after the results, so they are not locked. Only the first study had fixed its rule beforehand. The other three report `INCONCLUSIVE` because they had no such rule, whatever the size of the effect.

## Before you cite a number

- The build predates the public v0.1.0 release and differs from it.
- The effort level of the models was not recorded, and most raw session logs are lost.
- The larger test documents were written by an AI.
- The studies give dates for thresholds and predictions that were written before the results. The version history that proves this order is not public, so you have to take it on trust.
- Some remarks rest on notes made while reading the reports or logs. The studies say where. The notes are not included.

A new study should start fresh: real documents, a released version, a recorded effort level, saved logs, and a rule fixed first. It can name a result here as its reason, but should not build on the numbers.

Two open issues in this repository prepare such studies:

- [Issue #5](https://github.com/prosedag/prosedag-experiments/issues/5): right answers taken from real edits to real documents.
- [Issue #6](https://github.com/prosedag/prosedag-experiments/issues/6): scripts that seed known defects into real documents.

## Checking the record

The agents' reports, answer keys, prompts and scorers are in each study. To score a study, run `python score_study.py --study-dir .` inside its folder. It needs only Python and writes `outputs/score.json`.

The scorers here are shorter rewrites of the original one. All 1,681 scored sessions got the same scores from both. You cannot repeat that comparison from this copy, because the original scorer and its scores are not public.

## What is not included

- The full test documents. The answer keys quote only the lines that matter for each defect.
- The pilots.
- The working notes and the session logs. Most of the raw logs are lost.

In `outputs/raw_results.json`, `line` is the position of a session in the original record of its run.

## Licence

MIT, the same as proseDAG. See `LICENSE`.
