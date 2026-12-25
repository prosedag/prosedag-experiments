# Check benefit

`prosedag check` reports broken structure in annotated documents without a model: circles, citations of something that does not exist, and nodes without an edge. This topic asks when that is worth having, for a model that can also read, search and write scripts.

## Studies

- [01-broken-structure](01-broken-structure/STUDY.md): An edit was made. Does a model with plain tools overlook a defect that `check` reports? **Finished**: no. Haiku and Sonnet found all 8 planted defects and called neither of the 2 harmless edits a defect. The setup with the tool was not needed.

## Takeaways

- **A model that is asked finds these defects itself.** It needs the current syntax guide and a shell. In a third of the sessions it wrote its own small checker.
- **Run `prosedag check` all the same.** It takes less than a second, costs nothing and always gives the same answer.
- **Not tested yet:** whether a model breaks the structure when it makes an edit itself and nobody asks it to check. The answer would change little, because the skill of version 0.4.1 already says to run `check` after every edit. Also what `check` does not report: a citation of the wrong node, a premise that was removed, or a rule that is out of date.
