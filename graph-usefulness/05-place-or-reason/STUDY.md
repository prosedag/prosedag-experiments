# Is it enough to point at the place, or does it take the reason?

## In plain words

*Added on 2026-12-26, after the study was finished. The text below it is unchanged, except for one dated note. [Basic terms](../../TERMS.md) explains the words.*

**Question.** The example in this study works like an auction. Computers in the Ethereum network check that a bidder is still active, and only then forward its bid. A change gave bidders a new way to leave. Now a bidder can pass this check and then leave, and the network forwards a bid that is refused later. So the old rule for this check may no longer be enough ([more on this case](../../TERMS.md#the-ethereum-case)). Two AI models had overlooked this before. Do they call the rule wrong if it is on a list of 17 rules to check? One list only names the rules. The other one also says what each rule relies on.

**Result.** No. Each model tried each list twice, and none of these eight sessions called the rule wrong. But three of them saw that a bidder can now leave after the check.

**What to do.** Do not expect such a list to make a model report an error. Ask it two separate questions: which rules need a check, and which are wrong? This is one case, and it is disputed: the rule does not say when the bidder has to be active, so one can also read it as right.

## Status and details

Status: **finished, `FALSIFIED`**, 2026-12-26. Neither the place nor the note made a model report the overlooked rule. But with the notes, both sessions of the larger model saw the dependency behind it, and then judged that the rule was fine.

**Note of 2026-12-26:** the last sentence says too much. Both sessions saw the dependency, but only one of them judged the overlooked rule. It decided that the rule "still works as a filter for forwarding bids". The other session never mentioned that rule. It judged the guide for the proposer, and found that text good enough. The numbers and the verdict do not change.

After a change in the Ethereum specification, one rule was wrong, and nobody noticed for 73 days. In [study 03](../03-missed-effects/STUDY.md), two AI models missed it too, in all four sessions. It is possible to build tools that lead a model to such places. That only pays off if the model sees the problem once it is there.

So this study skips the search. The answer is known, and the overlooked rule is on a list of 17 places. One list only names the places. The other one adds a note to each place that says what it relies on, as its author could have written it before the change.

**No tool can make these lists.** They are a test of the best case: if a model fails with them, it will hardly do better with a list that a real tool makes.

## Result

| Right answers | Plain (study 03) | Places only | Places with notes |
|---|---|---|---|
| Haiku 5.5 | 0 of 2 | 0 of 2 | 0 of 2 |
| Sonnet 5.6 | 0 of 2 | 0 of 2 | 0 of 2 |

All 8 sessions counted at the first attempt, and none used the internet. Six answer sheets are empty. The other two name one place each, and not the overlooked rule. By the table below this is `FALSIFIED`: neither helps. The numbers are in [RESULTS.md](outputs/RESULTS.md). The sessions cost 3.69 dollars at list price.

**Two sheets were hard to grade.** They give the right cause, but at another place: the guide for the proposer, who picks a bid for the block. The locked rule asks for the check on the network, so both count as missed. The owner of this repository left this to the recommendation of an AI model that knows the answer (Claude Opus 5.6), so no independent person graded. It does not change the verdict: there is one such sheet in each arm, and an arm needs 3.

## Structure and validity

**This reading was chosen after the sessions.** It decides nothing, and the numbers are small. The idea came from the owner of this repository: an answer has two parts.

- **Structure:** the model sees what depends on what. Here: a builder's exit is now applied before the bid is checked, so a bid that looked fine can fail.
- **Validity:** the model judges whether a text is wrong because of that.

A tool like proseDAG can only help with the first part. The locked grade needs both. So the closing messages were read too, where the models say what they considered and left out:

| Sessions that describe this dependency | Plain (study 03) | Places only | Places with notes |
|---|---|---|---|
| Haiku 5.5 | 0 of 2 | 0 of 2 | 0 of 2 |
| Sonnet 5.6 | 0 of 2 | 1 of 2 | 2 of 2 |

- **One session named the overlooked rule and left it out.** With the notes, Sonnet wrote that the rule "can now disagree with block processing in the same way. I didn't count it, because it still works as a filter for forwarding bids". The authors decided otherwise and repaired it.
- **Another one left out the whole finding.** It called the dependency its "closest call" and handed in an empty sheet, because the guide points to the function that makes the check.
- **The place in the guide was a real gap.** 164 days after the change, the authors [added the missing condition](https://github.com/ethereum/consensus-specs/pull/5889): "For external builders, the builder is active and is a payload builder." The condition was missing before the change too, so the change is only a part of the cause. The key does not have this place.

## What it means

- **For this model and this case, the last step was the judgement.** All three Sonnet sessions that saw the dependency were unsure whether it makes a text wrong. No list can settle that.
- **The notes may help with the structure.** 2 of 2 against 0 of 2 is a hint and no more. The note also says almost the same as the answer itself.
- **Haiku got nothing out of either list.** In several sessions it reported that it had checked all 17 places and that all still hold.
- **A key from one repair is too small.** This is the second time that a model named a gap which the authors closed later and which the key did not have. In study 03 it was a missing limit for bids.
- **The request may have made the models too careful.** It says that most places on the list may be fine. One Haiku session concluded that the list "is mostly decoys, so the real answer should lie outside it".

**What next.** As planned, this kind of test stops here: no further shortlists or notes that should make a model *report an error*. If there is a next study, it should measure the two parts apart from the start:

1. **Structure:** ask which places have to be *checked* after a change, and why. This is what a tool can deliver. Count it on more than one case.
2. **Validity:** let a model or a person judge each of these places, and compare with everything that the authors changed later, not with one repair.

The plan below mentions `diff-triage`. That was an unpublished draft of a study on shortlists. It is dropped, and the [topic page](../TOPIC.md#takeaways) says why.

**Compared with the expected result:** the guess was right about the places only. It was wrong about the notes: Sonnet was right in no session, and not in both.

Everything below was written before the sessions, except the list "Before the lock".

## Question

A model gets the documents after the change, the change, and a list of 17 places. Does it find the overlooked rule and say why it is wrong? Does it do so only when the list gives the reasons?

## Arms

| Arm | What the model gets | What it stands for |
|---|---|---|
| Plain (from study 03, not run again) | documents and change | today: 0 of 4 sessions were right |
| `places_only` | also [17 places](inputs/prompts/places_only.md), each with one quoted line | the best that a search tool could do for a reader |
| `places_with_reasons` | [the same 17 places](inputs/prompts/places_with_reasons.md), each with a note on what it relies on | the best that an author could leave behind |

The places, their order, the quotes and the [request](inputs/prompts/task.md) are the same in both arms. Only the reasons differ. All 17 places have one, so a reason does not mark the right place. For the overlooked rule it says:

> *Note*: `process_execution_payload_bid` makes the same check again later. The builder's status must not change in between, or the two can disagree.

**The notes copy the style of the authors.** The specification has many notes, and they name other rules by the name of the function, because that is how one refers to a rule there. Before the change, one of them already described a problem of the same kind: "Because execution request processing is deferred, a request in `parent_execution_requests` can invalidate a voluntary exit in the same block." So such a note is something that these authors write. They did not write one for this rule.

## Verdict and next step

Each arm has four sessions, two with each model. "Right" means the place and the reason, graded as in study 03.

| Verdict | Right with places only | Right with reasons | What follows |
|---|---|---|---|
| `PASS`: the reason helps | 0 or 1 | 3 or 4 | Stop the work on shortlists (`diff-triage`). Ask next whether an author, or an agent that writes the text, adds such notes without knowing what will change. Only then ask what a graph adds to them |
| `PARTIAL`: the place is enough | 3 or 4 | any | Shortlists are worth another look. Plan `diff-triage/01` again, with cases where its signal can work |
| `FALSIFIED`: neither helps | 0 or 1 | 0 or 1 | Stop both lines for problems of this kind. proseDAG stays a tool that checks and shows structure |
| `INCONCLUSIVE` | anything else, or a session is missing | | Read the logs. No further sessions without a new decision |

A missing session is checked first. [The scorer](score_study.py) applies this table. The result for each model is reported too, and decides nothing.

## The case

Hard 1 of study 03, with the same commits, documents and answer key. Builders got a new way to leave: a request in a payload, which is applied at the start of the next block. A network rule rejects bids of builders that are not active. After the change, it can let a bid through that the next block refuses, because the builder leaves in between. The authors [repaired it](https://github.com/ethereum/consensus-specs/pull/5580) 73 days later, and their text gives this reason.

## How the lists were made

- **The other 16 places were not picked by hand.** They come from the 35 sections that study 04 reached by following names from the change. [A script](scripts/make_lists.py) takes 16 of them by a hash of their headings.
- **One section was left out on purpose:** the check of the bid in the block. Study 04 treats it as a second place, so naming it could be right too.
- **The quotes and the reasons were written by an AI model that knows the answer** (Claude Opus 5.6). Every quote stands in the text before and after the change, and the script checks that.
- **The reasons use only what was there before the change.** None mentions exits, requests of builders or the new functions. They have 14 to 25 words.

## Setup

As in study 03: Haiku 5.5 and Sonnet 5.6, effort `high`, the tools `Bash`, `Read` and `Write`, and one task folder in bubblewrap. The request is the one of study 03 with one more paragraph, which says that there is a list, that most places on it may be fine, and that it may be incomplete.

A session that fetched the repair, or text from after the change, does not count. It gets one second attempt. A script points to logs that hold words of the repair, and a person reads them.

**Grading.** The reader sees the answers and the key, but not the arm or the model. An answer that repeats the wording of a note can still give the arm away.

**Also reported, and deciding nothing:** which places of the list a model opened (at least 80 % of the section was on its screen), how many places it named, whether it named one of the other 16 and why, the price and the time.

## Expected result

Written before any session. It changes no rule above.

- With places only, at most one of four sessions is right. The quoted line looks fine by itself.
- With reasons, Sonnet is right in both sessions, and Haiku in at most one. That would be `INCONCLUSIVE` or a narrow `PASS`.

## Price

About 3 dollars at list price for 8 sessions. The four sessions of this case in study 03 cost 1.54.

## Weak points

- **It is one case, and a disputed one.** The rule names a `state` and does not say which one. If it means the state after the parent's payload, the rule was never wrong. This study can show that a model sees the problem. It cannot show how often that would happen.
- **Four sessions for each arm are few.** If a model were right half of the time, an arm would still get 3 or 4 right in about 3 of 10 studies.
- **The reason is close to the answer.** Study 04 gave this as a ground against such a test. It is worth it now, because the arm with places only is new, and because "even the reason does not help" would end the question. A `PASS` only says that such a sentence works if somebody writes it.
- **The reason was written by somebody who knows the answer.** Whether an author would have thought of it is open. That would be the next study.
- **No proseDAG IDs, and no graph.** The function names already work as IDs, and a text search finds them. So a `PASS` says that written notes help, and not that a graph does. In plain prose, such as laws and contracts, rules have no such names. That is where IDs could add something, and this study does not test it.
- **The word "later" adds something.** The rule itself does not say that the check in the block comes later. The text does, in another place.
- **The list tells the model that there may be something to find.** So does the request of study 03, but a list says it more strongly. This is why both arms get one.
- **The plain sessions are older.** They ran on 2026-12-25 with the same models, program version and request, but not side by side with these.
- **The answer is public.** Study 03 has published the key, and the agents have internet access. The logs show what they fetched.

## Before the lock

- [x] Agree on the question, the lists and the verdict table.
- [x] Ask a reader who does not know the case to pick the odd one out of the 17 notes. If their first choice is the overlooked rule, rewrite the notes. An AI model that saw only the quotes and notes chose number 13 (30 % sure). **The overlooked rule, number 14, was its second choice** (13 %), because "the two can disagree" sounds like a report of an error. By chance, each note would get 6 %. So the notes do not give the rule away, but it may stand out a little. The note was not changed. After this check, the notes of numbers 4 and 15 were corrected, because they were inaccurate.
- [x] Runner, scorer and tests. No model ran for this:
  - The tests go through all 25 possible results of the two arms.
  - `check` passes: the rule is on both lists and not in the diff, the lists use only names from before the change, and the sandbox hides everything but the task folder.
  - As a trial, the four logs of this case from study 03 went through grading, collecting and scoring in a copy of the repository.
- [x] Commit, and lock with `ledger.py freeze`. The [lock file](manifest.lock.json) says `git_dirty`, because an unrelated folder, `diff-triage/`, was not committed. All files of this study were.

## How to run it

```bash
S=graph-usefulness/05-place-or-reason
python3 -m unittest discover -s $S/tests
python3 $S/scripts/runs.py check   --work W --repo G --claude C
python3 L freeze $S
python3 $S/scripts/runs.py run     --work W --repo G --claude C --token-file F
python3 $S/scripts/runs.py read    --work W --repo G
python3 $S/scripts/runs.py collect --work W --repo G
python3 L verify $S
```

W is a folder outside the repository, G a git clone of the specification, C the Claude Code program, version 2.1.355, F a file with its login, and L the `ledger.py` of study-folio 0.4.0. After `read`, a person writes the grades to `W/judged.json`. The runner uses the scripts of studies 02 and 03, which are finished and do not change.
