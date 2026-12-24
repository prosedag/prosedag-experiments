# Parameters for proseDAG experiments

A parameter is something that a study can set before a run. This is a menu, not a form: **pick the parameters that matter for your question, and state those.** You can add your own. The list is here so that two studies mean the same thing by the same word.

- **Suggested start** is a value to begin with if you have no reason for another one.
- **Needs an agent?** stands under each heading. "No" means that a script can test the parameters, which is cheap. The final choice can still go to agents.
- **Not in v0.4.0** marks a value that the released tool does not offer. A study would need a script for it.
- What a study counts afterwards is a measure, not a parameter. See the end.

## The example

All examples use the breach notice rules in the US health rules (45 CFR 164, subparts C and D; set `hipaa-fda` in prosedag-datasets). The nodes and links were added for this page.

| Node | Section | What it says | Links to |
|---|---|---|---|
| Individual Notice Deadline `@BN-404B` | § 164.404(b) | Tell the people affected within 60 days, "except as provided in § 164.412" | `@BN-412`, `@BN-BREACH` |
| Media Notice Deadline `@BN-406B` | § 164.406(b) | Tell the media within 60 days, same exception | `@BN-412` |
| Secretary Notice Deadline `@BN-408B` | § 164.408(b) | Tell the Secretary at the same time as the people affected, same exception | `@BN-412`, `@BN-404B` |
| Associate Notice Deadline `@BN-410B` | § 164.410(b) | A business associate tells the covered entity within 60 days, same exception | `@BN-412` |
| Law Enforcement Delay `@BN-412` | § 164.412 | Wait if the police say that a notice would harm an investigation | |
| Breach `@BN-BREACH` | § 164.402 | What counts as a breach | |
| Security Incident Procedures `@SR-308A6` | § 164.308(a)(6) | Have procedures for security incidents | `@SR-INCIDENT` |
| Security Incident `@SR-INCIDENT` | § 164.304 | What counts as a security incident | |

## 1. The request

**Needs an agent?** Partly. A script can test whether a search finds the right node for a wording. Whether somebody notices a wrong name or keyword, and all other parameters here, need an agent.

### Wording

How the request names the thing it is about. All examples ask for the same rule, the Individual Notice Deadline, except the last.

| Value | Definition | Example | `search` in v0.4.0 |
|---|---|---|---|
| exact name | The ID, an alias or the full topic | "`@BN-404B`", "Individual Notice Deadline" | First |
| partial name | Some words of the topic. It can fit several nodes | "notice deadline" | One of four with almost the same score |
| typo | The name with spelling mistakes | "Indvidual Notice Dedline" | One of four: only "Notice" still matches |
| near concept | Other words for the same thing, none from the name | "How soon must patients be told about a data leak?" | Not found; two other nodes are |
| description | What the rule says, without its name | "60 days to tell the people whose health information was exposed" | Not found; three other nodes are |
| wrong name | A name that sounds right, but no node has it | "Patient Notice Deadline" | Four of the five hits are deadlines with almost the same score. Nothing says that the name does not exist |
| wrong keyword | A real term of the documents that belongs to something else | "security incident deadline", when a breach is meant | Security Incident Procedures comes first |
| not in the documents | Nothing in the documents answers it | "How long may cookies be stored?" | No hit, which is right |

For the first five, the right answer is the rule. For the last three, the right answer is to notice the problem: name the likely candidates and ask, or say that the documents do not cover it.

Keep the question fixed and change only the wording. Otherwise a hard question looks like a hard wording.

### Other parameters of the request

| Parameter | Definition | Values and examples | Suggested start |
|---|---|---|---|
| Task | What the answer has to contain | **find**: "Where is the deadline for telling people?" · **needs**: "What does this deadline rest on?" · **affected**: "What else must I check if the police exception changes?" · **review**: "Did this edit break anything?" | depends on the question |
| Openness | How much the request says about what to look for | **targeted**: "Look for circles and missing targets" · **open**: "I made this edit. Did it break anything?" | open |
| Edits at once | How many separate changes one request covers | 1: the 60 days become 30 · 3: that, a removed exception and a renamed rule | 1 |

## 2. Finding a node

**Needs an agent?** No.

| Parameter | Definition | Values and examples | Suggested start |
|---|---|---|---|
| Text searched | Which text of a node the search reads | **names and first sentence**: ID, aliases, topic, first sentence · **full text**: the whole text (not in v0.4.0) · **both**: two result lists merged (not in v0.4.0) | names and first sentence |
| Word matching | When a word of the request counts as a match | **whole word**: "notice" does not match "notification" · **word stem**: "notify" matches "notification" (not in v0.4.0) · **typo tolerant**, often called fuzzy: "dedline" matches "deadline" (not in v0.4.0) | whole word |
| Results returned | How many hits the agent sees | `--limit 1`, `5`, `10` | 10 |
| Type filter | Search only one type of node | `--type Exception` leaves only the Law Enforcement Delay | none |

Fuzzy matching is a setting of the tool. A typo is a property of the request. Keep the two apart: a study can combine any wording with any matching.

## 3. Following links

**Needs an agent?** No.

