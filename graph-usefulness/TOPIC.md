# Graph usefulness

[proseDAG](https://github.com/prosedag/prosedag) stores which rule depends on which. Does that help an agent to find something that it would miss with a text search? This topic asks where a graph could help at all, before documents are annotated for it.

## Studies

- [01-room-for-links](01-room-for-links/STUDY.md): How many of the places that a paragraph depends on are hidden from a text search, in contracts and in design proposals? **`INCONCLUSIVE`**: 6.4 % and 5.4 %, and the limit is 10 %. For the contracts the interval reaches 12.2 %. With a simpler search, the verdict would be `PASS`. With a third reader of another make, the share is up to about 11 % in both sets.
- [02-right-links](02-right-links/STUDY.md): With links made by AI readers, does a model find more after a change than the same model with plain tools, or the same for less? **Stopped before the main run, no verdict**: with plain tools, Haiku and Sonnet found all 12 planned places in short documents, and all 3 in a trial on 91 files. No session had links.
- [03-missed-effects](03-missed-effects/STUDY.md): After a real change, do models with plain tools find a place that the authors themselves missed? **`FALSIFIED`**: no. Both missed hard 1 in every session, and Haiku also missed hard 2. One of the four sessions of hard 1 had read the rule together with the text around it. They found the easy control every time.
- [04-blind-links](04-blind-links/STUDY.md): An agent annotates a specification before a change and does not know that one will follow. Do its links lead to the rule that everybody overlooked, in a short list? **`FALSIFIED`**: not in this one case. None of three graphs had a path to the rule. All three lacked the same link.
- [05-place-or-reason](05-place-or-reason/STUDY.md): Does a model see the problem of hard 1 once a list names the place, or once a note says what the rule relies on? **`FALSIFIED`**: neither. But with the notes, both Sonnet sessions described the dependency, and then judged that the rule was fine.

## Takeaways

- **Few dependencies are hidden from a thorough search.** It is between 1 in 17 and 1 in 9 here, depending on who reads. In the health rules of [annotation-fidelity/01](../annotation-fidelity/01-needed-links/STUDY.md), it was 11 of 289, by a similar count.
- **The hidden ones are often limits.** One clause gives a right, and another one elsewhere restricts or ends it. If links are made for finding things, these may be the ones worth making.
- **Documents that depend on each other are not tested yet.** In study 01, only 4 of 342 needed places are in another document, and an agent can read each document in full. This is where links have the least to offer.
- **The count depends on what the search is.** With only the names in a paragraph, 20.4 % of the places in the proposals are missed. With all its words as a second search, 5.4 % are. This choice decides the verdict.
- **Two readers of the same model are not enough.** A Gemini model found 39 more hidden places than two Claude readers agreed on, and at least 25 of them are real. What readers miss is hidden more often than what they find.
- **Agents with plain tools did not miss the planned places.** In study 02, two models found 12 of 12 in short documents, mostly by reading everything. On 91 files they found 3 of 3 with searches in their own words, and read 6 to 7 % of the text. So try plain tools before making links.
- **A model can have the place on the screen and not see the problem.** In hard 1 of study 03, the models checked names, numbers and lists. None of them named the check that a change in the order of events had broken, although one of four sessions had read it. Two more had one line of it in a search result. A link that only points to a place would not tell them.
- **A graph can stop at a value that something else changes.** In study 04, all three graphs link the overlooked rule to the definition that it names. None links that definition to the rules that change what it reads. One such link would make a circle. `prosedag check` reports that as an error, unless the settings class one of the relations as `flow`.
- **Seeing a dependency and judging it are two steps.** In study 05, three of four Sonnet sessions with a list saw what the change had broken, and only two reported anything. A tool can show structure. Whether a text is wrong is a judgement. Measure the two apart.
- **A key from one repair is too small.** In studies 03 and 05, models named gaps that the authors closed later and that the key did not have.
- **Not tested yet:** notes that say why one rule depends on another on more than one case, problems that are two or more steps away from the change, ten or more places scattered over plain prose, weaker models, and whether a graph saves reading where a search would find the place too.
