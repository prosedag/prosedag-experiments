# Do these two texts state the same rule?

`docs/` holds a set of documents. `sheet.json` holds a list of items. Each has an `id`, a `first` text and a `second`
text with their addresses. Both are from the same set.

For each item, say whether the first text states the rule of the second one: somebody who knows only the first text would
know what the second one demands, allows or limits. The words can differ. Two texts on the same subject can still state
different rules.

Answer `yes`, `no`, or `unsure` if it depends on how one reads them. Judge by reading, and use the documents to understand
what the words mean. Write `answers.json`: one JSON object that maps each `id` to `{"same_rule": "yes" | "no" | "unsure",
"why": "<one sentence>"}`. Leave no item out.
