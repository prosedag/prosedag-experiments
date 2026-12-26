# Open problems

What the studies have shown to go wrong and not solved. As of 2026-12-26.

A problem is on this list if it was **seen in a study or trial**, and if **an answer would change something**. Things that nobody has tested are listed [apart](#not-tested), because they may turn out to be no problem. The order is the suggested order of work.

Most of the evidence is one or a few sessions with Claude models. It shows that something happens, and not how often.

## 1. Edits that nobody asked for may be wrong

One sentence, "Check whether other places in `docs/` need to change too, because of this change", raised the number of overlooked rules that an agent noticed from 2 of 5 to 4 of 5. It also led to 13 edits that the request did not ask for. Without the sentence, there were none.

**These edits have been [compared with the later history](graph-usefulness/trial-unasked-edit/PLAN.md#follow-up-are-the-extra-edits-right), and none is clearly wrong.** The authors later changed 8 of the 13 places in the same sense, and had already decided 2 more. For 3, the history says nothing. One of these relaxes a requirement in a specification for containers, and the authors kept it. An AI model proposed these grades, and the owner of this repository has not decided on them yet.

- **If the owner agrees:** keep the sentence as it is, tell people to read the edits, and move this problem to [Closed](#closed).
- **If the relaxed requirement counts as wrong:** think about a sentence that lets the agent report such places and leave them alone. Test it on the same cases before recommending it.

## 2. A page is overlooked because the new thing is missing from it

OpenTelemetry describes three kinds of data: traces, metrics and logs. For traces and metrics, it already had a "provider", the object through which a program starts to produce such data. A new page added one for logs. Another page, on resources (what the data comes from), lists the providers, and it went on to name only the two old ones. The agent that made the edit [searched for places that mention logs](graph-usefulness/trial-unasked-edit/PLAN.md#result). The page does not mention them, and that is the gap. The agent missed it with and without the reminder.

It can be found: when an agent was [asked what the change had left behind](graph-usefulness/trial-plain-agent/PLAN.md#result), it searched for places that name traces and metrics together, and found the page.

**proseDAG does not close this gap by itself.** In a small test with version 0.4.2, a rule that lists the providers had links to the providers for traces and for metrics. Then a new page added a provider for logs. `prosedag diff` named the new provider, and did not name the list. It named the list only when the text of an old provider changed. The reason is that `diff` follows links that exist, and nothing links the list to a member that is new.

- **Cheapest next test:** collect a few more real changes that add a member to a group, such as a new signal, type or role. Compare the reminder with one that also says to look for places that list the other members.
- **If the longer reminder helps:** recommend it.
- **If it does not:** this is a gap that a sentence does not close, and a reason to think about a tool again.

## 3. A model sees the dependency and does not see the problem

The case comes from the Ethereum specification. Builders offer the content of a block together with a bid, and a rule says to check that the builder is still active before a bid is passed on. After a change, a builder can leave just before the bid is used. The check can then accept a bid that is refused later. The authors repaired this after 73 days.

In [study 05](graph-usefulness/05-place-or-reason/STUDY.md#structure-and-validity), three of eight sessions described what the change had broken. None of the eight reported the overlooked rule. One named the rule and left it out of its answer, because it found the check still useful for sorting out bids. A list of places did not help, and neither did notes with the reasons.

This is one case, and [a disputed one](graph-usefulness/03-missed-effects/STUDY.md#result): the rule does not say at which moment the builder has to be active. If it means the moment after the builder has left, the rule was never wrong.

- **Cheapest next test:** find a second case of this kind, where it is clear that the rule became wrong. Ask two separate questions: which places have to be checked, and which of them are wrong.
- **If models fail there too:** a tool should ask a person to judge, and not leave the judgement to the model.
- **If they do not:** drop this problem. It came from one unclear rule.

## 4. The answer keys are incomplete

An answer key is the list of correct answers that a session is graded against. Here it comes from a real repair: the authors changed something, and later corrected a place that they had overlooked. A key made from one repair holds only what they noticed at that time. In studies [03](graph-usefulness/03-missed-effects/STUDY.md#result) and [05](graph-usefulness/05-place-or-reason/STUDY.md#structure-and-validity) and in the [trial with a plain agent](graph-usefulness/trial-plain-agent/PLAN.md#result), models named gaps that the authors closed later and that the key did not have. So an extra answer is not always a false alarm, and false alarms cannot be counted well. Problem 1 needs this too.

- **Cheapest next test:** for the five cases of the trials, compare every place that a session named with the whole later history of the documents. Count how many are later repairs, how many are wrong, and how many stay open. Issue [#5](https://github.com/prosedag/prosedag-experiments/issues/5) collects more real edits.
- **If the history settles most of them:** make it a part of every key.
- **If most stay open:** a person has to judge the extra answers, and studies have to be small enough for that.

## 5. Nothing shows what a graph lacks

In [annotation-fidelity/01](annotation-fidelity/01-needed-links/STUDY.md#result), the tool reported no problem, and the graph held 43.6 % of the needed links. In [study 04](graph-usefulness/04-blind-links/STUDY.md), three graphs of the same text all lacked the same link. So making a graph again and comparing the two does not show every gap.

**This matters only if graphs turn out to be useful,** and that is not shown. No test is suggested until then. For now, a page about `prosedag check` should not suggest that a clean report means a complete graph.

## Not tested

These may be no problem at all. Try a model with plain tools first. It has closed most gaps that were expected.

- **Indirect effects:** a change makes one rule wrong, and correcting that rule makes another one wrong, two or more steps from the change.
- **Many places:** ten or more, scattered over plain prose.
- **Documents that depend on each other.** In [graph-usefulness/01](graph-usefulness/01-room-for-links/STUDY.md), only 4 of 342 needed places were in another document.
- **Weaker models, and models of other makers** as the agent under test.
- **Cost:** does a graph save reading where a search would find the place too? The making of the graph counts as cost.
- **Defects that `prosedag check` does not report:** a citation of the wrong node, or a premise that was removed.
- **How often** a change makes a rule elsewhere wrong in daily work. The cases so far were picked, so they do not say.

## Closed

Do not start these again without a new reason, such as a new kind of case, another kind of link, or a clearly different model.

| Idea | Why it stopped |
|---|---|
| Links that lead a model to an overlooked rule | A model with plain tools [found the rule in 5 of 5 cases](graph-usefulness/trial-plain-agent/PLAN.md#result) when asked. For the Ethereum rule of [problem 3](#3-a-model-sees-the-dependency-and-does-not-see-the-problem), which models missed even when asked, [none of three graphs led there](graph-usefulness/04-blind-links/STUDY.md) |
| Lists of places, or notes with reasons, that should make a model report an error | [Neither helped](graph-usefulness/05-place-or-reason/STUDY.md#result) |
| `prosedag check` for broken structure that a model would overlook | Two models that were asked [found all 8 defects](check-benefit/01-broken-structure/STUDY.md). `check` is still faster and cheaper |

## Keeping this list

When a study or trial ends, update this page in the same pull request. Add what it saw go wrong, and move what it settled to [Closed](#closed), with a link to the result.
