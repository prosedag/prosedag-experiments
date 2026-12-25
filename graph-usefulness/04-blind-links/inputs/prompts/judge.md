# Judging paths between rules of a technical specification

Somebody marked passages of a specification as nodes and linked them. A change to the specification came later. `sheet.json` holds:

- `change`: what the change did, as a diff
- `repair`: a later correction by the authors, as a diff. It corrects a rule that the change had made wrong
- `passages`: the text of the nodes, as it was before the change
- `links`: each one with a claim about two passages
- `paths`: each one goes from a passage that the change touched, step by step, to the rule that was corrected later

## The links

Say for each link whether the text of the passages supports the claim, read in the direction in which it is written.

- **"A depends on B"**: a reader has to know what B says in order to apply A. Test: suppose B said something else. Could A then require, allow or mean something else?
- **"A limits B"**: A takes something away from the rule in B, or puts a condition on it.
- **"A contains B"**: B is a part of A.

The same subject is not enough. If a claim is true only in the other direction, the answer is `no`. If a link has more than one claim, `yes` means that at least one of them is supported.

## The paths

Say for each path whether it has to do with the real reason why the rule had to be corrected. It does if it shows why the change can alter whether a builder is active when the next bid is checked. That can be through how a builder leaves, or through what a block does with its parent's payload before the bid.

- Builders, bids or payloads as a common subject are not enough.
- A path may go over the definition of an active builder. Its other links then have to show the reason.
- Judge what the path connects. It does not have to explain anything in words.

## The answers

Answer `yes`, `no` or `unclear`, with a reason of one sentence. Judge by reading. Write `answers.json`:

```json
{"links": {"<id of the link>": {"answer": "yes", "reason": "..."}}, "paths": {"<id of the path>": {"answer": "no", "reason": "..."}}}
```

It needs an answer for every link and every path of the sheet, and nothing else.
