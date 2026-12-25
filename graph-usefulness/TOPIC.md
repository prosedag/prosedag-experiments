# Graph usefulness

[proseDAG](https://github.com/prosedag/prosedag) stores which rule depends on which. Does that help an agent to find something that it would miss with a text search? This topic asks where a graph could help at all, before documents are annotated for it.

## Studies

- [01-room-for-links](01-room-for-links/STUDY.md): How many of the places that a paragraph depends on are hidden from a text search, in contracts and in design proposals? **`INCONCLUSIVE`**: 6.4 % and 5.4 %, and the limit is 10 %. For the contracts the interval reaches 12.2 %. With a simpler search, the verdict would be `PASS`. With a third reader of another make, the share is up to about 11 % in both sets.
- [02-right-links](02-right-links/STUDY.md): With links made by AI readers, does a model find more after a change than the same model with plain tools, or the same for less? In the pilot on the short documents of study 01, Haiku and Sonnet with plain tools both found all 12 planned places, so there was no room for links. The main run on larger documents is a draft, not frozen, not run.

## Takeaways

- **Few dependencies are hidden from a thorough search.** It is between 1 in 17 and 1 in 9 here, depending on who reads. In the health rules of [annotation-fidelity/01](../annotation-fidelity/01-needed-links/STUDY.md), it was 11 of 289, by a similar count.
- **The hidden ones are often limits.** One clause gives a right, and another one elsewhere restricts or ends it. If links are made for finding things, these may be the ones worth making.
- **Documents that depend on each other are not tested yet.** In study 01, only 4 of 342 needed places are in another document, and an agent can read each document in full. This is where links have the least to offer.
- **The count depends on what the search is.** With only the names in a paragraph, 20.4 % of the places in the proposals are missed. With all its words as a second search, 5.4 % are. This choice decides the verdict.
- **Two readers of the same model are not enough.** A Gemini model found 39 more hidden places than two Claude readers agreed on, and at least 25 of them are real. What readers miss is hidden more often than what they find.
- **On short documents, agents did not miss the hidden places.** In the pilot of study 02, two models found 12 of 12, mostly by reading everything.
- **Not tested yet:** whether an agent misses hidden places in larger documents, and whether a graph saves reading where a search would find the place too.
