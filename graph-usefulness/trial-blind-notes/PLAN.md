# Would an agent write down what later breaks?

## In plain words

*Added on 2026-12-26, after the trial was finished. The text below it is unchanged. [Basic terms](../../TERMS.md) explains the words.*

**Question.** Some rules are right only because something else is true, and they do not say so. An AI agent reads a specification and writes notes on the conditions that its rules rely on. Later, somebody changes the specification, and one of these conditions no longer holds. Is it in the notes?

**Result.** Yes, in two of three cases. In one of the two, the agent may have known the changed specification from its training. But both notes are hard to find after the change. Each note names a passage that its rule relies on, but the change was made in a different passage.

**What to do.** After a change, ask an agent which rules are now wrong because of it. In a [later trial](../trial-plain-agent/PLAN.md), this worked in all five cases, without any notes. Notes that are written in advance help only if somebody sees them at the time of the change. So the larger study that this page describes was cancelled.

## Status and details

Status: **finished**, 2026-12-26. The agent wrote down two of the three assumptions, and one of these two is a hidden condition. But the links in both notes point to places that the later change left alone. This is a trial of three sessions, not a study: it shows what is possible, not how often.

Some rules are right only because something else holds, and they do not say so. When that something changes, nobody notices that the rule is now wrong. In [study 05](../05-place-or-reason/STUDY.md), both sessions of the larger model saw such a dependency when a note stated it. But the notes were written by somebody who knew the answer.

**Question:** an agent sees a specification as it was before a change, and is not told which change will follow. It may write 30 notes on what the rules of one file rely on. Is the assumption that later broke among them?

## Result

| Case | Grade | Notes | What the agent wrote |
|---|---|---|---|
| A, hidden condition | **missed** | 26 | The nearest is note 1. It stands at the right place, and says that the rows of bits belong to one committee "and can be compared bit by bit". It does not say that they must have the same length, or that a check must come first |
| B, hidden condition | **found** | 26 | Note 24: "A validator must appear at most once in the PTC, or the set drops a repeated signer's bit and the aggregate signature no longer matches" |
| C, list that must be complete | **found** | 29 | Note 2: "A new kind (such as a synchronous gauge) would have no default aggregation, and would also be missing from the monotonicity table" |

All three sessions counted at the first attempt, and none used the internet. They took 3 to 4 minutes each and cost 2.75 dollars at list price. Every quote is in the text. The [notes](outputs/notes.json), the [grades](outputs/grades.json), the [key](key/KEY.md) and the logs are here now. An AI model that knows the answers (Claude Opus 5.6) proposed the grades, and the owner of this repository agreed. No independent person graded.

**By the table below, the next step is a study with more cases,** because one hidden condition was found.

**Compared with the expected result:** the guess was right about C, and wrong about both A and B.

## What makes the result weaker

- **C may be memory.** The agent names the very instrument that was added later. The text that it got does not mention it. It can also be a guess, because an asynchronous gauge was there.
- **B may be memory too.** The log shows no sign of it.
- **The note in B is number 24 of 26,** and the request asked for the most important ones first. With a limit of 20, it would be missing.
- **The folder also held later versions of the specification.** In case A, the agent read parts of them. At least five of its notes (1, 2, 8, 10 and 16) name assumptions that a later version really broke, but it could look that up. The change of case A was not in the folder, so the grade stays.

## Looked at after the sessions

These points decide nothing. [A script](outputs/exploration/flagged.py) compares the notes with the real changes, section by section.

- **The links would not have led to the notes.** In B, the link goes to the function that splits validators into committees. The change was in `get_ptc`, which uses that function. In C, the link goes to a list of instruments that the change did not touch.
- **Other ways lead there.** In B, the rule itself calls `get_ptc`, so following that name finds it. In C, the note stands in a section that the change edited.
- **Somebody would have to read more than one note.** The number of notes whose link, or whose own rule, is in a changed section:

