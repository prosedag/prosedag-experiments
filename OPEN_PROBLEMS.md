# Open problems

What the studies have shown to go wrong and not solved. As of 2026-12-26.

A problem is on this list if it was **seen in a study or trial**, and if **an answer would change something**. Things that nobody has tested are listed [apart](#not-tested), because they may turn out to be no problem. The order is the suggested order of work.

Most of the evidence is one or a few sessions with Claude models. It shows that something happens, and not how often.

## 1. The answer keys are incomplete

An answer key is the list of correct answers that a session is graded against. Here it comes from a real repair: the authors changed something, and later corrected a place that they had overlooked. A key made from one repair holds only what they noticed at that time. In studies [03](graph-usefulness/03-missed-effects/STUDY.md#result) and [05](graph-usefulness/05-place-or-reason/STUDY.md#structure-and-validity) and in the [trial with a plain agent](graph-usefulness/trial-plain-agent/PLAN.md#result), models named gaps that the authors closed later and that the key did not have. So an extra answer is not always a false alarm, and false alarms cannot be counted well.

A key can also ask for too much. In the [trial on scattered places](graph-usefulness/trial-scattered-places/PLAN.md#result), an agent read three changed places and left them out, because other text already covers them. That can be defended, although the authority did change them.

- **Cheapest next test:** for the five cases of the trials, compare every place that a session named with the whole later history of the documents. Count how many are later repairs, how many are wrong, and how many stay open. Issue [#5](https://github.com/prosedag/prosedag-experiments/issues/5) planned keys from more real edits. Those keys would have the same gap, so it is closed until this problem is settled.
- **If the history settles most of them:** make it a part of every key.
- **If most stay open:** a person has to judge the extra answers, and studies have to be small enough for that.

## 2. Nothing shows what a graph lacks

In [annotation-fidelity/01](annotation-fidelity/01-needed-links/STUDY.md#result), the tool reported no problem, and the graph held 43.6 % of the needed links. In [study 04](graph-usefulness/04-blind-links/STUDY.md), three graphs of the same text all lacked the same link. So making a graph again and comparing the two does not show every gap. `prosedag diff` has the same limit: it follows only the links in the graph, so it does not name a list that lacks a new member ([#269](https://github.com/prosedag/prosedag/issues/269)).

**This matters only if graphs turn out to be useful,** and that is not shown. No test is suggested until then. For now, a page about `prosedag check` should not suggest that a clean report means a complete graph.

## Not tested

These may be no problem at all. Try a model with plain tools first. It has closed most gaps that were expected.

- **Indirect effects:** a change makes one rule wrong, and correcting that rule makes another one wrong, two or more steps from the change.
- **Many places:** one change that affects ten or more, scattered over plain prose, without a name that they share. A [trial](graph-usefulness/trial-scattered-places/PLAN.md#result) with twelve places in real rules came close, but most of them name the same older requirements. A small model read all ten that were clearly needed. A harder test needs documents that the model does not know from memory.
- **Documents that depend on each other.** In [graph-usefulness/01](graph-usefulness/01-room-for-links/STUDY.md), only 4 of 342 needed places were in another document.
- **Weaker models, and models of other makers** as the agent under test.
- **Cost:** does a graph save reading where a search would find the place too? The making of the graph counts as cost.
- **Defects that `prosedag check` does not report:** a citation of the wrong node, or a premise that was removed.
- **How often** a change makes a rule elsewhere wrong in daily work. The cases so far were picked, so they do not say.

## Closed

Do not start these again without a new reason, such as a new kind of case, another kind of link, or a clearly different model.

| Idea | Why it stopped |
|---|---|
| Links that lead a model to an overlooked rule | A model with plain tools [found the rule in 5 of 5 cases](graph-usefulness/trial-plain-agent/PLAN.md#result) when asked. For the [Ethereum rule](TERMS.md#the-ethereum-case), which models missed even when asked, [none of three graphs led there](graph-usefulness/04-blind-links/STUDY.md) |
| A model sees the dependency and does not see the problem | It was seen in [one case](graph-usefulness/05-place-or-reason/STUDY.md#structure-and-validity), where the rule does not say which moment it means. In [six invented cases](graph-usefulness/trial-judge-a-moment/PLAN.md#result) with a clear moment, two models were right in 24 of 24 sessions. The rules were short and in view. A real case with a clear rule would be a reason to look again |
| Lists of places, or notes with reasons, that should make a model report an error | [Neither helped](graph-usefulness/05-place-or-reason/STUDY.md#result) |
| Edits that nobody asked for may be wrong | The [reminder](graph-usefulness/trial-unasked-edit/PLAN.md#result) to check other places led to 13 extra edits. [None is clearly wrong](graph-usefulness/trial-unasked-edit/PLAN.md#follow-up-are-the-extra-edits-right), and 6 of them repair the overlooked rules. Of the other 7, the authors later made or had already decided 4. So the sentence stays. Read the edits: one relaxed a requirement that the authors kept |
| A list is overlooked because it lacks the new thing | With the [reminder](graph-usefulness/trial-stale-lists/PLAN.md#result) to check other places, an agent repaired 10 of 11 such lists and reported the last one. So the sentence stays as it is. It does not find every list: in the [trial before](graph-usefulness/trial-unasked-edit/PLAN.md#result), one was missed. `prosedag diff` does not name such a list either ([#269](https://github.com/prosedag/prosedag/issues/269)), and this trial gives no reason to build that for agents |
| `prosedag check` for broken structure that a model would overlook | Two models that were asked [found all 8 defects](check-benefit/01-broken-structure/STUDY.md). `check` is still faster and cheaper |

## Keeping this list

When a study or trial ends, update this page in the same pull request. Add what it saw go wrong, and move what it settled to [Closed](#closed), with a link to the result.

The [proseDAG README](https://github.com/prosedag/prosedag#readme) has a note that the tool is in maintenance mode because of these problems. When the list is empty or the tool leaves maintenance mode, update that note.
