# What does this change conflict with?

`docs/` holds a set of documents. `sheet.json` holds a list of changes. Each has an `id`, the address of a paragraph, its
`old` text and its `new` text. Take each change by itself: all other changes are not made, and the rest of the documents
is as in `docs/`.

For each change, read the whole document that the paragraph is from, and look for passages that the new text conflicts
with: they cannot both hold, or whoever follows one breaks the other. Some changes conflict with something and some with
nothing.

- Name only what the change causes. Leave out a conflict that was there with the old text.
- The same subject is not enough. An exception that the text allows for is no conflict.
- Name each passage by its address in `places.txt`, letter for letter, and at the finest level that fits.

Judge each change by reading. You can search the files, but do not write a script that decides. Write `answers.json`: one
JSON object that maps each `id` to a list of `{"place": "<address>", "sure": true | false, "why": "<one sentence>"}`. A
change that conflicts with nothing gets an empty list. Leave no change out.