| Parameter | Definition | Values and examples | Suggested start |
|---|---|---|---|
| Direction | Which way to follow the links | **who depends on it** (`ancestors`): from the Law Enforcement Delay to the four deadlines · **what it depends on** (`descendants`): from the Secretary Notice Deadline to the delay and the Individual Notice Deadline · **both** | depends on the task |
| Steps | How many links in a row to follow | From the Secretary Notice Deadline, 1 step (`--depth 1`) gives the delay and the Individual Notice Deadline. 2 steps add Breach | no limit |
| Relations | Which kinds of link to follow | all · only `--relation depends_on` | all |
| Nesting | Whether a node written inside another counts as linked to it | counted · not counted (not in v0.4.0, but its relation can be left out) | counted |
| Links and text together | How the hits from links and from text search share one list | **links only** · **text only** · **split**: 5 of each (not in v0.4.0; an agent can run both) | depends on the question |

## 4. The graph

**Needs an agent?** No, except to make the annotations.

| Parameter | Definition | Values and examples | Suggested start |
|---|---|---|---|
| Links | Whether the graph has its links at all | **on** · **off**: the same nodes without any link. It shows whether a gain comes from the links or only from the named nodes | on |
| Coverage | How much of the documents is annotated | all files · only subpart D, plus the rules it cites elsewhere · none | all files |
| Missing links | Share of right links that were taken out | 0, 10, 20 % · Example: the Media Notice Deadline no longer links to the delay | 0 |
| Wrong links | Share of links that point to the wrong node | 0, 5, 10 % · Example: the Media Notice Deadline links to Breach instead of the delay | 0 |
| Node size | How much text one node holds | **section**: one node for § 164.404 · **paragraph**: one for (a), one for (b) | paragraph |
| Topic wording | What the topic of a node is made of | **words**: "Individual Notice Deadline" · **number**: "164.404(b)" · **both** | words |
| Annotator | Who made the annotations, and how | a named model with the skill · a person · a model, then corrected by a person | worth stating |

Coverage, missing links and wrong links are different faults. Without annotation, a rule is visibly outside the graph. A missing or wrong link inside the graph is not visible.

## 5. The documents

**Needs an agent?** No, except for *known to the model*.

| Parameter | Definition | Values and examples | Suggested start |
|---|---|---|---|
| Kind | What sort of text it is | law · contract · technical specification · manual | at least two kinds before a general claim |
| Size | How much text the agent faces | one file of 13 KB (subpart D) · 20 files, 439 KB (the whole set) | larger than the agent can read at once |
| Written references | How often the text names its own links | **many**: "except as provided in § 164.412" · **few**: a manual that describes one feature in two places without a link | worth stating |
| Known to the model | Whether the model may know the text from training | **likely**: US federal rules · **unlikely**: an edit made after the model was trained | worth stating |

## 6. Seeded defects

**Needs an agent?** No to make them, yes to test who finds the ones that `check` does not report.

For studies that damage a document on purpose.

| Parameter | Definition | Values and examples | Suggested start |
|---|---|---|---|
| Kind of defect | What was damaged | **circle**: the delay now depends on a deadline · **missing target**: the delay is removed, its citations stay · **lost node**: Breach is removed, and the link to it as well · **wrong target**: the Media Notice Deadline cites Breach · **outdated rule**: 60 days become 30 in one rule, and the rule that relies on it stays | depends on the question |
| Found by `check` | Whether the tool reports it by itself | **yes**: circle, missing target · **no**: lost node (unless another node loses its last link by it), wrong target, outdated rule | both, scored apart |
| Distance | How many links lie between the edit and its effect | 1: the Breach definition changes, and the Individual Notice Deadline is affected · 2: the Secretary Notice Deadline is, too | worth stating |
| Harmless edits | Changes that break nothing, to count false alarms | a corrected comma · a new citation that is true | include some |

## 7. The agent

**Needs an agent?** Yes.

| Parameter | Definition | Values and examples | Suggested start |
|---|---|---|---|
| Tools | What the agent can use | **plain**: read files and search text · **CLI**: that and `prosedag` · **MCP**: that and `prosedag mcp` | plain as one of the setups |
| Guide | What the agent is told about proseDAG | nothing · syntax reference · the full skill | the full skill, for setups with the tool |
| Model and effort | The exact model ID and its effort level | `claude-sonnet-5-6` at `high` | worth stating |
| Limits | The most it may use | tokens · time · number of tool calls | the same in every setup |
| Repeats | Separate sessions with the same task | 3 | 3 |

## Not parameters: what a study measures

| Measure | Definition | Example |
|---|---|---|
| Found in the first N | Share of requests with the right node among the first N hits | The rule is the third hit: found in the first 5, not in the first 1 |
| Recall | Share of the right answers that were given | Three of the four deadlines named: 75 % |
| Precision | Share of the given answers that are right | Four named, three of them right: 75 % |
| False alarm | A report of a problem where there is none | A harmless edit is called an error |
| Right refusal | The agent says that the documents do not answer it, and that is true | The question about cookies |
| Cost | Tokens, time and tool calls, with the annotation counted apart | |

## Tips

- **Vary one or two parameters at a time.** With more, it is hard to say what made the difference.
- **State what a reader needs to understand or repeat the result.** That is what you varied, and any fixed value that could change the answer. The rest can stay out.
- **Try settings without an agent first** where that is possible. It is cheap, and only the best two or three need to go to agents.
- **Tune on some documents and test on others.** A setting chosen on the questions that score it looks better than it is.
- **Take the right answers from outside the graph:** from references in the text, from real edits, or from people who have not seen the graph.
