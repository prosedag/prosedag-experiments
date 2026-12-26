# Do links help an agent to check a change?

## In plain words

*Added on 2026-12-26, after the study was finished. The text below it is unchanged. [Basic terms](../../TERMS.md) explains the words.*

**Question.** Somebody changes one rule, and other passages are now wrong because of it. Does an AI model find more of these passages if the documents also have links that say which passage depends on which?

**Result.** The study did not get that far, because the models needed no help. Two models could only read and search. In short documents, each of them found all 12 passages that the study had prepared. In one task on 91 files, each found all 3. So the study stopped before it tested any model with links.

**What to do.** First let an AI model work on your documents with reading and search alone. Add links only if it misses something.

**How to read this page.** Much of it is the plan for a larger test. That test never took place.

## Status and details

Status: **stopped before the main run**, 2026-12-25. There is no verdict, because the main run was never frozen and no session had links. With plain tools, two models found every planned place, in the [pilot](#result-of-the-pilot) and in a [trial on 91 files](#result-of-the-trial). So nobody made links for larger documents. [Why it stops here, and what is recommended](#why-the-study-stops-here).

The plan below stays as it was written. The parts about the main run were not carried out.

[proseDAG](https://github.com/prosedag/prosedag) stores which rule depends on which. This study gives a model links between passages as one more tool. It compares the model with the same model without links. Both can read, search and write their own scripts. The question comes up at the moment of an edit: I changed this rule, so what else breaks?

In this text, a **model** is Haiku or Sonnet, and an **agent** is one session of a model.

**The links are not the truth.** AI readers made them, so some are wrong and some are missing. The main run says how many. A result holds for links of this quality: if they do not help, better ones still could.

## Question

Somebody changes a passage. Which other places are now wrong? With links, does a model

- **A.** find more of them than the same model with plain tools, or
- **B.** find the same for less?

[Study 01](../01-room-for-links/STUDY.md) planned question A only for a `PASS`. It ended `INCONCLUSIVE`. It found 5 % to 11 % hidden places, depending on who reads. With a simpler search, it was up to 20 %. It could not say how models really search. That is why A is asked here after all.

**Hidden** means in this study: the search script of study 01 does not find the place, starting from the changed paragraph. The script is a rule for sorting places. It says nothing about what a model finds.

## The plan in two parts

| | Pilot | Main run |
|---|---|---|
| Documents | The contracts and proposals of study 01, each 2 to 78 KB | Larger ones that depend on each other, or those of the pilot. The [pilot decides](#what-the-pilot-decides) |
| What is changed | A paragraph that depends on another place | A rule, a limit or an exception that others depend on |
| What the agent looks for | The place that the paragraph now conflicts with | Every place that is now wrong |
| Sessions | 32 with plain tools, then 16 with links for each model [with a gap](#what-the-pilot-decides) | Set before the freeze |
| Verdict | None. It chooses the documents | `PASS`, `FALSIFIED` or `INCONCLUSIVE` |

**Why not only the short documents?** An agent can read each of them in full. The guess is that links then have little to offer, and the pilot tests it. Of the 342 needed places of study 01, only 4 are in another document.

**Why the other direction?** Somebody who edits a rule asks what else it breaks. The pilot starts at the paragraph that depends on something, because the answer key of study 01 was made that way.

## What the agent is asked

These words are in the request, the same for every setup. The definitions are those of [PARAMETERS.md](../../PARAMETERS.md#words-that-the-request-has-to-define).

| | Request | Definition in the request |
|---|---|---|
| Pilot | "This paragraph was changed. Which other places in this document does the new text conflict with?" | Two places conflict if they cannot both hold, or if whoever follows one breaks the other. An exception that the text allows for is no conflict |
| Main run | "This passage was changed. Which other places have to change too?" | A place has to change too if it is wrong once the change is made |

- The agent sees the old and the new text, and the document already holds the new one. It names only what the change causes. It is told that there may be one place, several or none.
- The request does not say how to work. Nothing asks the agent to read, to search or to use the links. What it does is [recorded](#what-is-measured).
- The full request of the pilot is in [request.md](inputs/prompts/request.md).
- The request does not say "upstream", "downstream" or "impact". These can be read in more than one way.
- The setup with links gets [one more paragraph](inputs/prompts/links.md), which says how to use the command. It says that AI made the links and that some can be wrong or missing, but not which ones matter or how many there are.

## What each answer changes

| Verdict | Next step |
|---|---|
| `PASS`, A holds | Plan a study with a proseDAG graph on the same tasks. Issues [#2](https://github.com/prosedag/prosedag-experiments/issues/2) and [#3](https://github.com/prosedag/prosedag-experiments/issues/3) can go on |
| `PASS`, only B holds | The same, but for cost: links like these make the task cheaper, and nothing shows that they find more. The next study asks when the annotation is paid back. Issue [#4](https://github.com/prosedag/prosedag-experiments/issues/4) fits this |
| `FALSIFIED` | Stop the studies on finding things for this kind of document and change. Take them up again only with clearly better links. Close #2 and #4, and keep only the part of #3 that is about `prosedag check` |
| `INCONCLUSIVE` | Say which way it leans, and which condition failed. A larger run is a new study |

## Setups

| Setup | What the agent has | Models |
|---|---|---|
| Plain | The documents. The agent can read all or part of them, search them, and write its own scripts | Haiku, Sonnet |
| Links | The same, and a command that shows the links of a passage in both directions, with the text | Haiku, Sonnet |
| Links switched off, main run only | The same command, but it shows only the text of a passage | Haiku, Sonnet |

The models are `claude-haiku-5-5` and `claude-sonnet-5-6`.

- The small model with plain tools has to be there. In the archived studies, it brought most of the saving, and the tool brought little.
- Links switched off shows whether the links help, or just a handy command. A `PASS` needs links to beat this setup too.
- **A model is only compared with itself.** No script is an opponent. The command, `grep` and an agent's own scripts are all tools of a model.
- The links of the pilot are the places that three AI readers named in study 01, also those that no task is about. The agent has to judge which ones matter. Study 01 read about 107 of the named places against the source. 18 links were left out after that, because they looked wrong, doubtful or too easy. 526 are left, and most of them were never checked.
- Not every passage was read. The readers were asked about 60 paragraphs in each set. All changed paragraphs are among them. For any other passage, the command says that nobody read it for what it depends on.
- The command is a small script. The study tests whether links help, and it does not run proseDAG.

### The links and the answer key

In the pilot, the planned answers come from the same readers as the links. In all 41 usable pairs with a hidden place, that place is linked, and the paragraph has 6 links in the median. So the links hold the answer more often than links from somebody else would.

- A script shows how far this goes. It names every linked place. In the 16 tasks of the pilot, it finds 12 of the 12 planned places. It names 111 places for that, and names some on all 4 harmless changes. Those are not judged yet.
- The script only checks the answer key. No verdict depends on it.
- **The pilot is no result about links.** The main run takes its key [from somewhere else](#main-run-on-larger-documents).

Each session runs alone in the sandbox of study 01, with only its task folder. The internet stays open, and the log shows what was fetched.

## Pilot

A task is one changed paragraph in an otherwise unchanged document. The agent names each place that the change conflicts with, or says that there is none. In the terms of [PARAMETERS.md](../../PARAMETERS.md), it is a **review** with one edit, and the request is **open**. The wording is [above](#what-the-agent-is-asked).

Invented example: a clause lets a customer use a product. The change adds "at any time, also while an invoice is open". Another clause lets the provider block customers who have not paid. The right answer is that clause.

| Kind of task | How many |
|---|---|
| Conflict with a hidden place | 12 |
| Harmless change | 4 |

The 16 tasks run with plain tools first, on both models: 32 sessions. The same 16 with links follow only for a model that [leaves a gap](#what-the-pilot-decides). Both models work at effort `high`, with at most 20 minutes for a session.

**Which sessions count**

- A session at the time limit counts with what it wrote. If it wrote no answer, it found nothing. Its price is unknown, and is reported as unknown.
- A session does not count if it crashed, was cut off, was answered by another model, had an edit refused, or ended without an answer in the right form. No new session starts after one of these, until the cause is found. The task then gets a second attempt, and no third. All attempts are reported.

**Where the tasks come from**

- Study 01 left 41 usable pairs of a paragraph and a hidden place, from two Claude readers and one Gemini reader.
- `claude-opus-5-6` writes the changes. A harmless change is one that it meant to conflict with nothing.
- If another passage says the same as the hidden place, naming that one counts too.
- The change must not give the place away. The search script of study 01 runs again on the changed paragraph. A task is dropped if the script now finds the place.

**How the tasks were checked**

- A Gemini model (`gemini-4-neon-high`) checked them, and was not told what is expected. It saw each changed paragraph beside the place. A conflict counts only if Gemini says that the two conflict, and that they did not before the change.
- Gemini also got every change with the whole document, and named what conflicts. A harmless change counts only if Gemini named nothing. For conflicts, this is only reported. So no task was chosen because a model can find the place.
- 20 tasks were read once more: the 16 conflicts that were left, and 4 of the 18 harmless changes, 2 drawn from each set. An AI read the changed paragraph beside the other place, and all 20 answers agree with the plan. Its model was not recorded, nor whether it saw the planned answers, which were folded away on the same page.
- A person read the pairs too, and confirms the obvious conflicts.
- Both checks of pairs are easier than the task of the study. They show two short texts, and an agent gets a whole document.

**A conflict can be shown, but "no conflict" cannot be proven.** For a conflict, two texts side by side are enough: one says "open every day", the other "closed on Sundays". For a harmless change, one would have to rule out every place in the document. So "harmless" means here that the writer meant no conflict, and that Gemini found none.

**How many tasks are left**

| Step | Conflicts left |
|---|---|
| Usable pairs | 41 |
| Got a good change | 40 |
| The search script still does not find the place | 19 |
| At most 2 for the same paragraph | 16 |
| The place is in the same document, because the request asks about one | 15 |
| Two pairs of tasks rest on the same fact, so one of each is left out | 13 |
| Drawn: 8 from contracts and 4 from proposals | 12 |

So a main run on the short documents would need new tasks.

**Places that are not in the key**

An agent can be right about a place that nobody planned. So each one is judged after the sessions with plain tools, and before anything is decided.

1. Gemini says whether the place conflicts with the new text, and whether it did with the old one. It uses the [prompt](inputs/prompts/check_pairs.md) that the tasks were checked with, and does not know the setup or the model. "Unsure" is a possible answer.
2. In [another session](inputs/prompts/same_rule.md), Gemini says whether the place states the same rule as the planned one. If so, naming it counts as finding the planned place.
3. A person reads every place that can change the decision, and every answer that the script cannot find in the document.

Any other right place is reported, and the 12 stay 12. The same is done after the sessions with links.

### What the pilot decides

The pilot decides for each model separately.

| With plain tools, a model finds | Next for this model |
|---|---|
| 11 or 12 of the 12 | No sessions with links. The pilot shows no room for "more" on this task |
| 10 or fewer | The 16 sessions with links. The gap is closed if the model then finds 11 or more |

| Then | Main run |
|---|---|
| Links closed the gap of at least one model | New tasks are written for the short documents |
| No model has a gap, or links closed none | Larger documents. If links closed none, this speaks against them, and the page says so. It is tried there all the same, because cost is open and an agent can less easily read everything |

- These limits are a choice, and 12 tasks are few. A model that truly finds 75 % still gets 11 or 12 in 16 % of all pilots. One that finds 85 % gets there in 44 %.
- The number of named places is reported beside each count. An agent that names nearly everything finds the right place too, and then the count says little.
- The pilot does not ask whether links make the same result cheaper on short documents, or whether an agent finds all of several places. The main run asks both.

**Nothing of this changes after the first session.** The prompts, the scorer and these limits are committed before it, and the script refuses to run otherwise. The tasks are held back. Their hash is in [pilot.py](scripts/pilot.py), and each step compares it.

## Result of the pilot

2026-12-25, with the prompts, the scorer and the limits of commit `f7ef473`. All 32 sessions with plain tools count at the first attempt.

**Both models found all 12 planned places. So neither gets sessions with links, and the main run goes to larger documents.** The pilot shows no room for links to find more on this task. It says nothing for or against links, because no session had any.

| | Haiku | Sonnet |
|---|---|---|
| Planned places found | 12 of 12 | 12 of 12 |
| Harmless changes with a false alarm | 2 of 4 | 0 of 4 |
| Other places named | 12: 4 right, 2 unsure, 6 wrong | 6: 5 right, 1 unsure, none wrong |
| List price per session | 0.011 dollars | 0.116 dollars |
| Time per session | 55 seconds | 24 seconds |
| Way of working | 11 mixed, 3 search and read, 2 read-through | 12 read-through, 4 mixed |

Gemini judged the other places. No verdict of it could change the decision, so no person had to read them. An AI compared them with the texts and found one pair that does not fit together: two places describe the same problem, and one is "unsure", the other "no".

**What the logs show**

- **They mostly read.** In 29 of the 32 sessions, the model read the whole document. Many searches came after that, as a second check.
- **Search was enough in the other three.** In a document of 64 KB, Haiku read 18 to 44 % and found the place each time.
- **"Hidden" is weaker than it sounds.** In one task, the change adds a word that stands in only one other line, and that line is the answer. The search script does not find the place, but a single `grep` does.
- **The doubts are not in the answer file.** Both models often explain in their last message which places they were unsure about or left out. The form of the answer has no room for that, and the scorer does not read it.
- **One change can break several places.** For one task, the models named five places besides the planned one. Four are right, and Haiku missed one of these.
- **The reasoning is not in the logs.** They give the number of thinking tokens, but not the text.

**For the main run**

- Reading everything has to be too long or too expensive. Otherwise plain tools leave no room.
- A place should also be hidden from the searches that a model would try, and not only from the script.
- Changes that break several places separate the models better than changes that break one.

**Faults of the scripts.** They change no result, and the scripts stay as they were in the run.

- The count of own scripts is 0 for every session, but 26 of the 32 ran a few lines of Python, mostly to check their own answer. The pattern does not know `python3 -I -c`.
- Two sessions are listed with network use. They fetched nothing: the pattern matched the word "requests" in a quoted clause.

## Main run on larger documents

**Candidates** from [prosedag-datasets](https://github.com/prosedag/prosedag-datasets). The largest file matters, because an agent opens single files.

| Set | Kind | Size | Largest file |
|---|---|---|---|
| `opentelemetry-spec` | technical specification | 91 files, 1.2 MB | 102 KB |
| `hipaa-fda`, only 45 CFR | US health rules | 9 files, 349 KB | 201 KB |
| `cfpb-regulation-z` | US consumer credit rules | 8 files, 3.7 MB | 2.9 MB |

Before one is chosen, about 10 rules of each set are tried. They are not used again in the main run.

- A reader lists what depends on them. How many of these places are in another file, and how many does the text not write out? Plain tools can follow a written reference, so many of those are no reason to choose a set.
- A few sessions with plain tools and with links show the price, whether the agent still reads everything, and whether it uses the command. If a model finds nearly everything there too, the set has no room for A.

The health rules have an advantage and a risk: study [annotation-fidelity/01](../../annotation-fidelity/01-needed-links/STUDY.md) knows them well, and so do the models, probably. By a similar count, only 4 % of the needed places are hidden there.

**First a small trial.** It asks whether plain tools leave a gap in the first set, before anybody makes links for it. It has 3 tasks, 2 models and plain tools only, so 6 sessions. One session of each model comes first, and its log is read before the others start. It gives no verdict: 3 tasks show what happens, and not how often.

- Each task is a real commit that corrected several files at once. The agent gets the documents as they were before it, and only one file already has its new text. The request is in [trial.md](inputs/prompts/trial.md).
- The key is what the authors corrected in the other files. An AI read each correction beside the change and sorted it: 9 places are wrong after the change. The others were only reworded, so naming them is no error, and leaving them out is no miss.
- Authors overlook places too. So every other place that an agent names is judged.
- A search for two words of the change leads to 6 of the 9 places. The other 3 are harder to search for. The number of each kind that is found is reported apart.
- The agents have internet access and could look up the commit. A session that does is reported apart.
- The tasks are held back, and their hash is in [trial.py](scripts/trial.py). A session may take 30 minutes, because the set has about 1 MB.

The first set is `opentelemetry-spec`. In Regulation Z, nearly all of the largest file is official interpretations. They are sorted by section number, and more than half of the paragraphs name a section, so a search for the number should lead to most of them.

**Tasks.** One rule is changed, and the agent names every place that is now wrong. In the terms of PARAMETERS.md, the task is **affected**. The rules that are changed are limits, exceptions and general rules that stand away from what they apply to. This was the most common hidden kind in the contracts. So the result holds only for changes of this kind.

**The links are a sample.** At least two readers of different makes each annotate the same set, in separate sessions. Each gets a rule and lists every place that depends on it. Their lists are not merged. Every task runs with the links of each reader, and the results stand side by side. Somebody who did not make the links judges a sample of each list against the text, and the study reports the share of wrong links.

**The answer key does not come from the links.**

1. A model changes a rule. Real edits are better, if there are enough of them (issue [#5](https://github.com/prosedag/prosedag-experiments/issues/5)).
2. A reader who has made no links and has not seen any goes through the set and lists the places that now have to change. Many places depend on a rule and are still right after a change.
3. A model of another make sees each place beside the changed rule, and says whether it has to change. How often the two disagree is reported.
4. A person reads a part of the key before the freeze, each task next to its key, and above all the places that have to change. That a place does not have to change cannot be shown in the same way.

A place that an agent names and the key does not have is judged as in the pilot, without showing which setup named it. If it is right, it joins the key for every setup.

The key is the best one available. People and models made it, and it can be wrong or miss a place that nobody named. How many right places have no link, for each reader, is reported.

**Two decisions about the links are open too.** The pilot cannot help with either of them.

- **With or without definitions?** Links to common terms can bury the others. In the graph of [annotation-fidelity/01](../../annotation-fidelity/01-needed-links/STUDY.md#which-links-are-worth-having), a rule leads to 25 nodes in the median, and to 3 without the links to definitions. In the links of the pilot, no place stands out like this.
- **What does upkeep cost?** Documents change, and links go stale. The study can update the links after some edits and count the price, or say that it counts only the making.

**Still open:** who judges the sample of links, the set, the number of rules, of harmless changes and of sessions, the unit of a place in long sections, whether effects of effects count, and the price. All of this is settled before the freeze. The answer key is the expensive part.

## Result of the trial

2026-12-25, with the request and the script of commit `6d0bbc6`. 2 of the 6 sessions ran, one of each model, both on the task whose places are hardest to search for. Both count.

| One task, 91 files, 1.1 MB | Haiku | Sonnet |
|---|---|---|
| Places found | 3 of 3 | 3 of 3 |
| Places named | 3, all in the key | 5, all in the key. Three of them are rules in the same file |
| Share of the text that was read | 6 % | 7 % |
| Searches | 6 | 4 |
| List price | 0.024 dollars | 0.255 dollars |
| Time | 77 seconds | 43 seconds |

- **They searched with their own words.** They read the changed file, thought of words that a rule on this subject would use, and searched all files for them. Then they opened the few files that looked relevant. Neither used the internet.
- **Many files did not make them read everything.** That was the main reason to expect more from links here.
- **The measure of "hard to search for" was too simple.** It knew only the words of the change. The search script of study 01 has the same weakness.

The other 4 sessions did not run. A search for two words of the change leads to all 6 places of those tasks, so they would hardly have shown a gap. This was decided after seeing the first two results.

**Is there a harder task among real commits?** The corrected places were counted in 181 commits of four sets. 37 commits corrected 10 or more. Parts of five large ones from the Ethereum specification were read, and most of the others were judged by their titles. In that set, the places mostly share a name, and one search for the name finds them. Many others are rewrites, where no place became wrong because of one rule. The regulations were not looked at.

## Why the study stops here

Issue [#10](https://github.com/prosedag/prosedag-experiments/issues/10) set a rule for this step before any session ran: let an agent with plain search look for the places after an edit, and stop if it finds 85 % or more. The limit was not frozen, but the result is far from it. Both models found all of them, 12 of 12 in the pilot and 3 of 3 in the trial. To go on, somebody would have to look for a task until plain tools fail. Such a task would be picked to suit the links, and a result on it would say little.

| This shows | This does not show |
|---|---|
| On these tasks, plain tools left no planned place unfound, on short documents and on 91 files | That links never help. No session had any |
| Two current models search with words of their own | How weaker models or people do |
| Haiku needs about 1 to 2 cents for such a task, so links can save little there | Whether links would make it cheaper still |
| In the pilot, Haiku missed one of several extra places that were right | Whether models find ten places that are scattered over plain prose |

The trial is one task, and the pilot has 12 made-up changes. That is enough not to pay for links, and too little to say how often plain tools succeed.

### Recommendations

1. **Try plain tools first, before anybody makes links.** A few sessions cost cents. Make links only if they leave a gap.
2. **Do this first for issues [#2](https://github.com/prosedag/prosedag-experiments/issues/2) and [#4](https://github.com/prosedag/prosedag-experiments/issues/4).** #2 is close to the trial: it also asks which files change together. Both plan to annotate documents, and that is the expensive part.
3. **Keep the open question of issue [#3](https://github.com/prosedag/prosedag-experiments/issues/3): effects of effects.** A place that becomes wrong only two or three steps after the change was not tested here. Plain tools come first here too.
4. **Look next at what `prosedag check` finds.** It reports circles and missing targets without a model. In an [archived study](../../archive/pre-alpha-record/agent-cli-benefit/01-single-seeded-defect/STUDY.md), Haiku found 116 of 117 defects with the command-line tool and 106 with only the files, and it was cheaper with the tool. That was an early build and small documents, so it is a hint and no result.

   **Note of 2026-12-25:** the hint is weaker than this sounds. 9 of Haiku's 11 misses were circles through nesting. The syntax guide of that time did not say that a list belongs to the paragraph above it also if it is not indented. The guide of version 0.4.1 says so. The setup with only the files also had no shell, so the model could not write a script. [check-benefit/01](../../check-benefit/01-broken-structure/STUDY.md) asks the question again with the current guide and a shell.

5. **For any later study on finding things:**
   - Call a place hidden only if a model's own searches miss it, and not because a script does.
   - Use changes that break several places. They separated the models, and changes that break one did not.
   - Give the answer a field for doubts. Both models knew which of their answers were uncertain, but wrote it only in the last message.

## What is measured

- **Found:** the share of the right places that the agent names. In the main run, it is the mean over the changed rules, so that a rule with many places does not decide alone. The quote says which place is meant, and the line if the quote is not there. The same section counts. A heading above the place is wider, so it is judged. Several answers for one place count once.
- **Cost:** the list price of a session, whether it found anything or not. The saving compares the total price of two setups for the same tasks. Tokens, time and tool calls are reported beside it.
- **False alarms:** in the pilot, the share of the harmless changes for which the agent names a place that is judged wrong. Those judged "unsure" are reported apart. In the main run, the share of the named places that do not have to change. Harmless changes are reported beside it.
- **Hidden places:** how much of the difference comes from them. This decides nothing, because a script says what is hidden.
- **Way of working:** how many sessions are a read-through, search and read, links first or mixed, for each setup. The [terms and rules](../../PARAMETERS.md#actions-what-the-agent-does) are in PARAMETERS.md. A script takes them from the logs by a rule of thumb. So the numbers behind each name are reported too: how much of the document was read, and how many searches, links and own scripts there were. Logs of the pilot were also read by eye. This decides nothing, but it shows whether links replace reading everything.

Making the links is not part of the cost here. It is reported apart, with the [break-even tasks](../../PARAMETERS.md#not-parameters-what-a-study-measures). Without the upkeep, that number is too low, and the page says so.

## Proposed pass marks of the main run

Each question is asked for each model, so there are 4 chances to pass. The intervals are therefore wider: 98.75 % instead of 95 %. They come from drawing the changed passages again, as study 01 did with paragraphs. The marks of 15 points, 10 points and 20 % are choices. They say from where on a difference would matter.

| Question | It holds for a model if |
|---|---|
| A, more | Links find at least 15 points more than plain, and the whole interval is above 0. Links also find more than links switched off, with the whole interval above 0 |
| B, the same for less | Links find no more than 10 points less than plain, and the cost is at least 20 % lower. Both hold for the whole interval. Links also cost less than links switched off, with the whole interval above 0 |

- A or B has to hold with the links of each reader. If it holds with one only, the page says so, and it is no `PASS`.
- Neither holds for a model if the share of false alarms with links is more than 10 points above plain.
- `PASS`: A or B holds for at least one model. The page says which one.
- `FALSIFIED`: links help neither model. For both, and with the links of each reader, the whole interval of the gain is below 15 points. The whole interval of the saving is also below 20 %, or the whole interval of what is found is more than 10 points below plain.
- `INCONCLUSIVE`: anything else. This includes the case that links beat plain, but not links switched off: then the command helps, and nothing shows that the links do.

If a model with plain tools does as well as the other one with links, and costs less, the page says so first. Then changing the model saves more than adding links. All four combinations are shown.

## Expected result

Written before the pilot, so that it can be wrong.

- **Pilot:** agents with plain tools mostly do a read-through and find 11 or 12 of the 12. The main run goes to larger documents. There is a sign of this already: in its second check, the Gemini model got the documents without links, and named the planned place in 60 of 60 conflicts, 40 of them hidden. It is another model, and it had many changes in one session.
- **Main run:** links help more there, first with the cost. Whether they also find more is open.

## Limits known now

- The changes are made up. Real changes may be less clear.
- All tested agents are Claude models, and so are most readers of the answer key.
- What is hidden depends on the search script. How agents search is what this study has to show.
- In the pilot, the links always hold the planned place. This favours them. The key can still miss a place that no reader and no agent named.
- Two readers are two samples of how links can come out. In annotation-fidelity/01, an agent's graph held 43.6 % of the needed links, by a key that is itself what two AI readers agree on.

## Cost

| Step | Sessions | List price, a rough guess |
|---|---|---|
| Write and check the changes | 6 | 4.24 dollars for the writing, and some Gemini quota |
| Pilot, plain tools | 32 | 3 to 6 dollars. It was 2.04, and some Gemini quota for the judging |
| Pilot, links, for each model with a gap | none, because no model has a gap | 0 |
| Answer key for larger documents | open | open, priced after the set is chosen |
| Trial with real commits, plain tools | 2 of 6 | 1 to 5 dollars for all 6. The 2 cost 0.28 |
| Trial on the candidates, about 10 rules each | open | priced from the pilot, with the larger size in mind |
| Main run | open | priced from the trial |

## Order of work

1. [x] Write the changes.
2. [x] Check them with the Gemini model, and 20 of them once more with another AI. A person confirms the obvious conflicts among these.
3. [x] Build the command, the request, the scorer, the judging step, the script that copies the links, the script that names the way of working, and their tests. Dry run without a model: [pilot.py](scripts/pilot.py) `check`.
4. [x] Pilot with plain tools. Judge the places that are not in the key. No model has a gap, so there are no sessions with links.
5. [x] Trial on larger documents with plain tools. It showed no gap, so the study stops here.

Not done, because the study stopped:

- Choose the documents of the main run. Make the links, the tasks and the answer key, each apart from the others.
- Set the sizes and prices. Freeze and push the plan. The tasks and the answer key of the main run are held back, with their hash in the lock file.
- Main run, score, read the misses, write the result.

Still to do:

- [ ] Publish the held-back files of studies 01 and 02: the tasks and answer keys, the readers' lists that they were made from, and the logs, answers and judgements of all sessions. They stay held back until it is clear that no later study needs these tasks.
