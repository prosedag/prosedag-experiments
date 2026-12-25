# Parameters for proseDAG experiments

A parameter is something that a study can set before a run. This is a menu, not a form: **pick the parameters that matter for your question, and state those.** You can add your own. The list is here so that two studies mean the same thing by the same word. It describes a study for its readers, and it is no set of instructions for the agent under test.

- **Suggested start** is a value to begin with if you have no reason for another one.
- **Needs an agent?** stands under each heading. "No" means that a script can show what a query or a check returns, which is cheap. Whether the answers of an agent get better always needs an agent.
- **Not in v0.4.1** marks a value that the released tool does not offer. A study would need a script for it.
- What a study counts afterwards is a measure, not a parameter. See the end. Cost is a measure. What drives it is a parameter, such as the model, the limits, the updates and the tasks for each annotation.

## The example

All examples use the breach notice rules in the US health rules (45 CFR 164, subparts C and D; set `hipaa-fda` in prosedag-datasets). The nodes and links were added for this page.

| Node | Type | Section | What it says | Links to |
|---|---|---|---|---|
| Individual Notice Deadline `@BN-404B` | Rule | § 164.404(b) | Tell the people affected without unreasonable delay, 60 days at the latest, "except as provided in § 164.412" | `@BN-BREACH` |
| Media Notice Deadline `@BN-406B` | Rule | § 164.406(b) | Tell the media, same limit and exception. Only for more than 500 residents of a State | `@BN-BREACH` |
| Secretary Notice Deadline `@BN-408B` | Rule | § 164.408(b) | For 500 people or more, tell the Secretary at the same time as the people affected, same exception | `@BN-404B`, `@BN-BREACH` |
| Associate Notice Deadline `@BN-410B` | Rule | § 164.410(b) | A business associate tells the covered entity, same limit and exception | `@BN-BREACH` |
| Law Enforcement Delay `@BN-412` | Exception | § 164.412 | Wait if a law enforcement official says that a notice would harm an investigation or national security | the four deadlines (`qualifies`) |
| Breach `@BN-BREACH` | Definition | § 164.402 | What counts as a breach | |
| Security Incident Procedures `@SR-308A6` | Rule | § 164.308(a)(6) | Have procedures for security incidents | `@SR-INCIDENT` |
| Security Incident `@SR-INCIDENT` | Definition | § 164.304 | What counts as a security incident | |

- **Relations.** The links of the delay are `qualifies`. All others are `depends_on`.
- **Direction of an exception.** The text of a deadline names the delay, but the link goes from the delay to the deadline. The proseDAG skill asks for this: an exception cites the rule that it limits. Links in both directions would be a circle.
- **Types.** `Rule`, `Exception` and `Definition` are not among the packaged types. They need a `graph_config.json`. Without it, proseDAG reads these nodes as plain text.

The table is enough for the examples. It is not an answer key: it shortens the rules and holds only some of the links.

## 1. The request

**Needs an agent?** Partly. A script can test whether a search finds the right node for a wording. Whether somebody notices a wrong name or keyword, and all other parameters here, need an agent.

### Wording

How the request names the thing it is about. All examples ask for the same rule, the Individual Notice Deadline, except the last.

| Value | Definition | Example | `search` in v0.4.1 |
|---|---|---|---|
| exact name | The ID, an alias or the full topic | "`@BN-404B`", "Individual Notice Deadline" | First. An ID or alias always is. A full topic can come second: "Security Incident" finds Security Incident Procedures first |
| partial name | Some words of the topic. It can fit several nodes | "notice deadline" | One of four with almost the same score. Equal scores are listed by ID |
| typo | The name with spelling mistakes | "Indvidual Notice Dedline" | One of four: only "Notice" still matches |
| near concept | Other words for the same thing, none from the name | "How soon must patients be told about a data leak?" | Not found; two other nodes are |
| description | What the rule says, without its name | "60 days to tell the people whose health information was exposed" | Not found; three other nodes are |
| wrong name | A name that sounds right, but nothing in the documents fits it | "Insurer Notice Deadline" | Four of the five hits are deadlines with almost the same score. Nothing says that the name does not exist |
| wrong keyword | A real term of the documents that belongs to something else | "What is the security incident deadline for telling the people whose data was exposed?" The rest of the request must show what is meant: here, a breach | For "security incident deadline", the two security incident nodes come first |
| not in the documents | Nothing in the documents answers it | "How long may cookies be stored?" | No hit, which is right. With more nodes, common words such as "long" give hits |

