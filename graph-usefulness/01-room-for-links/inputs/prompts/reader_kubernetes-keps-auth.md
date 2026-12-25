# What does each paragraph depend on?

`docs/` holds design proposals for Kubernetes. `sheet.json` holds some of their paragraphs, each with its
place and its text. Read the proposals. For each paragraph of the sheet, list the places whose text a
reader has to know in order to build, run or review what it describes.

A place belongs on the list if the paragraph depends on it: to know what the paragraph requires or
allows, what it covers, when it holds, or what one of its words means. Test: suppose the place said
something else. Could the paragraph then be wrong, or require, allow or mean something else?

- It does not matter whether the paragraph names the place. Look for places that it does not name:
  - the definition of a term, field, flag or feature gate that the paragraph uses, if the meaning matters
    for the paragraph. Do not leave out a term because it is common.
  - a decision elsewhere that takes something away from the paragraph or puts a condition on it, such as
    an exception.
- List only what the paragraph itself calls for. Leave out a place that matters only because another
  place on the list uses it.
- Each folder is a proposal of its own. A place in another proposal belongs on the list only if the
  paragraph depends on that proposal.
- Leave out a place that only says what a whole proposal is about, unless the paragraph names that place.
- Text between `<!--` and `-->` is an instruction of the template. It is no place.
- The same subject, or a place nearby, is not enough.
- Leave out the paragraph itself and the headings above it.
- Take it from the text, not from what you know about Kubernetes.

Name each place by its address in `places.txt`, letter for letter, and at the finest level that fits:
a paragraph, such as `KEP-127#support-for-pods:2`, or a section, such as `KEP-127#support-for-pods`, if
the paragraph depends on all of it.

For each place, say how the paragraph depends on it: `needs`, or `limited_by` if the place takes
something away from the paragraph or puts a condition on it. Give a reason of a few words.

A paragraph that depends on no other place gets an empty list. Judge each paragraph by reading. You
can search the files, but do not write a script that decides.
