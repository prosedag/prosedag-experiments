# Is anything hidden from a text search?

Status: plan, frozen before the run. Not run yet.

[proseDAG](https://github.com/prosedag/prosedag) stores which rule depends on which. An agent with a text search can already follow a reference that the text writes out, and it can look up a defined term. A graph can help it to find something **more** only where neither helps. This study counts how many such places there are, before more documents are annotated.

The settings and limits are in [study.json](study.json). The exact rules are in the docstrings of the scripts. If this page and the code differ, follow the code.

## Question

A paragraph depends on other places in the documents. How many of these places are hidden from a text search? Are there at least 10 % in contracts or in design proposals?

In study [annotation-fidelity/01](../../annotation-fidelity/01-needed-links/STUDY.md), 11 of 289 needed places (4 %) were hidden by a similar count. Those rules name each other very often. The documents of this study do so less.

## What changed since the draft

The [draft](https://github.com/prosedag/prosedag-experiments/blob/254f36a/graph-usefulness/01-room-for-links/STUDY.md) had steps 1 to 3 in one study. Now step 1 is the whole of study 01. The ledger gives one verdict for a study, and the tasks of steps 2 and 3 can only be made after step 1. They move to a study 02 with its own freeze, see [Study 02](#study-02-an-outline).

Three more points are new:

- A stop ends one claim and not two, see the next section.
- A place counts as hidden only if **two** searches miss it. The draft had only the search with the names in a paragraph. An agent would also search for other words of it. The share by the rule of the draft is reported beside the main one.
- Near-copies count as one hit, because the contracts share many clauses.

The limit of 10 % and the documents are those of the draft.

## What each answer changes

| Verdict | When | Next step |
|---|---|---|
| `PASS` | In at least one set, the whole interval is at or above 10 % | There is room. Plan study 02 with the sets that are above |
| `FALSIFIED` | In both sets, the whole interval is below 10 % | Drop the claim that a graph finds **more** than a search. Steps 2 and 3 are not run |
| `INCONCLUSIVE` | Anything else: an interval holds the 10 %, or a set does not count | Say which way the numbers lean. Nothing more is run on its own. A larger draw would be a new study |

If only one set is below the limit, the other one decides. A `PASS` then holds only for the kind of document that is above.

**What a stop does not end.** The draft said that a stop ends the use of links for finding things. That is too wide. A stop ends "a graph finds more than a search". It does not end "a graph finds the same at a lower cost". Links can save reading also where a search would get there. That is a question for study 02.

## Documents

Both sets are from [prosedag-datasets](https://github.com/prosedag/prosedag-datasets), at the commit in study.json.

| Set | Kind | Size | Written references per 10 KB |
|---|---|---|---|
| `common-paper` | eleven standard contracts and one cover page | 12 files, 250 KB | 7.6 |
| `kubernetes-keps-auth` | design proposals | 12 files, 457 KB | 0.7 |

The reference counts come from a simple pattern search and are rough.

## How it works

1. A script draws 60 paragraphs from each set.
2. Two readers for each set (`claude-opus-5-6`) list the places that each paragraph depends on, named in the text or not. They get the documents and [these](inputs/prompts/reader_common-paper.md) [rules](inputs/prompts/reader_kubernetes-keps-auth.md), which are those of annotation-fidelity/01 with few changes. They see no graph.
3. A place counts if both readers name it.
4. A script sorts each place into exactly one kind.

AI does the reading. No person checks it before the result.

### Addresses

Each paragraph has an address that a script makes ([addresses.py](scripts/rules/addresses.py)).

- **Contracts.** Clauses are nested lists. `CSA 5.3:b` is item b of clause 5.3 in the Cloud Service Agreement. A section is a clause of the second level, such as 5.3. The text cites these clauses by number, and they have titles.
- **Proposals.** `KEP-127#support-for-pods:2` is the second paragraph under this heading of proposal 127. A section is what stands directly under one heading. The number of the proposal is needed because many headings are the same in all of them.

Sections are short: 34 words in the median for the contracts, 41 for the proposals.

### Which paragraphs are drawn

The proposals share a template with checklists and standard questions. A rule keeps this text out of the draw, and nobody chose paragraphs by reading them ([draw.py](scripts/rules/draw.py)):

- Instructions of the template (HTML comments), headings, tables and code are out.
- A paragraph of a proposal is template text if at least half of its runs of five words also stand in three or more proposals. This takes out 96 paragraphs. Answers to the standard questions stay in, if they say enough.
- Paragraphs with fewer than 8 words are out.
- No near-copy of a paragraph that is already drawn. Otherwise the same clause could come from seven contracts.

This leaves 400 paragraphs of the contracts and 1,149 of the proposals to draw from.

### The kinds

The kinds are tried in this order. The first that fits counts ([kinds.py](scripts/rules/kinds.py)).

| Kind | Meaning |
|---|---|
| Written out | The paragraph names the place, by number, link or title |
| Definition | The place says what a term or code name means that the paragraph uses |
| Same section | Paragraph and place stand in one section |
| Named nearby | One of the two sections names the other |
| Findable | A search lists the place among the first 20 hits |
| Hidden | None of these |

**The search** ranks all sections of a set with BM25, a common formula for text search ([search.py](scripts/rules/search.py)). It runs twice: with the names in the paragraph (titles above it, defined terms, code names), and with all its words. A place is findable if one of the two lists it.

### How the sorting script was tested

Before any reader ran, 50 real places were [sorted by hand](tests/hand_sorted.json), most of them cases that should not be called hidden. The script and the first sorting differed in 2 cases. In both, the script followed the written rules, and the sorting by hand had overlooked something.

A second test shows that the script can say "hidden" at all. Of places drawn at random from the same document as the paragraph, it calls 64 % hidden in the contracts and 49 % in the proposals.

## What is measured

The main number is the share of hidden places among all places that both readers name, for each set.

Its interval comes from drawing **paragraphs** again, 10,000 times, and not single places. The places of one paragraph are often alike, and single places would make the interval too narrow. The interval holds 95 % of the results.

A set counts only if:

- the readers name at least as many places together as apart (an overlap of 50 %, as in annotation-fidelity/01)
- both name at least 100 places. With fewer, a share of 10 % is known to no better than about 6 points
- both sessions count, and each has an answer for each paragraph

These numbers are reported and decide nothing:

- how many places are of each kind
- the hidden share without definitions. Definitions are easy to find, and many of them make the hidden share small
- the hidden share if the rule were different: only the search with names, wider sections, a single rare word in common, or a search from the other side

After the verdict, every hidden place is read against the source, and at least 20 of the others. Each hidden one is sorted into: really hidden, a mistake of the script, a mistake of the readers. This does not change the verdict and stands beside it.

## Sessions

4 sessions, two for each set, side by side. Each sees only its task folder in a sandbox. All have internet access, and the logs show their commands. A session is repeated only if it crashed, was cut off, had an edit refused, was answered by another model, or left an answer that is missing or malformed. It is never repeated because of its result. By the readers of annotation-fidelity/01, the four cost about 8 dollars list price.

## What is held back

The readers' lists are the answer key of a later study, and its agents have internet access. So the lists and the logs stay out of this repository until that study is over or dropped. [.gitignore](.gitignore) names them. The lock file holds the hash of the lists, so anyone can check later that they did not change. The score file holds only numbers.

`inputs/source.json` is a copy of the documents with addresses. It is left out too, and `run_study.py source` makes the same file again.

## Limits known before the run

- The readers can miss a hidden place, just because it is hidden. The true share could be higher.
- The two readers are the same model and can have the same blind spots.
- A search with a formula is not an agent. An agent can think of other words, and it can also stop after 5 hits.
- The search starts at the paragraph and looks for the place. Somebody who changes the place looks the other way. That is reported, but does not decide.
- Two sets are two examples of their kinds, and no proof for all contracts or all proposals.
- The documents are public, and the model may know them from training.
- The study is about finding places. It says nothing about `prosedag check`, which finds circles and broken links.

## To do

The docstring of [run_study.py](run_study.py) says what to install and which arguments each step takes. `ledger.py` is in [study-folio](https://github.com/jakelongdsgn/study-folio) under `skills/study-folio/scripts/`.

1. [x] Make the source file: `run_study.py source`.
2. [x] Run the five `test_*.py` files in [tests/](tests/).
3. [x] Do the dry run: `run_study.py check`. It calls no model.
4. [x] Freeze with `ledger.py freeze`, commit the lock file, push both.
5. [ ] Let the readers read: `run_study.py read`.
6. [ ] Score: `ledger.py verify`.
7. [ ] Read the hidden places and write the result below.
8. [ ] After study 02, or when it is dropped: delete `.gitignore`, commit the lists and logs.

## Study 02, an outline

Nothing here is frozen. It says what study 02 would ask.

**Does a graph find more?** Only after a `PASS`. These are steps 2 and 3 of the draft:

- Tasks are edits to rules with a hidden place. The question is which other places are now wrong or must be checked.
- The gap: how many hidden places does an agent with plain search find? If it finds 85 % or more, it does not need the links.
- The best case: does it find at least 15 points more with links that are all right? If not, even a perfect graph does not help here.

**Does a graph find the same for less?** This question stays open after any verdict of study 01.

- Four setups: a small and a large model, such as Haiku and Sonnet, each with plain search and with right links.
- The small model with plain search has to be one of them. In an [archived study](../../archive/pre-alpha-record/agent-cli-benefit/01-single-seeded-defect/STUDY.md), Haiku with the CLI found 116 of 117 defects for 0.019 dollars a session, and Sonnet with only the files found 116 for 0.138. That looks like a gain from the tool. But Haiku with only the files cost 0.026 and found 106, so most of the saving comes from the small model. In [another one](../../archive/pre-alpha-record/agent-cli-benefit/03-two-defects-per-change/STUDY.md), Haiku with only the files found 88 of 90, and Sonnet 83.
- Before the run, the plan has to say how close counts as "the same", which measure is the main one, and what cost includes: tokens, time, list price.
- The cost of the annotation is reported apart, with the number of tasks after which it is paid back.

The archived runs used older models, and defects that `prosedag check` can mostly find by itself. They are a reason to test this, and no evidence for it.

**A real graph** is a study of its own, after these. Issues [#2](https://github.com/prosedag/prosedag-experiments/issues/2), [#3](https://github.com/prosedag/prosedag-experiments/issues/3) and [#4](https://github.com/prosedag/prosedag-experiments/issues/4) wait for it.

## Files

| Where | What |
|---|---|
| [study.json](study.json) | Documents, versions, models, limits, sample sizes |
| [run_study.py](run_study.py) | All steps from the source file to the readers |
| [score_study.py](score_study.py) | Gates, interval and verdict |
| [scripts/rules/](scripts/rules/) | What counts: addresses, the draw, the search, the kinds, the readers' lists, sessions |
| [scripts/sessions/](scripts/sessions/) | Task folder, sandbox, and copying the logs |
| [inputs/prompts/](inputs/prompts/) | What the readers are told |
| [tests/](tests/) | Small invented cases, and the places sorted by hand |
