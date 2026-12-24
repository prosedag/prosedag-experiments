# Rules for the answer key

The key lists the references that the text of a regulation writes out, and says for each
one whether the citing text depends on the place it names. It is made from the source
text alone.

## 1. What is an entry

- One entry stands for one **citing paragraph** and one **named place**. A paragraph is one
  line of the source file. If a paragraph names the same place more than once, that is one
  entry, and it depends if any of the mentions does.
- The named place is a section (`§ 56.110`) or a paragraph (`§ 50.25(a)(8)`), at the finest
  level that the text names. Addresses are those that `structure.py` prints, for example
  `§ 50.23(d)(1)(v)`, or `§ 160.103[Business associate](1)(ii)` for a part of a definition.
- Resolve the short forms: "paragraph (b) of this section", "paragraph (2) of this
  definition", "section 50.25", "§ 56.108 (a) and (b)" (two entries), "§ 50.51, § 50.52, or
  § 50.53" (three entries).
- A range gives one entry for each place in it, at the level of its two ends: "paragraphs
  (d)(1) through (d)(4)" gives four.
- A reference to a named definition counts if the text writes out where it stands, as in
  "as defined in § 50.3" or "the definition of X in this section". Take the definition as
  the named place if the text says which one is meant. A defined term that is merely used is
  no reference.

## 2. What is listed apart, and not in the key

Give each of these its `kind` instead of `entry`:

| kind | What it is |
|---|---|
| `absent` | The section or paragraph is not in the folder (another part, a statute, a subpart that is missing). Statutes and other titles need not be listed |
| `whole_part` | A whole part or subpart: "part 50, subpart D", "this subpart" |
| `own` | "this section" with no paragraph, or a place that is the citing paragraph itself |
| `heading_or_table` | The reference stands in a heading or in a cell of a table |

## 3. Depends, or only mentions

The citing text **depends** on the named place if a reader has to know what that place says
in order to apply the citing text: to know what it requires or allows, whom it covers, when
it holds, or what one of its words means.

Test: suppose the named place said something else. Could the citing text then require,
allow or mean something else? If yes, it depends.

| Text | Verdict |
|---|---|
| § 56.109(b): information given to subjects "is in accordance with § 50.25" | depends |
| § 50.23(c): "The documentation required in paragraph (a) or (b) of this section shall be submitted" | depends on both: they say which documentation |
| § 56.106(e): "in accordance with paragraph (d) of this section" | depends |
| § 50.20: "Except as provided in §§ 50.22, 50.23, and 50.24" | depends on the three, and each limits it |
| § 56.123: "all persons notified under § 56.121(c)" | depends: that place says who they are |
| Invented: "Copies of the forms used under § 9.1 can be ordered from the agency." | only mentions: the way to order stays the same |
| Invented: "§ 9.1 was last changed in 1998." | only mentions |
| Invented: "Nothing in this paragraph changes a duty under § 9.1." | only mentions: it leaves § 9.1 as it is, and says the same whatever § 9.1 says |

Take it from the wording at this place, not from what you know about the law. Give a reason
in a few words.

## 4. The named place limits the citing text

Set `limits` if the named place takes something away from the citing rule or puts a condition
on it: "except as provided in", "except as", "subject to", "unless ... under", "does not
apply ... under". It is false if the citing text limits the named one ("Notwithstanding
paragraph (a)"), and false for a plain "in accordance with".
