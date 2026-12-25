# What does each paragraph depend on?

`docs/` holds standard contracts. `sheet.json` holds some of their paragraphs, each with its place and its
text. Read the contracts. For each paragraph of the sheet, list the places whose text a reader has to know
in order to apply it.

A place belongs on the list if the paragraph depends on it: to know what the paragraph requires or
allows, whom it covers, when it holds, or what one of its words means. Test: suppose the place said
something else. Could the paragraph then require, allow or mean something else?

- It does not matter whether the paragraph names the place. Look for places that it does not name:
  - the definition of a term that the paragraph uses, if the meaning matters for the paragraph. Do not
    leave out a term because it is common.
  - a rule elsewhere that takes something away from the paragraph or puts a condition on it, such as an
    exception.
- List only what the paragraph itself calls for. Leave out a place that matters only because another
  place on the list uses it.
- Each file is a contract of its own. Leave out a place in another file, unless the paragraph depends on
  that contract. A similar clause there is no reason.
- Leave out a place that only says what a whole contract covers, or how its titles and words are to be
  read, unless the paragraph names that place.
- The same subject, or a place nearby, is not enough.
- Leave out the paragraph itself, the paragraphs above it and those below it.
- Take it from the text, not from what you know about contracts.

Name each place by its address in `places.txt`, letter for letter, and at the finest level that fits.
A definition has the address of its clause, such as `CSA 13.10`.

For each place, say how the paragraph depends on it: `needs`, or `limited_by` if the place takes
something away from the paragraph or puts a condition on it. Give a reason of a few words.

A paragraph that depends on no other place gets an empty list. Judge each paragraph by reading. You
can search the files, but do not write a script that decides.
