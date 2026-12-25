# What else has to change?

`docs/` holds a set of documents that belong together. One of them, `docs/$FILE`, was changed. It already holds the new
text. This is the change, as `diff` shows it: lines with `-` were taken out, and lines with `+` are new.

<change>
$DIFF
</change>

**This was changed. Which other places in `docs/` have to change too?**

A place has to change too if it is wrong once the change is made: it no longer holds, it contradicts the new text, or it
refers to something that is gone. A place that would only read better in other words does not have to change, and neither
does one that was wrong before. There may be one such place, several or none, in any of the documents. How you go about it
is up to you.

Write `answers.json` in this folder: `{"places": [{"file": "<path of the file>", "line": <line in the file>, "quote": "<a
few words from there, letter for letter>", "why": "<one sentence>"}]}`. If no place has to change, write `{"places": []}`.
