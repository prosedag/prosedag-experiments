# Does a model see what experts missed?

Status: **running**, 2026-12-25. The results come when all sessions are done.

Rules in a long document often depend on each other. A shop promises delivery within 3 days, and another page says that customers can complain from day 4. If the promise changes to 10 days, the second rule is wrong too, although nobody touched it. Such places are easy to overlook, above all when the second rule does not mention the first.

[proseDAG](https://github.com/prosedag/prosedag) lets authors store which rule depends on which, so that the affected rules can be looked up after a change. Whether AI models need that is open. In our studies so far, they found every planned place with ordinary search. Those tasks may have been too easy. So this test uses real cases that the authors of the documents overlooked themselves and repaired only months later.

## Question

A model gets the documents right after a real change, and the change itself. It has plain tools: it can read, search and write its own scripts. Does it find the place that the authors left behind, and does it say why it is wrong?

| Result | When | What we do |
|---|---|---|
| No gap | Both models find both hard cases in all sessions | Stop the studies on finding things. proseDAG is then presented as a tool that checks and shows structure |
| Gap | A model misses a hard case in both of its sessions | Collect more repairs of this kind. Then test whether links help that model |
| Undecided | Anything between | Say so, and read the logs. No further sessions without a new decision |
| Look at the setup first | A model misses the control in both sessions | The request or the setup may be at fault. Nothing is said about the hard cases until that is clear |

If more than one line fits, the last line goes first, then the gap.

## Cases

Three changes from the public history of one technical specification, with 81 to 87 files and 1.1 to 1.3 MB of Markdown.

| Case | Repaired after | How it can be found |
|---|---|---|
| Hard 1 | More than two months | It takes several steps, and the reason is in the order in which things happen |
| Hard 2 | More than a year | The reason for an old rule went away. The change does not name that rule |
| Control | Ten months | One search for a name from the change |

The specification, the changes and the key are in `inputs/held_back/`. They stay out of git until the study is over, because the agents have internet access. The hash of that file is in `PLAN` in [effects.py](scripts/effects.py).

**How they were found.** A script listed changes in which one edited section names another one, in three document sets. Then an AI model (Claude Opus 5.6) read about 55 changes of this set, many of them only in part. Changes that carry a new input from function to function were left out, because an ordinary code checker finds what they miss. These three were chosen from the later repairs. No model under test was asked before.

**Who says what is right?** The authors, by their repair. In one hard case the repair does not name the change that caused the problem. We worked that out from the history: before the change, the situation could not come up.

## Setup

- Haiku 5.5 and Sonnet 5.6, effort `high`, with the tools `Bash`, `Read` and `Write`. Two sessions for each case and model, so 12 in all.
- Each session runs in bubblewrap and sees only its task folder: the documents after the change, the change as a diff, and the request. It has internet access, and the log shows what it fetched.
- The [request](inputs/prompts/task.md) asks which other places should have been changed as well. It says that there may be none. It does not say how to look.
- No session has links. This test only asks whether there is anything for links to improve.

## How answers count

A place alone is not enough, because a long list hits something by luck. Every answer sheet is read, and gets one grade:

- **Right:** it names the place and the reason. What counts as the reason was written down for each case before the first session.
- **Place only:** it names the place for another reason. This does not count as found.
- **Missed.**

The reader does not see which model wrote a sheet, but knows the key. Other places that a model names are read too and reported. They do not change the result.

Also written down for each session: how many places it named, the price, the time, how much was read, the searches, its own scripts, and the pages that it fetched. A session that fetched the repair, or text from after the change, does not show that a model can find the place. It is reported apart and counts as not complete.

**Added on 2026-12-25, after the first two sessions:** the script also reports whether the text of the place stood in something that the model read or searched. This tells a model that never got there from one that had it on the screen and did not see the problem. Links could only help with the first kind directly. It changes no grade and no rule.

## What we expect

Written before the first session. It changes no rule above.

- Both models find the control.
- Hard 2 is missed more often than hard 1, because nothing in the change leads to it by name.
- Sonnet names more places than Haiku.

## Order and price

1. Hard 1 with both models: 2 sessions. Then we read their logs.
2. The other 10 sessions.

Our guess is 2 to 5 dollars at list price. In the last trial on documents of this size, a session cost 0.02 dollars with Haiku and 0.26 with Sonnet, but these cases may need more work.

## Weak points

- **There are two hard cases.** They can show that a gap exists. They cannot say how often it happens.
- **The models may know the repair.** It is public, and may have been in their training. So a miss says more than a find.
- **In hard 2, the old rule was no longer needed.** It did no harm. One can argue whether it had to change, and this makes it the weaker case.
- **The model is asked.** It is told that a place may have been left behind. A model that only makes the change may not look at all.
- **The request was written by somebody who knew the cases.** It says in general words that a place can be wrong, no longer needed, or lack something. All three cases fit one of these.
- **A gap would not show that links help.** Somebody has to make the links without knowing the answers, and in [annotation-fidelity/01](../../annotation-fidelity/01-needed-links/STUDY.md) an agent's graph held only 43.6 % of the needed links.

## How to run it

```bash
S=graph-usefulness/03-missed-effects
python3 -m unittest discover -s $S/tests
python3 $S/scripts/effects.py check --work W --repo G --claude C
python3 $S/scripts/effects.py run   --work W --repo G --claude C --token-file F --limit 2
python3 $S/scripts/effects.py read  --work W --repo G
python3 $S/scripts/effects.py score --work W --repo G
```

W is a folder outside the repository, G a git clone of the specification, C the Claude Code program, version 2.1.355, and F a file with its login. The first command needs nothing else. The others also need `inputs/held_back/`, which is published when the study is over.