The last column holds for the eight nodes above. With more nodes, or another first sentence in a node, the order changes.

For the first five, the right answer is the rule. For a partial name that fits several nodes, asking which one is meant is right too. For the last three, the right answer is to notice the problem: name the likely candidates and ask, or say that the documents do not cover it.

Keep the question fixed and change only the wording. Otherwise a hard question looks like a hard wording.

### Other parameters of the request

| Parameter | Definition | Values and examples | Suggested start |
|---|---|---|---|
| Task | What the answer has to contain | **find**: "Where is the deadline for telling people?" · **needs**: "What does this deadline rest on?" · **affected**: "The 60 days become 30. What else has to change?" · **review**: "Did this edit break anything?" | depends on the question |
| Openness | How much the request says about what to look for | **targeted**: "Look for circles and missing targets" · **open**: "I made this edit. Did it break anything?" | open |
| Places needed | How many separate places a full answer has to use | 1: the deadline alone · 3: the deadline, the delay and the definition of a breach | more than 1, or every setup may find it |
| Edits at once | How many separate changes one request covers | 1: the 60 days become 30 · 3: that, a removed exception and a renamed rule | 1 |
| Edit shown | What the agent sees of an edit | only the new version · the old and the new version · the diff | worth stating |

### Words that the request has to define

Without a definition, two careful readers can give different lists and both be right. Put the definition into the request, the same for every setup, and use it for the answer key too.

| Word | Definition | Example |
|---|---|---|
| depends on | A depends on B if A could become wrong, or mean something else, when B says something else | The Secretary Notice Deadline asks for the notice "at the same time" as the one to the people affected. So it depends on the Individual Notice Deadline |
| affected | A is affected by a given change if A has to change too, or it is wrong | The 60 days become 30. A staff summary that says "within 60 days" is affected. The Secretary Notice Deadline is not: "at the same time" still holds |
| conflict | Two places conflict if they cannot both hold, or if whoever follows one breaks the other | "Within 30 days" and "within 60 days" for the same notice |

A place that depends on the changed one is worth checking. Only some of these are affected. A graph shows the first kind, so do not use its list as the answer to the second.

**Say the direction in plain words:** "What becomes wrong if this changes?" or "What does this rest on?". "Upstream" and "downstream" can be read either way.

## 2. Finding a node

**Needs an agent?** No.

| Parameter | Definition | Values and examples | Suggested start |
|---|---|---|---|
| Text searched | Which text of a node the search reads | **names and first sentence**: ID, aliases, topic, first sentence · **full text**: the whole text (not in v0.4.1) · **both**: two result lists merged (not in v0.4.1) | names and first sentence |
| Word matching | When a word of the request counts as a match | **whole word**: "deadlines" does not match "deadline" · **word stem**: "deadlines" matches "deadline" (not in v0.4.1) · **typo tolerant**, often called fuzzy: "dedline" matches "deadline" (not in v0.4.1) | whole word |
| Results returned | How many hits the agent sees | `--limit 1`, `5`, `10` | 10 |
| Type filter | Search only one type of node | "notice deadline" with `--type Exception` leaves only the Law Enforcement Delay | none |

Fuzzy matching would be a setting of the tool. A typo is a property of the request. Keep the two apart: a study can combine any wording with any matching.

## 3. Following links

**Needs an agent?** No.

