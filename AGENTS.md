# Working on proseDAG experiments

These are defaults, not a checklist. If one does not fit, do something better and say why.

## Ask a question that matters

- Say first what would be done differently for each possible answer. If nothing would change, pick another question.
- Pick the parameters that matter for the question, and state them. [PARAMETERS.md](PARAMETERS.md) has definitions and examples to choose from.
- Start small and read the outputs yourself. Add samples only when the result is close and the answer matters.
- If every setup scores near 100 % or near 0, change the task, not the sample size. The [first study](archive/pre-alpha-record/agent-cli-benefit/01-single-seeded-defect/STUDY.md) ran 943 sessions, and both main setups found all 77 defects that counted.
- Before a bigger run, step back: would another kind of document, task or user teach more?
- Write down surprises, even when they do not fit the question. They are often the next question.

## Write for somebody who was not there

- A result page starts with "In plain words": the question, the result and what to do now, in about 150 words, and never more than 200. Explain the test case there in everyday words.
- Use the common word for a thing. If a page needs a word of its own, explain it at first use or in [TERMS.md](TERMS.md).
- Before the merge, give this part to a fresh reader that sees nothing else. If it cannot say what was asked, what the result is and what to do, rewrite the part.

## Let git do the work

- Push the question, the prompts and any pass mark before the run, and the raw outputs after it. The history then proves the order.
- Use a branch or worktree for each idea. Keep a short note of the ones that failed.
- Real commits and diffs are good tasks and good answer keys. Look there before making something up.
- The [tool](https://github.com/prosedag/prosedag), the experiments and the [datasets](https://github.com/prosedag/prosedag-datasets) are separate repositories. Name a release or commit of the others instead of copying their files, and link issues across them.

## Agents under test

- Tell them what is asked, not how to do it, and watch what they do.
- Run them in [bubblewrap](https://github.com/containers/bubblewrap) with only their task folder. Internet access is fine; keep a log of what they fetched.
- Test the sandbox before the first run: try to read a file outside it. Some tools start without a sandbox and do not stop.
- Push the answer key after the run, since a public key can be found.
