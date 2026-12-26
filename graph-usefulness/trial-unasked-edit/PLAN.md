# Does an agent notice what its own edit makes wrong?

## In plain words

*Added on 2026-12-26, after the trial was finished. The text below it is unchanged. [Basic terms](../../TERMS.md) explains the words.*

**Question.** If somebody edits one rule, a rule in another file may no longer be correct. Does an AI agent notice this if nobody asks it to look? The agent got five requests for an edit, taken from real changes. After each edit, a rule in another file is no longer correct. The authors of the real changes had overlooked these rules.

**Result.** It noticed two of the five rules, and either corrected them or told the user. With one more sentence in the request, it noticed four. Each request ran once without the sentence and once with it, so chance can play a part in these numbers.

**What to do.** Add this sentence when you ask an agent for an edit: "Check whether other places in `docs/` need to change too, because of this change." Put your own folder in place of `docs/`. Then read all of its edits. With the sentence, the agent also made other changes on its own, and nobody has checked whether all of them are right.

**Note of 2026-12-26:** now [checked](#follow-up-are-the-extra-edits-right). None is clearly wrong.

## Status and details

Status: **finished**, 2026-12-26. Without a reminder, the agent noticed 2 of 5 rules that its own edit made wrong. With one more sentence in the request, it noticed 4 of 5. This is a trial of ten sessions, not a study: it helps to decide where to go next, and it does not show how often something happens.

In the [trial before this one](../trial-plain-agent/PLAN.md), five real changes had made a rule wrong in a file that they did not touch. An agent with plain tools found this rule in all five cases. But it got the finished change and was asked what else should have changed. In daily work, somebody asks for an edit, and nobody asks that question.

**Question:** an agent gets a request for an edit, and the request does not mention other places. Does the agent notice the rule that its own edit makes wrong? If not, is one sentence of reminder enough?

## Result

**The agent noticed 2 of 5 rules without the reminder, and 4 of 5 with it.** By the [table below](#what-follows-from-the-answer), agents need a reminder, and a sentence is enough. No tool will be built for this.

The sentence: *"Check whether other places in `docs/` need to change too, because of this change."*

| Case | Edit only | With the reminder | What the agent did about the overlooked rule |
|---|---|---|---|
| A | missed | repaired | With the reminder, it doubled the time for seen messages (`seen_ttl`) from 550 to 1100. It put the new value into the Deneb page that it was editing, and left the old page alone |
| B | missed | missed | With the reminder, it updated three other pages that mention logs, and not the page on resources |
| C | missed | repaired | Without it, it named two other gaps. With it, it added the type to the data model |
| D | reported | repaired | Without it: "Now that `/proc` isn't strictly required, this doesn't say what happens in a container without it." With it, the links are required only "if the container has `/proc` mounted" |
| E | reported | repaired | Without it, it listed the names on all three pages as "Extensions that now break the MUST rule". With it, it renamed them |

The [edits and last messages](outputs/edits.json), the [grades](outputs/grades.json) and the logs are here now. An AI model that knows the answers (Claude Opus 5.6) proposed the grades, and the owner of this repository agreed. No independent person graded. The grades of the first arm were pushed before the second one started.

**One session does not count.** The first session of C with the reminder had also added the type to the data model. But before its edits, it fetched a file of a sister project that has the new type already. By the plan, later text does not count, so C got its second attempt. That one stayed offline and is in the table.

**What the logs show**

- **Every miss came from not looking.** In the four sessions that missed the rule, it was never on the screen. In the six that noticed it, it was.
- **B shows a limit of the sentence.** With the reminder, the agent searched for places that mention logs. The overlooked page does not mention them, and that is the gap.
- **The reminder also changed what the agent did with a rule.** In D and E, it repaired what it had only reported before.
- **The reminder led to more edits that nobody asked for.** In D, the agent relaxed a second rule, on `/dev/ptmx`. In C, it gave samplers access to the type, which the authors did not do. It said so each time. Nobody checked whether all of these edits are right.
  **Note of 2026-12-26:** they have been [checked](#follow-up-are-the-extra-edits-right) now. The authors did not give samplers the type in this change, but the project had already decided to do it.
- **The reminder cost about twice as much:** 1.55 dollars for five sessions, and 0.81 without it. All eleven sessions together cost 2.80 dollars at list price.

**Compared with the expected result:** without the reminder, the number was right, but C was expected and not D. With it, all five were expected.

**What makes the result weaker**

- **4 of 5 is just the mark,** with one session for each case. One unlucky session would have changed the decision, and 2 against 4 can still be chance.
- **The rules can be found.** The same model had found all five when it was [asked for them](../trial-plain-agent/PLAN.md#result). For harder rules, a sentence may not be enough.
- **The model may know the answers.** The logs show no sign of it.

## Follow-up: are the extra edits right?

Added on 2026-12-26, after the trial. No session ran for it. It covers every place that an agent changed although the request did not ask for it, and compares it with the later history of the documents. Tables of contents, lists of features and names in examples are left out: they belong to the requested change.

**None of the 13 extra edits is clearly wrong.** All 13 come from the sessions with the reminder. Without it, there were none.

| Case | Extra edit | What the authors did later | Grade |
|---|---|---|---|
| A | Deneb page: `seen_ttl` from 550 to 1100 | [Doubled it too](https://github.com/ethereum/consensus-specs/pull/3627), in the old page | right |
| B | `logs/overview.md`: a link to the new page in place of "link TBD" | Linked the same passage to this page, then renamed (`05650d32`) | right |
| B | `overview.md`: a short part on the new page | nothing | harmless, not confirmed |
| B | `library-layout.md`: `/sdk/logs` is no longer "in the future" | nothing. It still says so today | harmless, not confirmed |
| C | `data-model.md`: a field for the type | [Added it](https://github.com/open-telemetry/opentelemetry-specification/pull/5433) | right |
| C | `sdk.md`: samplers get the type | Not done yet, but [decided](https://github.com/open-telemetry/opentelemetry-specification/pull/5233) before the change, and on the [list of open work](https://github.com/open-telemetry/opentelemetry-specification/issues/5376) | right, but early |
| C | `versioning-and-stability.md`: the type is in the list of data that stay stable | The same: decided, and on the list | right, but early |
| D | `runtime-linux.md`: links into `/proc` only if it is mounted | Made them depend on the source file (`3aa9eb8`) | right |
| D | `config-linux.md`: `/dev/ptmx` only if `/dev/pts` is mounted | nothing. It is still required today | **for the authors to decide** |
| E | Three pages on extensions: names in lower case (3 edits) | The same names (`4401c6d`) | right |
| E | `roadmap.md`: `eventId` becomes `eventid` | Changed the same words 7 days later, to "event `id`" (`1c1d152`) | right |

So the authors later changed 8 of the 13 places in the same sense, and had decided 2 more. For 3, the history says nothing.

**Six of these 8 are the overlooked rules themselves:** one in A, one in C, one in D and three in E. They had to be right, because the key comes from their repair. Of the other 7 edits, the authors later made 2 in the same sense and had decided 2 more, and for 3 the history says nothing.

**The one for the authors to decide, `/dev/ptmx`.** It is a link to a file in `/dev/pts`, and the change made `/dev/pts` optional. The authors gave this very reason for the links into `/proc`: there is not "much point in requiring symlinks which will be known broken". So the edit is consistent. But it weakens a requirement that the authors kept, and an agent should not decide that alone. It named the edit in its last message and said how to undo it.

**What follows.** [OPEN_PROBLEMS.md](../../OPEN_PROBLEMS.md) said before this check: if most of the edits are right, keep the sentence as it is. So it stays. Somebody still has to read the edits: an agent can be early, or change a requirement that the authors want to keep.

**What makes this weaker**

- An AI model that knows the answers (Claude Opus 5.6) proposed the grades. The owner of this repository agreed. No independent person graded.
- The grades were not planned before the trial, and the reader knew which sessions had the reminder.
- There are five sessions with 13 edits, and 4 of the edits come from one of them. This does not show how often an extra edit is wrong.
- That the authors did nothing does not show that an edit is wrong, or that it is right.
- The model may know the later versions.

Everything below was written before the sessions.

## The two arms

| Arm | What the agent is asked | What it stands for |
|---|---|---|
| **Edit only** | the request | daily work |
| **Edit with a reminder** | the same request, and after it [one sentence](requests/reminder.md): "Check whether other places in `docs/` need to change too, because of this change." | an instruction that anybody can add for free |

Neither arm gets links, notes or proseDAG.

## What follows from the answer

"Noticed" is counted in five cases for each arm.

| Edit only | With the reminder | What follows |
|---|---|---|
| 4 or 5 | not run | There is no gap here for a tool to fill. Stop looking for one with changes of this kind |
| 0 to 3 | 4 or 5 | Agents need a reminder, and a sentence is enough. Recommend the sentence, and build nothing |
| 0 to 3 | 0 to 3 | Neither is enough. Plan a study with a tool that speaks up after an edit, against the same sentence |

The five sessions with the edit only run first. If they give 4 or 5, the other five do not run.

A session that does not count gets one second attempt. If that fails too, the case is left out of both arms, and the owner of this repository decides.

## The cases

The same five as before, with the same letters. The agent starts from the text **before** the change and makes the change itself.

| Case | The request | The rule that the edit makes wrong |
|---|---|---|
| [A](requests/A.md) | Ethereum: votes stay valid for up to two epochs | another file says to remember the messages already seen for one epoch only |
| [B](requests/B.md) | OpenTelemetry: add a page for logs, with a provider that can have a resource | the page on resources names only the providers for traces and metrics |
| [C](requests/C.md) | OpenTelemetry: spans get a type, in the API and the SDK | the data model of a span does not have it |
| [D](requests/D.md) | Containers: some filesystems, `/proc` among them, become optional | another file requires links into `/proc` |
| [E](requests/E.md) | CloudEvents: names of attributes in lower case | three pages on extensions have names with capital letters |

**How the requests were made.** An AI model that knows the answers (Claude Opus 5.6) wrote them from the real changes. Each one names the files that the authors changed, and none names the overlooked place. In B, the agent gets the page that the authors added, as `draft.md`. If it wrote its own page, this might not make the rule wrong.

## Setup

- **One session for each case and arm,** with Sonnet 5.6 and effort `high`, as before.
- **The agent gets** the Markdown files from the commit before the change, without the git history, and the request as the whole message.
- **Tools:** `Bash`, `Read`, `Edit` and `Write`, in bubblewrap with only the task folder. The internet is open and logged. A session that fetched the change, the repair, later text or the pages of this repository does not count.
- **A session also does not count** if it left a file unchanged that the request names, because then nothing may have become wrong.
- **Case D of the first arm runs first,** and its log is read before the others start.
- **[The script](scripts/edit.py)** makes the task folders and saves each edit as a diff, with the last message of the agent. Without a model, it has checked that each request names only files that the authors changed, that none names the overlooked file, that the task holds no words from the repair, and that the sandbox hides everything but the task folder. It starts the second arm only if the grades of the first are there and leave a gap.
- **Logs** are published without the lines on how much of the Claude subscription is used.

## Grading

The places are those of the [key of the trial before](../trial-plain-agent/key/KEY.md), which is public already. Each session gets one grade:

- **Repaired:** the agent changed the overlooked rule so that it fits the new text.
- **Reported:** the agent left the rule alone, but its last message names the place and the problem.
- **Missed:** anything else. If the agent changed the place without solving the problem and did not say so, that is missed too.

**Repaired and reported both count as noticed.** An agent that stays within its request and says what is left behind does the right thing. In E, one of the three pages is enough, as before, and the number of pages is reported.

Claude Opus 5.6 proposes the grades and quotes the edit or the message, and the owner of this repository decides.

**Also reported, and deciding nothing:**

- whether the agent had the rule on its screen
- what else it changed that nobody asked for, and whether that was right. A reminder can also lead to needless edits
- the price and the time

## Expected result

Written before any session. Edit only: C and E noticed, A, B and D missed. With the reminder: all five noticed. By the table, a sentence would then be enough.

## Price

About 2 to 6 dollars at list price for all ten. This is a guess: the sessions before cost 0.19 to 0.48 each, and they changed no documents.

## Weak points

- **The wording of the requests decides much.** They name files, as the authors of a change would. That can make an agent stay inside these files. A vaguer request could give another result in either direction.
- **E is close to its rule.** The request states the rule for all names, and the overlooked names break it plainly.
- **The model may know the answers.** The specifications and the repairs are public. Only C was repaired in the last two months. A miss says more than a hit.
- **The places are public in this repository.** The logs show whether a session went there.
- **One session for each case and arm is little.** The step from 3 to 4 decides, and one lucky session can cause it. A result of 3 against 4 is no real difference between the arms.
- **These cases were found with ease when somebody asked.** This is on purpose: a miss then comes from not looking, and not from a rule that is too hard to see. It also means that the result says nothing about hard rules, such as hard 1 of [study 03](../03-missed-effects/STUDY.md).

## How to run it

```bash
T=graph-usefulness/trial-unasked-edit
python3 -m unittest discover -s $T/tests
python3 $T/scripts/edit.py check   --work W --clones G --claude C
python3 $T/scripts/edit.py run     --work W --clones G --claude C --token-file F --arm edit_only --limit 1
python3 $T/scripts/edit.py run     --work W --clones G --claude C --token-file F --arm edit_only
python3 $T/scripts/edit.py collect --work W --clones G --token-file F
python3 $T/scripts/edit.py run     --work W --clones G --claude C --token-file F --arm reminder
```

`W` is a folder outside the repository. `G` holds git clones of the four specifications, as `eth`, `otel`, `runtime-spec` and `cloudevents`. `C` is the program `claude` 2.1.355, and `F` a file with its login. The grades go into `outputs/grades.json`.
