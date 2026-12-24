# proseDAG experiments

Experiments that test whether [proseDAG](https://github.com/prosedag/prosedag) helps people and AI agents. proseDAG is a command-line tool that reads structured Markdown as a graph and checks it.

**Whether it helps is not shown yet.** The studies here are an archived record of an early build. They are not evidence about the released versions.

## Contents

| Folder | What it holds |
|---|---|
| [archive/pre-alpha-record](archive/pre-alpha-record/README.md) | Four finished experiments from November and December 2026, with prompts, answer keys, reports and scorers. In the only one with a pass mark set beforehand, the claim failed. |

A finished study is a snapshot. Its files stay as they are. If one has an error, a dated note is added to it.

## Rules for new studies

These come from the [proseDAG roadmap](https://github.com/prosedag/prosedag/blob/main/docs/roadmap.md):

- The right answers come from real events, or from people who have not seen the graph. They are never computed from the graph under test.
- One comparison uses plain text with search. Another uses the same setup with the edges of the graph switched off.
- Models, prompts, questions and the pass mark are fixed and committed before the run.
- Raw outputs are kept, and every setup runs several times.
- Results that show no benefit are published too.

The archived studies are older than these rules and do not meet all of them.

[PARAMETERS.md](PARAMETERS.md) lists what a study can vary, with definitions and examples. A study picks the ones it needs.

[prosedag-datasets](https://github.com/prosedag/prosedag-datasets) holds real, freely licensed documents for new studies.

Two open issues prepare the next studies: [#5](https://github.com/prosedag/prosedag-experiments/issues/5) (right answers from real edits) and [#6](https://github.com/prosedag/prosedag-experiments/issues/6) (scripts that seed known defects).

## Licence

MIT, the same as proseDAG. See [LICENSE](LICENSE).
