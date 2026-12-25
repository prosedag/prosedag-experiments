# What do these rules rely on?

`docs/` holds a technical specification as Markdown. It will keep changing, and other people will make the changes.

Write notes for them about one file: `docs/$FILE`. **Each note is about a rule in this file that is right today only because something else holds, and the text of the rule does not say so.** If that something changes, the rule could become wrong without anybody noticing. The other files are there to look things up.

Write at most 30 notes, and choose the ones that would be missed most. If there are fewer good ones, write fewer. How you go about it is up to you. Do not change the files in `docs/`.

Write `answers.json` in this folder, with the most important note first:

```json
{"notes": [{
  "line": 123,
  "quote": "<a few words of the rule, letter for letter>",
  "relies_on": "<one or two sentences: what has to stay true>",
  "ensured_by": {"file": "<path of the file>", "line": 45, "quote": "<a few words of the place that makes it true today, letter for letter>"}
}]}
```

If no single place makes it true, write `"ensured_by": null`.
