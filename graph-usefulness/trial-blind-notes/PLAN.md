# Would an agent write down what later breaks?

Status: **plan and script are ready, no session has run**, 2026-12-26. This is a trial of three sessions, not a study: it has no `PASS`, and it shows what is possible, not how often.

Some rules are right only because something else holds, and they do not say so. When that something changes, nobody notices that the rule is now wrong. In [study 05](../05-place-or-reason/STUDY.md), both sessions of the larger model saw such a dependency when a note stated it. But the notes were written by somebody who knew the answer.

**Question:** an agent sees a specification as it was before a change, and is not told which change will follow. It may write 30 notes on what the rules of one file rely on. Is the assumption that later broke among them?

## What we do with the answer

| Found | What we do |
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

Which changes and rules these are is in a key that stays private until the sessions are over. The script stops if the key is not the one with these SHA-256 hashes:

- `KEY.md`: `9d65061fe3e9dfc970102f1276547e45d67dab0c2bc51986d3ed2d9937d370a8`
- `cases.json`, the same places for the script: `88f147f9059ff2a3580f9172341f0302dbe1ffc7a8338a4f8edd7169ff0b42e5`

## Setup

- **One session for each case,** with Sonnet 5.6 and effort `high`, as for the graphs of study 04.
- **The agent gets** all Markdown files of the specification from the last commit before the change, without the git history, and [this request](task.md). The request names the file to annotate. It says that the text will keep changing, but not that we look for one certain rule.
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

## What we expect

Written before any session: C found, A found, B missed.

## Price

About 2 to 6 dollars at list price. The graphs of study 04 cost 1.45 to 1.96 each.

## Weak points

- **One session for each case is little.** An agent that writes the right note half of the time would still miss both hidden conditions in one of four trials. So "none" is a decision about where to spend effort, and no proof.
- **The models may know the answers.** The specifications are public, and B and C were repaired one to three years ago. A hit in A says more, because both its change and its repair are from the last four months.
- **The request names the file.** An author who annotates a whole specification has more to choose from.
- **The request asks for exactly this kind of dependency.** That is the best case for automatic notes.
- **The cases were easy to find,** because the authors named the cause in the repair. Others may be harder.
- **Writing the note is only half of it.** In another case that we found, the authors had written the reason next to a value. A later change made it false, and the value was corrected nine months later. Something has to connect the note to what it relies on. This is why the request also asks for that place.

## How to run it

```bash
T=graph-usefulness/trial-blind-notes
python3 -m unittest discover -s $T/tests
python3 $T/scripts/notes.py check   --work W --clones G --key K --claude C
python3 $T/scripts/notes.py run     --work W --clones G --key K --claude C --token-file F --limit 1
python3 $T/scripts/notes.py run     --work W --clones G --key K --claude C --token-file F
python3 $T/scripts/notes.py collect --work W --clones G --key K
```

`W` is a folder outside the repository. `G` holds git clones of the two specifications, as `eth` and `otel`. `K` is the folder with the key, `C` the program `claude` 2.1.355, and `F` a file with its login.
