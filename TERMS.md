# Basic terms

The study pages use these words. Each one is explained here once.

## A small example

A shop has two rules. The second one is right only because of the first one: a customer can complain when the delivery is late. In the Markdown that [proseDAG](https://github.com/prosedag/prosedag) reads, they look like this:

```markdown
**Rule (Delivery):** The shop delivers within 3 days.

**Rule (Complaints):** Customers can complain from day 4 [→ @rule:delivery (depends_on)].
```

| Word | Meaning | In the example |
|---|---|---|
| **Node** | A piece of text with a name, such as a rule or a definition | "Delivery" and "Complaints" |
| **Link**, or **edge** | A mark that says which node depends on which | `[→ @rule:delivery (depends_on)]` |
| **Graph** | All nodes and links of the documents together | Two nodes and one link |
| **Path** | One link, or a chain of several | From "Complaints" to "Delivery" |
| **Circle** | A chain of links that leads back to where it started. Then no rule in it stands on its own | "Delivery" would also depend on "Complaints" |
| **To annotate** | To add these names and links to a document | |

If the shop now needs 10 days, the rule on complaints is wrong too. The link is written in the rule on complaints, so somebody who edits the rule on delivery does not see it. The command `prosedag shop.md ancestors @rule:delivery` lists the rules that depend on it. They are called ancestors because the links lead from them to the changed rule.

**`prosedag check`** is a command that reports broken structure: a circle, a link to a node that does not exist, or a node without any link. It does not know which links are missing. It also does not know whether a rule is true.

**The skill** is a text that tells an AI agent how to annotate documents for proseDAG.

## How a study works

| Word | Meaning |
|---|---|
| **Model** | An AI model. Haiku is a small and cheap one, and Sonnet is a larger one. Both are made by Anthropic |
| **Agent** | A model that works on a task by itself, with tools |
| **Session** | One run of an agent, from the request to the answer |
| **A session counts** | It ran without a fault and followed the rules, so its answer is used |
| **Plain tools** | The agent can read files, search them and write small scripts. It has no links and no proseDAG |
| **On the screen** | The text was in something that the agent read, or in its search results |
| **Hidden** | Said of a place that a paragraph depends on, if a simple search script does not find it. An agent may still find it |
| **Reader** | A model or a person that reads documents for the study, for example to list what a paragraph depends on |
| **Answer key**, or **key** | The list of correct answers that a session is graded against |
| **Planted** | Put into the text on purpose, to see whether somebody finds it |
| **Pilot** | A small first test, before the main run |
| **Arm**, or **setup** | One of the variants that a study compares, for example with links and without |
| **To freeze**, or **to lock** | To publish the plan before the run, with a checksum of the files, so that nobody can change it unseen |
| **Trial** | A few sessions that help to decide what to do next. It is smaller than a study, and has no verdict |

## Verdicts

A study makes a claim before the run and says what would count for it and against it. The page of the study states the exact goal.

| Verdict | Meaning |
|---|---|
| `PASS` | The result reached the goal that was set before the run |
| `PARTIAL` | The result reached only a part of the goal |
| `FALSIFIED` | The result clearly missed the goal, so the claim is rejected. The study itself worked |
| `INCONCLUSIVE` | The result is too close to the goal, or too much is missing, to decide |

## The Ethereum case

Studies [03](graph-usefulness/03-missed-effects/STUDY.md), [04](graph-usefulness/04-blind-links/STUDY.md) and [05](graph-usefulness/05-place-or-reason/STUDY.md) use the same real case. It is disputed whether it was a mistake at all, see the end of this section. They call it **hard 1**, because it was the first of two hard cases in study 03. It comes from the specification of Ethereum, a network of computers that agree on a chain of blocks.

- A **builder** offers to make the contents of a block. The parts "In plain words" on the study pages call it a bidder. The contents are called the **payload**.
- The offer is a **bid**.
- A computer in the network checks a bid before it forwards the bid. One rule says that the builder must be active, that is, it has paid its deposit and has not started to leave. The studies call this **the overlooked rule**.

Then the authors changed another part of the text and gave builders a new way to leave. A builder can now leave at the start of the next block, just before the bid is used. So the check can accept a bid that the next block refuses. The authors did not notice this at the time. They corrected the rule 73 days later.

**Why it is disputed.** The old rule does not say at which moment the builder has to be active. If it means the moment after the builder has left, the rule was never wrong.