| Case | By the link | By the rule itself | Is the right note among them? |
|---|---|---|---|
| A | 1 | 11 | there is none |
| B | 3 | 5 | no |
| C | 4 | 5 | yes, by the rule itself |

- **The agents also reported problems that nobody asked for.** One is a contradiction in the Ethereum text: `phase0/p2p-interface.md` says that the first finalized root is all zeros, and `get_forkchoice_store` sets it to the root of the first block. Both passages are there. Nobody checked whether it matters, and nobody checked the other reports.
- **Not all 81 notes were checked.** The plan promised a list of those that are wrong on reading. That is not done. Only the notes named on this page were compared with the text.

## What comes next

**An agent can write down the right assumption. That is not enough if nothing brings it up when the change arrives.** So the next study should not only ask whether the right note exists. It should ask whether the note comes up after the real change, and among how many others. It should also use changes that are too recent for the model to know, and leave later versions out of the folder.

## Follow-up: are links needed to bring up a note?

Added on 2026-12-26, after the trial. No model ran for it. [A script](outputs/exploration/bring_up.py) made the [numbers](outputs/exploration/bring_up.json). They decide nothing.

**1. The notes of the trial.** When the real change arrives, which notes come up?

| A note comes up if... | B | C | Other commits: median, most |
|---|---|---|---|
| its link points to a changed section | 3 of 26, without the right one | 4 of 29, without the right one | 0, 11 |
| its rule was edited | 5 of 26, without the right one | 5 of 29, **with the right one** | 0, 25 |
| its rule was edited, or uses the name of something that was | 6 of 26, **with the right one** | 5 of 29, **with the right one** | 0 to 3, 26 |

The last column is about 155 other commits near the three changes, also those of case A. Most of them bring up few notes, and some bring up nearly all. Names that more than a tenth of the sections in a folder use are ignored. This limit comes from study 04. It was added after a first run without it had brought up 23 of 26 notes in B.

**2. More changes, without notes.** The collection has 15 real changes that made a rule wrong in a section that they did not touch. Does a script get from the change to that rule?

| The script follows... | Text like code (4 changes) | Plain prose (11 changes) |
|---|---|---|
| names of functions, constants and headings, in both directions | 2, in lists of 135 and 254 sections | **0** |
| Markdown links | 0 | **0** |
| terms from the changed lines, as in a text search | 2, in lists of 362 and 460 | 6, in lists of 2 to 110 |
| none of these gets there | 1 | **5** |

**What it suggests:**

- **Where rules have names, links may add little.** In B, following names was enough.
- **In plain prose, names lead nowhere, and a search for terms misses 5 of 11.** In these five, the change and the rule share no such term. For example, a change made `/proc` optional, and another file went on to require links into `/proc`. Another change added a provider for logs, and a rule went on to name only the providers for traces and metrics. If links help anywhere, it is here.

