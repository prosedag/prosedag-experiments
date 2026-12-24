# Annotation fidelity

[proseDAG](https://github.com/prosedag/prosedag) reads marked-up Markdown as a graph: rules and definitions are nodes, and links say what depends on what. Can agents turn real documents into proseDAG Markdown without changing the text, and does the graph then say what the text says? Other studies need annotated documents. If the annotations are wrong, those studies measure the errors in them.

## Studies

- [01-needed-links](01-needed-links/STUDY.md): US health rules, annotated by an agent with the proseDAG skill and tool. Does the graph hold the links that the rules need, written out or not? **`FALSIFIED`**: it holds 43.6 % of them, and the mark is 80 %. No word changed, and 93 of 100 links that were judged have support in the text.
- *Idea, no plan yet:* the skill against the bare syntax reference, on documents with few written references. The pilot of study 01 could not tell the two apart. In two small trials, the graph made with the bare syntax had at least as many needed links.

## What depends on this topic

Issues [#3](https://github.com/prosedag/prosedag-experiments/issues/3) and [#4](https://github.com/prosedag/prosedag-experiments/issues/4) need annotated documents. Study 01 did not pass, so they cannot use its copy as it is. Before a new one is made, a small test should show whether links help at all. The two issues ask for all 20 files of the set `hipaa-fda` in one archive. Study 01 covers 9 of them, the parts of 45 CFR. For the other 11, the parts of 21 CFR, there are two ways: annotate them too, or make the two studies smaller. The pilot of study 01 already annotated 8 of them.

## Takeaways

- **A clean copy can still have a poor graph.** In study 01, no word changed and the tool reported no problem, but more than half of the needed links were missing. `prosedag check` does not show this.
- **Most missing links lead to definitions, and these are probably worth the least.** A text search finds a defined term too. Links to all of them turn a few definitions into hubs: 801 of 993 nodes already have a path to "covered entity".
- **Rules that apply without being named may be the links to look for.** But few are really hidden. Of the 54 in study 01, 22 are in the same section, and for 21 one section has the number of the other. The graph has 19 of the 54, and 4 of the 11 that are left.
- **It is not shown yet that a graph helps.** Test this before more documents are annotated.
- **Agents use a script for long documents.** What its list of words leaves out is missing in the whole graph.
- **The links that are there are mostly right.** The problem is what is missing.
- **A pilot on other documents did not predict the result.** It found all written links in 8 files. Study 01 found 79.9 % in 9 files.
