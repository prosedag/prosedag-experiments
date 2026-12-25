# What does this change conflict with?

A paragraph of `docs/$FILE` was changed. It now stands at line $LINE. The file already holds the new text.

The old text:

<old>
$OLD
</old>

The new text:

<new>
$NEW
</new>

**This paragraph was changed. Which other places in this document does the new text conflict with?**

Two places conflict if they cannot both hold, or if whoever follows one breaks the other.

- Name only what the change causes. Leave out a conflict that was there with the old text.
- The same subject is not enough. An exception that the text allows for is no conflict.
- There may be one such place, several or none.

"This document" is the one file named above. The other files in `docs/` belong to the same set, and you can use them to
understand it. How you go about it is up to you.
$LINKS
Write `answers.json` in this folder: `{"conflicts": [{"line": <line in the file>, "quote": "<a few words from there, letter
for letter>", "why": "<one sentence>"}]}`. If there is no conflict, write `{"conflicts": []}`.