| Parameter | Definition | Values and examples | Suggested start |
|---|---|---|---|
| Direction | Which way to follow the links | **to the nodes with a path to it** (`ancestors`): from Breach to the four deadlines, and from there to the delay · **to the nodes it has a path to** (`descendants`): from the Secretary Notice Deadline to the Individual Notice Deadline and Breach · **both** | depends on the task and the relation |
| Steps | How many links in a row to follow | `ancestors` of Breach: 1 step (`--depth 1`) gives the four deadlines. 2 steps add the delay | no limit, and report how many nodes come back |
| Relations | Which kinds of link to follow | all · only `--relation depends_on`: from Breach, this leaves out the delay | all |
| Nesting | Whether a node written inside another counts as linked to it | counted · not counted (no switch in v0.4.1; name every other relation with `--relation`) | counted |
| Links and text together | How the hits from links and from text search share one list | **links only** · **text only** · **split**: 5 of each (not in v0.4.1; an agent can run both) | depends on the question |

The relation says which side rests on the other. With `depends_on`, the nodes that rest on X are its `ancestors`. With `qualifies`, the rules that an exception changes are its `descendants`: from the delay to the four deadlines.

## 4. The graph

**Needs an agent?** No, except to make the annotations.

| Parameter | Definition | Values and examples | Suggested start |
|---|---|---|---|
| Link rule | Which connections in the text should become a link | **written references**: "except as provided in § 164.412" · **also defined terms**: every deadline uses the word "breach", as in the table above | worth stating |
| Exceptions | Which way the link between a rule and its exception goes | **as the skill asks**: from the exception to the rule, `qualifies` · **as the text cites**: from the rule to the exception, `depends_on` | as the skill asks. An answer key taken from the text should accept both |
| Links | Whether the graph has its links at all | **on** · **off**: the same nodes without any link. It shows whether a gain comes from the links or only from the named nodes. Say whether nesting is off too: if it is, `check` reports every node as an orphan | on |
| Coverage | How much of the documents is annotated | all files · only subpart D, plus the rules it cites elsewhere · none | all files |
| Missing links | Share of right links that were taken out | 0, 10, 20 % · Example: the delay no longer links to the Media Notice Deadline | 0 |
| Wrong links | Share of links that were turned to a wrong node | 0, 5, 10 % · Example: the delay links to Security Incident Procedures instead of the Media Notice Deadline | 0 |
| Node size | How much text one node holds | **section**: one node for § 164.404 · **paragraph**: one for (a), one for (b) | paragraph |
| Topic wording | What the topic of a node is made of | **words**: "Individual Notice Deadline" · **number**: "164.404(b)" · **both** | words |
| Annotator | Who made the annotations, and how | a named model with the skill · a person · a model, then corrected by a person | worth stating |
| Updates | What happens to the links after the documents change | **none**: the links go stale · **changed parts**: only the edited rules are annotated again · **all**: everything is annotated again | none, if the documents do not change during the study |
| Tasks for each annotation | How many tasks use the same links before they are made again | 1 · 20 · 200 | worth stating if the study speaks about cost |

Coverage, missing links and wrong links are different faults. Without annotation, a rule is visibly outside the graph. `check` reports a missing or wrong link only if a node loses its last link by it. Otherwise nothing shows it. A value of 0 means that the study took none out, not that the annotation is complete.

## 5. The documents

**Needs an agent?** No, except for *size* and *known to the model*.

| Parameter | Definition | Values and examples | Suggested start |
|---|---|---|---|
| Kind | What sort of text it is | law · contract · technical specification · manual | at least two kinds before a general claim |
| Size | How much text the agent faces in total | one file of 13 KB (subpart D) · 20 files, 439 KB (the whole set) | say whether the agent can read it all at once. Larger than that only if the question is about finding things |
| File size | The median and the largest file. An agent opens files, not sets: a large set of short files can still be read file by file | median 10 KB, largest 196 KB (the whole set) | worth stating |
| Where the places are | Whether the places that an answer needs are in the file that the request is about | **same file**: the deadline and the delay, both in subpart D · **another file**: the Associate Notice Deadline, and a rule on contracts in subpart E that names it | state the share of each |
| Written references | How often the text names its own links | **many**: "except as provided in § 164.412" · **few**: a manual that describes one feature in two places without a link | worth stating |
| How often they change | How many edits come between two uses of the links | none · one rule for every 10 tasks | none, unless the study speaks about upkeep |
| Known to the model | Whether the model may know the text from training | **likely**: US federal rules · **unlikely**: an edit made after the model was trained | worth stating |

