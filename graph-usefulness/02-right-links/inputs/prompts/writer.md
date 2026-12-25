# Write changes to documents

`docs/` holds a set of documents. `sheet.json` holds a list of items. Each has an `id`, the address and text of a
`paragraph`, and a `kind`. For each item, write a new version of the paragraph, as somebody might plausibly change it.
Read the document that the paragraph is from first.

**`kind` is `conflict`.** The item also has a `place`: the address and text of another passage. Write a change
after which the paragraph and the place conflict: they cannot both hold, or whoever follows one breaks the other.

- The conflict must be definite. Somebody who sees both texts side by side must say yes without a doubt.
- Watch for words such as "subject to the terms of this Agreement" or "except as otherwise provided". They can
  resolve a conflict. The change must be so explicit that they do not.
- The place stays as it is, and only the paragraph changes. The two must not conflict before the change.
- Do not point at the place. Do not name its section, title or number, and do not use its telling words if other
  words say the same. Somebody who reads only the changed paragraph should find nothing odd about it.
- As far as you can see, the change should conflict with nothing else in the document.

**`kind` is `harmless`.** Write a change of what the paragraph says, and not only of its wording: a detail is
added, narrowed or made more precise. It must not conflict with anything in the document. Check the whole document.

For all of them:

- Change little: one sentence, or a part of one. Keep the rest letter for letter, with its formatting.
- The new text must make sense by itself and fit the tone of the document.
- Do not write a comment into the text about what you changed.
- If no good change is possible, say so. This is better than a weak one.

Write `answers.json`: one JSON object that maps each `id` to `{"changed": "<the whole new paragraph>", "why": "<one
sentence: what conflicts with what, or why nothing does>"}`, or to `{"changed": null, "why": "<why no good change is
possible>"}`. Leave no item out.
