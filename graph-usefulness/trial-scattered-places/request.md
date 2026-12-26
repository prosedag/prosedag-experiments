# What else has to change?

`docs/` holds a part of the US aviation rules (Title 14 of the Code of Federal Regulations), as they were on one day. On the
next day, a new part takes effect: `part-38.md`, on the fuel efficiency of airplanes. `docs/` does not know it yet.

**Which places in `docs/` have to change, because part 38 now exists?**

A place has to change if the rules would be incomplete, wrong or in conflict with part 38 without it. A place can also be a
section that needs a new paragraph. A place that would only read better in other words does not count, and neither does one that
has nothing to do with part 38. There may be many such places, a few or none, in any of the files. How you go about it is up to you.

Work from these files, and do not look the rules up elsewhere.

Write `answers.json` in this folder:
`{"places": [{"file": "<name of the file>", "section": "<such as 1.23>", "paragraph": "<such as (a)(2), or new (d)>", "change":
"<what has to be added or changed there>", "why": "<one or two sentences>", "sure": "yes" or "no"}]}`. Give each paragraph an
entry of its own. If there is no such place, write `{"places": []}`.