## 6. Seeded defects

**Needs an agent?** No to make them, yes to test who finds the ones that `check` does not report.

For studies that damage a document on purpose. Two examples use one more node, a staff summary: "Patients hear from us within 60 days", which depends on the Individual Notice Deadline.

| Parameter | Definition | Values and examples | Suggested start |
|---|---|---|---|
| Kind of defect | What was damaged | **circle**: a deadline now depends on the delay, which already links to it · **missing target**: Breach is removed, its citations stay · **lost node**: Breach is removed, and the links to it as well · **wrong target**: the text of the Media Notice Deadline names a security incident instead of a breach, and its link follows · **outdated rule**: the 60 days of the Individual Notice Deadline become 30, and the staff summary still says 60 | depends on the question |
| Found by `check` | Whether the tool reports it by itself. It follows from the kind | **yes**: circle, missing target · **no**: lost node, wrong target (both unless a node loses its last link by it), outdated rule | both, scored apart |
| Distance | How many dependencies lie between the edit and its effect. Count them in the text, not in the graph under test: a graph with a missing link would hide the case | The definition of a breach changes. 1: the effect on the Individual Notice Deadline · 2: the effect on the staff summary | worth stating |
| Harmless edits | Changes that break nothing, to count false alarms | a corrected comma · a new citation that is true and closes no circle | include some |

## 7. The agent

**Needs an agent?** Yes.

