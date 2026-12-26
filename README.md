# proseDAG experiments

Experiments that test whether [proseDAG](https://github.com/prosedag/prosedag) helps people and AI agents. proseDAG is a command-line tool that reads structured Markdown as a graph and checks it.

**Whether it helps is not shown yet.** In two finished studies, an agent made graphs with a released version (0.4.1). Neither reached its pass marks. Another study, which does not use the tool, counted how much a graph could find that a search does not. It found about 5 to 11 % of the dependencies, depending on who reads and how one searches. The search was a script. In short documents, two AI models with plain tools found all 12 of these places that they were tested on. The older studies are an archived record of an early build. They are not evidence about the released versions.

## Contents

| Folder | What it holds |
|---|---|
| [annotation-fidelity](annotation-fidelity/TOPIC.md) | Can an agent turn real documents into proseDAG Markdown? [Study 01](annotation-fidelity/01-needed-links/STUDY.md) is finished: no word changed, but the graph holds 43.6 % of the needed links, and the mark was 80 %. |
| [graph-usefulness](graph-usefulness/TOPIC.md) | Is there anything that a graph finds and a text search does not? [Study 01](graph-usefulness/01-room-for-links/STUDY.md) is finished and did not settle it: 6.4 % of the needed places in contracts and 5.4 % in design proposals are hidden from a search, and the limit was 10 %. A third reader found more, up to about 11 %. [Study 02](graph-usefulness/02-right-links/STUDY.md) stopped before its main run: two models with plain tools found every planned place, so there was no reason to make links. [Study 03](graph-usefulness/03-missed-effects/STUDY.md) used places that experts had overlooked. There were two hard cases. Both models missed the first one in every session, and the smaller model also missed the second. [Study 04](graph-usefulness/04-blind-links/STUDY.md) asked whether graphs made before the change lead to the first one. None of three did. [Study 05](graph-usefulness/05-place-or-reason/STUDY.md) gave models the place itself, and a note with the reason. Neither made them report the rule, although three of the eight sessions saw the dependency. In a later [trial](graph-usefulness/trial-plain-agent/PLAN.md) with five other changes, a model with plain tools found the overlooked rule every time. So the work on links that lead a model to such rules stops. When the model made these changes itself and nobody asked about other places, [it noticed 2 of 5](graph-usefulness/trial-unasked-edit/PLAN.md). With one sentence of reminder, it noticed 4. With a short, clear rule in view, two models [judged it rightly](graph-usefulness/trial-judge-a-moment/PLAN.md) in 24 of 24 sessions. When a new rule changed twelve places in older ones, a small model [named 8 of them](graph-usefulness/trial-scattered-places/PLAN.md) each time. Most of the others it had read and left out, with reasons. |
| [check-benefit](check-benefit/TOPIC.md) | Does a model overlook broken structure that `prosedag check` reports? [Study 01](check-benefit/01-broken-structure/STUDY.md) is finished: no. Two models with plain tools found all 8 planted defects and raised no false alarm. `check` is still the faster and cheaper way. |
| [archive/pre-alpha-record](archive/pre-alpha-record/README.md) | Four finished experiments from November and December 2026, with prompts, answer keys, reports and scorers. In the only one with a pass mark set beforehand, the claim failed. |

Each page of a study or trial starts with a short part "In plain words", except in the archive. [TERMS.md](TERMS.md) explains the words that the pages use.

A finished study is a snapshot. Its files stay as they are. If one has an error, a dated note is added to it. The parts "In plain words" were added later, and each one says so.

## Rules for new studies

One question is behind the studies. Given a request and some documents, how does an AI model do with its own tools, and what changes when proseDAG is there to help?

These rules protect the answer. How to study it is open.

- **Say what is asked, never how to do it.** The request holds the question, the meaning of its words, and the form of the answer. The model decides how to work, and whether it uses proseDAG at all. Rigid instructions show how well a model obeys. They also age: what helped an older model can hold back a newer one.
- **Watch how the model works, and write it down.** [PARAMETERS.md](PARAMETERS.md) has words for this. They are for the people who run the studies, and the model does not get them as instructions. A study can simply observe and report. It does not need a verdict.
- **A graph or a script is a tool for a model, never its opponent.** Compare a model that has the tool with the same model that has only its own: reading, `grep`, and scripts that it writes. A study that says the links helped also needs the same setup with the links switched off.
- **A graph is never the truth.** It is as good as its annotator, and a model that annotates twice makes two different graphs. Say who made the links, and how many are wrong if you know.
- **The right answers come from outside the graph:** from real events, or from people or models that have not seen it. They can be wrong too, so say who made them.
- **What could be bent afterwards is committed before the run:** models, prompts, questions, and the pass mark if there is one.
- **Run it often enough for the claim you make.** One session can show that something happens. It cannot show how often.
- **Keep the raw outputs, and publish results that show no benefit.**

Some of these come from the [proseDAG roadmap](https://github.com/prosedag/prosedag/blob/main/docs/roadmap.md), which is stricter. It asks every study for:

- a comparison with the links switched off
- several runs of every setup
- a pass mark
- right answers from real events or people, and not from models

The archived studies are older than these rules and do not meet all of them.

[PARAMETERS.md](PARAMETERS.md) lists what a study can vary, with definitions and examples. A study picks the ones it needs.

[prosedag-datasets](https://github.com/prosedag/prosedag-datasets) holds real, freely licensed documents for new studies.

[OPEN_PROBLEMS.md](OPEN_PROBLEMS.md) lists what the studies have shown to go wrong and not solved, what is not tested, and what is closed. Look there before planning a new study.

The studies of [#10](https://github.com/prosedag/prosedag-experiments/issues/10) ended without a gap for links to close. So the plans in issues #2, #3 and #4, which all needed annotated documents, are closed. Issue [#5](https://github.com/prosedag/prosedag-experiments/issues/5) (right answers from real edits) is still open.

## Licence

MIT, the same as proseDAG. See [LICENSE](LICENSE).
