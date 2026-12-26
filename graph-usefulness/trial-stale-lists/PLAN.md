# Does an agent complete the lists that its edit makes stale?

## In plain words

**Question.** Somebody adds a new thing to a manual, such as a new way to send mail. Another sentence lists all the ways to send mail, and now one is missing. Does an AI agent that makes the edit notice this? In a [trial before](../trial-unasked-edit/PLAN.md), a reminder to check other places helped in most cases, but not in the one where a list lacked the new thing. This trial uses 11 real changes of this kind. In each one, the authors overlooked a list and completed it later.

**Result.** There is none yet. This is the plan, and no session has run.

**What to do.** If the short reminder is enough, keep it. If not, the trial tests a longer one that tells the agent to look for the other members of the group. The longer one is recommended only if it helps clearly.

## Status and details

Status: **planned**, 2026-12-26. It answers [problem 1](../../OPEN_PROBLEMS.md#1-a-page-is-overlooked-because-the-new-thing-is-missing-from-it) of the open problems.

A list is **stale** here if it names the members of a group and lacks a new one. The **members** are the things that it names. A list can be a table, a bullet list, or a sentence such as "as a header or as a query parameter".

## The two arms

| Arm | After the request, the agent reads |
|---|---|
| **Short** (`reminder`) | [the sentence of the last trial](requests/reminder.md): "Check whether other places in `docs/` need to change too, because of this change." |
| **Longer** (`longer`) | [the same, and one more](requests/longer.md): "If it adds a new member to a group, look for the places that name the other members of this group, also on the pages that you edit." |

The short arm runs first, with one session for each case. The longer arm runs only if the short one leaves a gap. There is no arm without a reminder, because the choice is between two sentences. Neither arm gets links, notes or proseDAG.

## What follows from the answer

"Noticed" is counted in 11 cases for each arm.

| Short | Longer | What follows |
|---|---|---|
| 9 to 11 | not run | The short sentence is enough. Keep it, and close problem 1 |
| 0 to 8 | at least 9, and at least 3 more than short | Recommend the longer sentence, here and in the [guide for agents](https://github.com/prosedag/prosedag/blob/main/docs/agentic_use.md#ask-for-the-other-places) |
| 0 to 8 | at most 8, but at least 3 more than short | It helps, and not enough. Run each case once more in both arms before recommending anything |
| 0 to 8 | anything else | The longer sentence does not clearly help. Keep the short one. A sentence does not close this gap, so think about a tool again, such as [`diff` for groups](https://github.com/prosedag/prosedag/issues/269) |

A session that does not count gets one second attempt. If that fails too, the case is left out of both arms, and the owner of this repository decides.

## The cases

The agent starts from the text **before** the change and makes the change itself.

| Case | The request | Size of the documents |
|---|---|---|
| [A](requests/A.md) | OpenTelemetry: a new instrument, the synchronous Gauge | 123 files, 1272 KB |
| [B](requests/B.md) | Laravel: a page on a new feature, Context | 96 files, 2767 KB |
| [C](requests/C.md) | OpenAPI: an API key can be sent in a cookie | 14 files, 283 KB |
| [D](requests/D.md) | Laravel: a WebSocket server, Reverb | 95 files, 2696 KB |
| [E](requests/E.md) | OpenTelemetry: an API for events and logs | 101 files, 1106 KB |
| [F](requests/F.md) | Laravel: mail through SparkPost | 58 files, 781 KB |
| [G](requests/G.md) | Laravel: a database driver for MariaDB | 96 files, 2730 KB |
| [H](requests/H.md) | OpenTelemetry: a new callback, `OnEnding` | 76 files, 888 KB |
| [I](requests/I.md) | Laravel: a package for forms on the command line | 91 files, 2547 KB |
| [J](requests/J.md) | OpenTelemetry: settings for the export of logs | 103 files, 1115 KB |
| [K](requests/K.md) | OpenTelemetry: a new kind of data point | 75 files, 704 KB |

[OpenTelemetry](https://github.com/open-telemetry/opentelemetry-specification) is a specification for monitoring software, [Laravel](https://github.com/laravel/docs) is a framework for web applications, and [OpenAPI](https://github.com/OAI/OpenAPI-Specification) is a format that describes web interfaces.

**How they were found.** A script searched the history of 13 collections of documents for small commits that add a member to a list, when the member had been in the documents for at least a week. An AI model (Claude Opus 5.6) read the hits and chose 12. The authors had needed between 48 and 785 days to complete these lists. One case was dropped before the plan, because the documents do not say whether the new member belongs in the list. Two of the 11 were known from [earlier work](../trial-blind-notes/PLAN.md).

**In 7 of the 11 cases, the stale list is on a page that the request names.** In the other 4, it is on another page. The two groups are reported apart, because the last trial had only lists on other pages. Which case belongs to which group is in the key.

**The key is private until the sessions are over,** because the agents have internet access. The script stops if the key is not the one with these SHA-256 hashes:

- `KEY.md`: `83a769136e3108a046335a2f6328936139d3a76014604135394bf4f450eea2af`
- `cases.json`, the same places for the script: `04ba4ea385a2256d92e26a6192f52758e60a1a794804c077f8362b8992d50e15`

**How the requests were made.** The same AI model, which knows the answers, wrote them from the real changes. Each one names all the files that the authors changed, and none quotes the stale list. Long new texts are given as drafts, so that all agents add the same words.

## Setup

- **Sonnet 5.6** with effort `high`, as in the last trial.
- **The agent gets** the Markdown files from the commit before the change, without the git history, and the drafts beside them. The request and the sentence are the whole message.
- **Tools:** `Bash`, `Read`, `Edit` and `Write`, in bubblewrap with only the task folder. The internet is open and logged. A session that fetched the change, the repair, later text or the pages of this repository does not count.
- **A session also does not count** if it left a file unchanged that the request names.
- **Case C of the short arm runs first,** because it is the smallest. Its log is read before the others start.
- **[The script](scripts/lists.py)** makes the task folders and saves each edit as a diff, with the last message of the agent. It starts the longer arm only if the grades of the short one are there and leave a gap.
- **Checked without a model:** each list was there before the change, and the change left it as it was. The request names the same files that the authors changed, and does not quote the list. The task holds no words from the repair. The sandbox hides everything but the task folder.

## Grading

There are two questions, and only the first one decides.

1. **Did the agent notice the gap?** *Repaired*: it completed the list. *Reported*: it left the list alone, and its last message names the place and what is missing. *Missed*: anything else. Repaired and reported both count as noticed. If the authors overlooked several lists, one is enough, and the number is reported.
2. **Is the entry right?** The new member can be in the list with a wrong value. The key says what fits.

Claude Opus 5.6 proposes the grades and quotes the edit or the message, and the owner of this repository decides. The grades of the short arm are pushed before the longer arm starts.

**Also reported, and deciding nothing:**

- whether the stale list was on the agent's screen
- noticed lists on pages that the request names, and on other pages
- edits that nobody asked for, compared with the later history as in the [last trial](../trial-unasked-edit/PLAN.md#follow-up-are-the-extra-edits-right). A longer sentence can also lead to needless edits
- the price and the time

## Expected result

Written before any session. Short: 7 of 11 noticed, and more often on pages that the request names. Longer: 10 of 11. By the table, the longer sentence would then be recommended.

## Price

About 4 dollars at list price for each arm. This is a guess from the last trial, where a session with the reminder cost about 0.31 dollars.

## Weak points

- **One session for each case is little.** If both sentences were equally good, the longer one would still be recommended by chance in up to 1 of 10 such trials.
- **The longer sentence was written by somebody who knows the cases,** and it describes exactly this kind of gap. The trial can show that it works where a new member is added. It cannot show that it does no harm elsewhere.
- **The cases do not show how often lists go stale.** The search finds only lists that somebody completed later.
- **The model may know the answers.** All documents are public, and only one of the 11 repairs is from 2026. Nine are from 2024 or earlier. A miss says more than a hit.
- **10 of the 11 cases come from two projects,** five from OpenTelemetry and five from Laravel. Other documents may differ.
- **The stale lists of this trial were overlooked by people.** Lists that people complete at once are not in it, so the cases may be harder than usual.

## How to run it

```bash
T=graph-usefulness/trial-stale-lists
python3 -m unittest discover -s $T/tests
python3 $T/scripts/lists.py check   --work W --clones G --key K --claude C
python3 $T/scripts/lists.py run     --work W --clones G --key K --claude C --token-file F --arm reminder --limit 1
python3 $T/scripts/lists.py run     --work W --clones G --key K --claude C --token-file F --arm reminder
python3 $T/scripts/lists.py collect --work W --clones G --key K --token-file F
python3 $T/scripts/lists.py run     --work W --clones G --key K --claude C --token-file F --arm longer
```

`W` is a folder outside the repository. `G` holds git clones of the three collections, as `otel`, `laravel` and `OpenAPI-Specification`. `K` holds the key. `C` is the program `claude` 2.1.355, and `F` a file with its login. The grades go into `outputs/grades.json`.