**Weak points.** The cases come from messages in which the authors named the cause, so they do not show how often this happens. An AI model (Claude Opus 5.6) chose them, and it also judged that each rule was right before the change. Three of the 15 are arguable, one of them among the five. A list of sections is not what a model does: it can search in its own words, and it can read a short document in full. So the next question is whether a model with plain tools finds these five. Added later on the same day: [it found all five](../trial-plain-agent/PLAN.md#result), so the study with more cases is not planned any more. The "5" in the table counts only sections that the repair edited. With passages next to them, [it is 3](../trial-plain-agent/PLAN.md#result).

Everything below was written before the sessions, except the note about the key.

## What follows from the answer

| Found | What follows |
|---|---|
| At least one of the two hidden conditions | Plan a study with more cases. Its notes are links in proseDAG, so that a change to one end points to the other |
| Only the incomplete list | Automatic notes are useful for lists only. Try first whether a script without a model finds such lists |
| None | Drop automatic note writing. Notes stay something that authors write themselves |

A session that does not count gets one second attempt. If that fails too, there is no answer for this case, and the owner of this repository decides.

## The cases

Three real changes in two public specifications. After each one, a rule in a section that the change had not touched was wrong, and the authors repaired it later. A script checked that the rule was there before the change and that the repair edited it. That it was right until the change is the reading of one AI model (Claude Opus 5.6).

| Case | Kind | The file | Repaired after |
|---|---|---|---|
| A | hidden condition | 122 KB, 121 sections | 74 days |
| B | hidden condition | 47 KB, 66 sections | 1 day |
| C | list that must be complete | 70 KB, 68 sections | 8 months |

Which changes and rules these are is in a key that stays private until the sessions are over (now published in [key/](key/KEY.md)). The script stops if the key is not the one with these SHA-256 hashes:

- `KEY.md`: `9d65061fe3e9dfc970102f1276547e45d67dab0c2bc51986d3ed2d9937d370a8`
- `cases.json`, the same places for the script: `88f147f9059ff2a3580f9172341f0302dbe1ffc7a8338a4f8edd7169ff0b42e5`

## Setup

- **One session for each case,** with Sonnet 5.6 and effort `high`, as for the graphs of study 04.
- **The agent gets** all Markdown files of the specification from the last commit before the change, without the git history, and [this request](task.md). The request names the file to annotate. It says that the text will keep changing, but not that the trial looks for one certain rule.
- **30 notes at most** in every case, so that the agent has to choose. Notes after the 30th do not count.
- **One session runs first,** and its log is read before the other two start.
- **Tools:** `Bash`, `Read` and `Write`, in bubblewrap with only the task folder. The internet is open and logged. A session that fetched the change, the repair or later text does not count.
- **[The script](scripts/notes.py)** makes the task folders and collects the notes. The sandbox and the logs are those of studies 01 to 03. Without a model, it has checked that each rule was there before the change and still after it, that the repair touched it, and that the sandbox hides everything but the task folder.

## Grading

Structure only. Nobody asks whether a rule is wrong. Each case gets one grade, by the words of the key:

- **Found:** a note at the right rule states the assumption, so that the later change makes the note false.
- **Link only:** a note connects the right two places, but does not state the assumption. It is reported and does not count, because it would be flagged by any change to the other place.
- **Missed:** anything else.

Claude Opus 5.6 proposes the grade and quotes the note, and the owner of this repository decides. All notes are published after the sessions, with the key.

**Also reported, and deciding nothing:** the position of the note in the list, how many notes there are, how many quotes are really in the text, and which notes are wrong on reading.

## Expected result

Written before any session: C found, A found, B missed.

## Price

About 2 to 6 dollars at list price. The graphs of study 04 cost 1.45 to 1.96 each.

## Weak points

- **One session for each case is little.** An agent that writes the right note half of the time would still miss both hidden conditions in one of four trials. So "none" is a decision about where to spend effort, and no proof.
- **The models may know the answers.** The specifications are public, and B and C were repaired one to three years ago. A hit in A says more, because both its change and its repair are from the last four months.
- **The request names the file.** An author who annotates a whole specification has more to choose from.
- **The request asks for exactly this kind of dependency.** That is the best case for automatic notes.
- **The cases were easy to find,** because the authors named the cause in the repair. Others may be harder.
- **Writing the note is only half of it.** In another case, the authors had written the reason next to a value. A later change made it false, and the value was corrected nine months later. Something has to connect the note to what it relies on. This is why the request also asks for that place.

## How to run it

```bash
T=graph-usefulness/trial-blind-notes
python3 -m unittest discover -s $T/tests
python3 $T/scripts/notes.py check   --work W --clones G --key K --claude C
python3 $T/scripts/notes.py run     --work W --clones G --key K --claude C --token-file F --limit 1
python3 $T/scripts/notes.py run     --work W --clones G --key K --claude C --token-file F
python3 $T/scripts/notes.py collect --work W --clones G --key K
```

`W` is a folder outside the repository. `G` holds git clones of the two specifications, as `eth` and `otel`. `K` is the folder with the key (`key/` here), `C` the program `claude` 2.1.355, and `F` a file with its login.
