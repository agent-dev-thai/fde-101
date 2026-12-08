<!-- Generated from docs/learning-path.md by tools/split_export.py. Do not edit here: edit the live doc, re-export it, and re-run the script. -->

# Week 2, 14 to 20 December: Evaluation

- **From zero:** What a test means when answers vary
- **To hero:** A graded agent with a tested judge in CI
- **Sunday deep dive:** I graded 40 real runs of my own agent
- **Starter exercise for followers:** Save ten real answers from an AI tool you use and mark each pass or fail, with the reason

## Sessions

- [ ] **Session 6, real runs.** Read *Evals for AI Engineers*, chapter 3. Pull 40 real runs of one agent flow you use, such as a Thufir skill, and label the first 20 pass or fail with a note.
- [ ] **Session 7, failure types.** Label the rest. Group the notes into failure types and count them.
- [ ] **Session 8, graders.** Read chapter 5 and Anthropic's post on agent evals. Write a 50-line eval runner from scratch and two code graders.
- [ ] **Session 9, the judge.** Write a model judge. Test it on 20 labelled runs it has not seen, and fix its prompt until it agrees on 18.
- [ ] **Session 10, deep dive.** Run the suite in CI and plant a regression to watch it fail. Take the Stage 1 quiz and write the deep dive.

## Tutor opener

Paste this to start the week's opening quiz with the socratic-tutor skill. From the second session on, start with `resume from:` and the state saved in `progress.md`.

```text
Teach me week 2 of my course: evaluating AI systems.
Use exactly these subskills:
1. What an eval is
2. Error analysis
3. Choosing a grader
4. Testing a judge against labels
5. Rates, not single runs
6. Regression suites in CI
Target level 4 on each. Stop after 15 minutes and give me today's session.
Ask in Thai when I answer in Thai.
```

## Stage 1: Evaluation

The gap between a power user and an engineer is measurement. Start on a system you already run, so the lesson is about grading and not about building. About 8 hours.

**Ideas to own**

- An eval is a task, a grader and a score. Twenty to fifty real cases teach more than a thousand invented ones.
- Error analysis comes first. Read the outputs, note what went wrong in each, group the notes, and count. The groups tell you what to measure.
- Graders come in three kinds: code checks, a model acting as judge, and human review. Use the cheapest one that is right.
- A judge is a classifier and needs its own test. Check how often it agrees with your labels on cases it has not seen, for passes and fails separately.
- Models are not deterministic. Run each case several times and report a rate.
- New capabilities start with low scores and climb. Once they pass, they become regression tests that run on every change.

**Build**

Pick one agent flow you use daily, such as a Thufir skill. Collect 40 real runs, label each pass or fail with a note, and group the failures. Write two code graders and one model judge, check the judge against 20 labelled runs it has not seen, and run the suite in CI.

**Pass bar**

- A failure list with counts, largest first.
- A judge that agrees with your labels on at least 18 of the 20 unseen runs, with its misses read and explained.
- A CI run that fails when you plant a regression.

**Check yourself**

1. Why label by hand before writing a judge prompt?
2. Your judge agrees with you 95% of the time, and 95% of runs pass. Why is that agreement weak evidence?
3. One run passed and one failed on the same input. What do you report?
4. When is a code check better than a model judge?

**Resources**

- [Evals for AI Engineers](https://www.oreilly.com/library/view/evals-for-ai/9798341660717/), Shankar and Husain (O'Reilly, October 2026): chapter 3 on error analysis, chapter 5 on automated evaluators
- [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents), Anthropic, January 2026
- [Evalite](https://github.com/mattpocock/evalite), a TypeScript eval runner built on Vitest

**Teach it back:** why 'it worked when I tried it' is not evidence.
