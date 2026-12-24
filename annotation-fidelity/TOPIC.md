# Annotation fidelity

[proseDAG](https://github.com/prosedag/prosedag) reads marked-up Markdown as a graph: rules and definitions are nodes, and links say what depends on what. Can agents turn real documents into proseDAG Markdown without changing the text, and does the graph then say what the text says? Other studies need annotated documents. If the annotations are wrong, those studies measure the errors in them.

## Studies

- [01-needed-links](01-needed-links/STUDY.md): US health rules, annotated by an agent with the proseDAG skill and tool. Does the graph hold the links that the rules need, written out or not? **`FALSIFIED`**: it holds 43.6 % of them, and the mark is 80 %. No word changed, and 93 of 100 links that were judged have support in the text.
- *Idea, no plan yet:* the skill against the bare syntax reference, on documents with few written references. The pilot of study 01 could not tell the two apart. In two small trials, the graph made with the bare syntax had at least as many needed links.

## What depends on this topic

Issues [#3](https://github.com/prosedag/prosedag-experiments/issues/3) and [#4](https://github.com/prosedag/prosedag-experiments/issues/4) need annotated documents. Study 01 did not pass, so they cannot use its copy as it is. They need a new one, made after the skill has changed. They ask for all 20 files of the set `hipaa-fda` in one archive. Study 01 covers 9 of them, the parts of 45 CFR. For the other 11, the parts of 21 CFR, there are two ways: annotate them too, or make the two studies smaller. The pilot of study 01 already annotated 8 of them.

## Takeaways

- **A clean copy can still have a poor graph.** In study 01, no word changed and the tool reported no problem, but more than half of the needed links were missing. `prosedag check` does not show this.
- **Common terms are the largest gap.** 71 of the 163 missing links lead to definitions such as "individual", "disclosure" and "use". The skill does not say what to do with defined terms.
- **Agents use a script for long documents.** What its list of words leaves out is missing in the whole graph.
- **The links that are there are mostly right.** The problem is what is missing.
- **A pilot on other documents did not predict the result.** It found all written links in 8 files. Study 01 found 79.9 % in 9 files.
