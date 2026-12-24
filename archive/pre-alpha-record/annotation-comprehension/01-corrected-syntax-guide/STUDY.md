# Does the corrected syntax guide stop a common misreading?

**Archived record, not frozen** (the `README.md` at the top of the record says why). The runs took place on 2026-12-10 and 2026-12-11.

## Question

Does the corrected syntax guide alone stop agents from calling a nested node disconnected?

In proseDAG, an unindented list after a declaring paragraph belongs to that paragraph. The old guide did not say so correctly, and agents reported those list items as disconnected.

## Answer

**The misreading almost disappeared with the corrected guide.** No pass or fail rule was set before the runs, so the study is exploratory and its verdict is `INCONCLUSIVE`, although the difference is large.

| Arm | Sonnet: sessions with the misreading | Haiku: sessions with the misreading |
|---|---|---|
| `old_guide` | 12/50 | 33/50 |
| `new_guide` | 0/50 | 1/50 |
| `new_guide_new_prompt` | 0/50 | 0/50 |

Old against new guide, Fisher's exact test: p = 0.00023 for Sonnet and p = 1.7e-12 for Haiku. `primary_score` is the share of sessions without the misreading, so higher is better.

Other false reports did not disappear. With the new guide, Sonnet still made false reports in 5 of 50 sessions, against 22 of 50 with the old guide. Those 5 sessions hold 30 false entries, and all of them claim a cycle that does not exist.

## Setup

- **Documents:** five short annotated documents with no seeded defect, 10 trials each. Every reported defect is false.
- **Tools:** files only. No session had the CLI.
- **Prompt:** `old_guide` and `new_guide` use the same prompt. `new_guide_new_prompt` also restates the corrected rule in the prompt.

## Predictions written before the runs

The first round was written on 2026-12-04, for the `old_guide` and `new_guide_new_prompt` arms. For the new guide with the new prompt, it expected at least 10 sessions with the misreading per model, on the documents `argument` and `recipe` together. There were none.

The `new_guide` arms were added after those results were known. Their predictions were written on 2026-12-11, before they ran:

| Prediction | Result |
|---|---|
| Sonnet misreads in 1 to 6 of 50 sessions | Missed, for the better: 0 |
| Haiku misreads in 3 to 20 of 50 sessions | Missed, for the better: 1 |
| "If 0 of 50 in both models, the guide alone suffices" | Met for Sonnet; Haiku missed it by one session |

## Versions

| Item | Used in these runs |
|---|---|
| Models | Sonnet 5.5 (`claude-sonnet-5-5`), Haiku 5.5 (`claude-haiku-5-5`) |
| Effort | Not recorded. The harness set no effort level, so either Claude Code's default or a setting of the container applied. |
| Claude Code | Headless mode in a cloud container. A pilot on 2026-11-23 used 2.1.330; the version in these runs was not recorded. |
| proseDAG | Pre-alpha, before the public v0.1.0 release. No session used the CLI. The public v0.1.0 release contains the corrected section of the guide in an extended and partly reworded form. Other parts of the released guide differ too. |

## Limits

- Only five short documents. For Sonnet the effect is concentrated: 9 of the 12 sessions with the misreading are on one document, `argument`. For Haiku the 33 sessions are spread over four documents (10, 10, 7 and 6).
- The fifth document, `adr-agent-transduction`, scores 0 in every arm. There the misreading falls on the parent node, which this measure does not count.
- The same document says "0 cycles, 1 orphan" in its own header, although no node in it is disconnected. This may lead an agent to report one.
- The arms did not run at the same time. `new_guide` ran 12 to 18 hours after `old_guide`, so a change in the served model cannot be excluded.
- With 50 sessions per arm, a result of 0 still allows a true rate of up to about 7 %.
- The raw session logs are lost, so the check that each session kept to its allowed tools is as recorded.