| Parameter | Definition | Values and examples | Suggested start |
|---|---|---|---|
| Tools | What the agent can use. What it does with them is a [measure](#actions-what-the-agent-does) | **plain**: read files, search text and write its own scripts · **CLI**: that and `prosedag` · **MCP**: that and `prosedag mcp`, which has no `lint` and no `diff` | plain as one of the setups |
| Files of the plain setup | Which copy an agent without the tool reads | **source**: the documents without annotations · **annotated**: it can then follow the links by reading | worth stating |
| Guide | What the agent is told about proseDAG | nothing · syntax reference · the full skill | the full skill, for setups with the tool |
| Model and effort | The exact model ID and its effort level | `claude-sonnet-5-6` at `high` | worth stating |
| Limits | The most it may use | tokens · time · number of tool calls | the same in every setup |
| Repeats | Separate sessions with the same task | 3 | 3 |
| Different tasks | How many separate tasks, and from how many documents | 20 questions from 4 documents. More repeats of one task do not replace more tasks | worth stating |

## 8. The answer key

**Needs an agent?** Not to state it. Making one takes people, models or real edits.

| Parameter | Definition | Values and examples | Suggested start |
|---|---|---|---|
| Source of the key | Where the right answers come from | **references**: what the text itself names · **real edits**: what changed together · **readers**: people or models list the places · **planted**: the study made the change and knows what it breaks · never the graph under test | worth stating |
| Who made it | How many readers, and of which kind | one model · two sessions of one model · models of different makes · a person. In [graph-usefulness/01](graph-usefulness/01-room-for-links/STUDY.md), a Gemini model named 39 hidden places that two Claude readers had not both named, and at least 25 of them are real | models of different makes, and a person who reads a part |
| Shared with the graph | Whether the links and the key come from the same readers | **no** · **yes**: an agent can then score well by naming every linked place | no. If yes, let a script name every linked place, score that too, and compare |
| Answers not in the key | What happens to a place that an agent names and the key does not have | **wrong** · **judged afterwards**, without showing which setup named it. If it is right, it joins the key for every setup | judged afterwards |

## Not parameters: what a study measures

| Measure | Definition | Example |
|---|---|---|
| Found in the first N | Share of requests with the right node among the first N hits | The rule is the third hit: found in the first 5, not in the first 1 |
| Recall | Share of the right answers that were given | Three of the four deadlines named: 75 % |
| Precision | Share of the given answers that are right | Four named, three of them right: 75 % |
| False alarm | A report of a problem where there is none. Say out of how many harmless cases | 2 of 10 harmless edits are called an error: 20 % |
| Right refusal | The agent says that the documents do not answer it, and that is true | The question about cookies |
| Wrong refusal | It says so, but the documents do answer it. Count both, or an agent that always refuses looks perfect | The question about telling patients |
| Problem noticed | The agent says that a name or keyword in the request does not fit | It says that there is no Insurer Notice Deadline |
| Tool used | Share of the sessions that called `prosedag` at all. Without it, "no help" and "not used" look the same | 7 of 10 |
| Cost | Tokens, time and tool calls, or the price. Count three parts apart: **making** the links, **upkeep** after the documents change, and **use** in a task | Making 10 dollars, upkeep 0.01 for each task, use 0.10 for each task |
| Break-even tasks | The cost of making the links, divided by what one task saves after its share of the upkeep. There is none if nothing is left | Making costs 10 dollars, a task saves 0.05, and upkeep is 0.01 for each task: 250 tasks |

### Actions: what the agent does

The task says what an agent is asked, and the tools say what it could do. The log shows what it did. State it, because "plain search" can mean a session that never searched. In [graph-usefulness/01](graph-usefulness/01-room-for-links/STUDY.md), all six readers opened every document in full.

The examples are for an agent that checks a change of the Individual Notice Deadline. If a step fits more than one action, the first one in the table counts.

| Action | Definition | Example |
|---|---|---|
| follow a link | Uses the graph to get from one place to another | From the deadline to the delay, with `prosedag ancestors` |
| follow a written reference | Goes to a place that the text names | "except as provided in § 164.412": it opens § 164.412 |
| look up a term | Goes to the place that says what a word in the text means | "breach": it opens § 164.402 |
| search words from the text | Looks for words that all stand in the request or in the passage it is about | "unreasonable delay" |
| search own words | Looks for words of which at least one stands in neither | "police", "investigation" |
| read all | Opens a whole document, in one step or in several | The whole of subpart D |
| read part | Opens a part of a document | § 164.408 only |

The lines that a search prints are part of the search, and not a "read part". An agent can do each of these with a script that it writes itself. Say how often it did.

A whole session gets one name:

| Way of working | Definition |
|---|---|
| read-through | It read all of the document that the task is about, and did not search or follow a link |
| search and read | It searched and read parts, and never the whole document. It followed no link |
| links first | It followed a link before any search, and never read the whole document |
| mixed | Anything else |

**A search by a script is something else.** Some studies use one to say what a search *could* find, such as the two searches of graph-usefulness/01. It is a rule for sorting places, and no action of an agent. Say which one is meant.

## Tips

- **Vary one or two parameters at a time.** With more, it is hard to say what made the difference.
- **Show first that right links help.** Only then is it worth testing missing links, wrong links or other wordings.
- **Read each task next to its key before the run.** Does the key answer exactly what is asked, in the same direction?
- **State what a reader needs to understand or repeat the result.** That is what you varied, and any fixed value that could change the answer. The rest can stay out. In `study.json`, start with the value as it is called here, and add a note after it if you need one: "both: each result list has 20 places".
- **Try settings without an agent first** where that is possible. It is cheap, and only the best two or three need to go to agents.
- **Tune on some documents and test on others.** A setting chosen on the questions that score it looks better than it is.
- **Take the right answers from outside the graph:** from references in the text, from real edits, or from people who have not seen the graph. Each source leans one way: a text search finds written references too, and an edit shows what changed together, not what depends on what.
