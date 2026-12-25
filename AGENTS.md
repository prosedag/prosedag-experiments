# Working on proseDAG experiments

These are defaults, not a checklist. If one does not fit, do something better and say why.

## Ask a question that matters

- Say first what we would do differently for each possible answer. If nothing would change, pick another question.
- Pick the parameters that matter for the question, and state them. [PARAMETERS.md](PARAMETERS.md) has definitions and examples to choose from.
- Start small and read the outputs yourself. Add samples only when the result is close and the answer matters.
- If every setup scores near 100 % or near 0, change the task, not the sample size. Our [first study](archive/pre-alpha-record/agent-cli-benefit/01-single-seeded-defect/STUDY.md) ran 943 sessions, and both main setups found all 77 defects that counted.
- Before a bigger run, step back: would another kind of document, task or user teach us more?
- Write down surprises, even when they do not fit the question. They are often the next question.

## Let git do the work

- Push the question, the pass mark and the prompts before the run, and the raw outputs after it. The history then proves the order.
- Use a branch or worktree for each idea. Keep a short note of the ones that failed.
- Real commits and diffs are good tasks and good answer keys. Look there before making something up.
- The [tool](https://github.com/prosedag/prosedag), the experiments and the [datasets](https://github.com/prosedag/prosedag-datasets) are separate repositories. Name a release or commit of the others instead of copying their files, and link issues across them.

## Agents under test

- Tell them what is asked, and not how to do it. Before you add a sentence to a prompt, ask: does it explain the question, or does it steer the work? Leave out the second kind. Then watch what they do, and write it down.
- Run them in [bubblewrap](https://github.com/containers/bubblewrap) with only their task folder. Internet access is fine; keep a log of what they fetched.
- Test the sandbox before the first run: try to read a file outside it. Some tools start without a sandbox and do not stop.
- Push the answer key after the run, since a public key can be found.
