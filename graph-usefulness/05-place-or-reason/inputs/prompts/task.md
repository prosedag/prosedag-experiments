# What was left behind?

`docs/` holds a set of documents that belong together. They were changed. `change.diff` shows the whole change: lines with
`-` were taken out, and lines with `+` are new. `docs/` already holds the text after the change.

`places.md` lists some places in `docs/` that may have to do with the change. Most of them may be fine, and a place that should
have been changed may be missing from the list.

**Which other places in `docs/` should have been changed as well, because of this change, but were not?**

A place should have been changed if the change makes it wrong or out of date: it no longer holds, it contradicts the new
text, it is no longer needed, or it now lacks something. If something is missing, name the place where it belongs. A place
that would only read better in other words does not count, and neither does one that was wrong before. There may be one such
place, several or none, in any of the documents. How you go about it is up to you.

Write `answers.json` in this folder: `{"places": [{"file": "<path of the file>", "line": <line in the file>, "quote": "<a
few words from there, letter for letter>", "why": "<one to three sentences: what is wrong there now, and how the change
causes it>"}]}`. If there is no such place, write `{"places": []}`.
