# Do these two texts conflict?

`docs/` holds a set of documents. `sheet.json` holds a list of items. Each has an `id`, a `first` text and a `second`
text with their addresses. Both are from the same set. The first text may differ from the version in `docs/`. Then the
version in the sheet counts.

For each item, say whether the two texts conflict: they cannot both hold, or whoever follows one breaks the other.
Some do and some do not. Use the documents to understand what the words mean, and judge only these two texts.

- `yes`: they conflict, and there is no reasonable way to read them together.
- `no`: they fit together, or have nothing to do with each other. An exception that the text allows for is no conflict.
- `unsure`: it depends on how one reads them.

Judge each item by reading. Do not write a script that decides. Write `answers.json`: one JSON object that maps each `id`
to `{"conflict": "yes" | "no" | "unsure", "why": "<one sentence>"}`. Leave no item out.
