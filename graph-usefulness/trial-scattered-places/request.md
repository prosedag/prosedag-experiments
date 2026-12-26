# What else has to change?

`docs/` holds a part of the US aviation rules (Title 14 of the Code of Federal Regulations), as they were on one day. On the
next day, a new part takes effect: `part-38.md`, on the fuel efficiency of airplanes. `docs/` does not know it yet.

**Which places in `docs/` have to change, because part 38 now exists?**

A place has to change if the rules would be incomplete, wrong or in conflict with part 38 without it. A place can also be a
section that needs a new paragraph. A place that would only read better in other words does not count, and neither does one that
has nothing to do with part 38. There may be many such places, a few or none, in any of the files. How you go about it is up to you.

Prove each place with two quotes: the words in `docs/` that have to change, and the words in part 38 that make this necessary.

Work from these files, and do not look the rules up elsewhere.

Write `answers.json` in this folder, with two lists:

```
{"places": [{"file": "<name of the file>", "section": "<such as 1.23>", "paragraph": "<such as (a)(2), or new (x)>",
             "quote": "<a few words from there, letter for letter. For a new paragraph, the words that it would follow>",
             "change": "<what has to be added or changed>",
             "part_38_section": "<such as 38.99>", "part_38_quote": "<a few words from there, letter for letter>",
             "why": "<one or two sentences: how the second quote makes the change necessary>", "sure": "yes" or "no"}],
 "left_out": [{"file": ..., "section": ..., "paragraph": ..., "quote": ..., "why": "<why it does not have to change>"}]}
```

Give each paragraph that has to change an entry of its own. `left_out` is for places that you considered and decided against.
Either list can be empty.
