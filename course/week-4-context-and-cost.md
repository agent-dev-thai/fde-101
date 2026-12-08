<!-- Generated from docs/learning-path.md by tools/split_export.py. Do not edit here: edit the live doc, re-export it, and re-run the script. -->

# Week 4, 28 December to 3 January: Context and cost

- **From zero:** What is in the window and what it costs
- **To hero:** The same systems at half the cost
- **Sunday deep dive:** Four weeks from zero: the numbers
- **Starter exercise for followers:** Take your longest prompt, cut every line the model does not need, and compare the answers

## Sessions

- [ ] **Session 16, the budget.** Read Anthropic's context engineering post. Write a context budget for your week 2 agent and your week 3 retrieval system: what is in the window, in what order, and what each part costs in tokens.
- [ ] **Session 17, caching.** Read the prompt caching docs. Put stable content first, turn caching on, and measure cost and latency before and after.
- [ ] **Session 18, tools and structure.** Cut one tool's output to the fields the agent uses, and move one answer that a program reads to structured output. Re-run the evals.
- [ ] **Session 19, routing.** Skim the inference optimization chapter in *AI Engineering*. Send easy cases to a smaller model and escalate the rest. Re-run the evals and confirm the score held.
- [ ] **Session 20, the finale.** Finish the before-and-after table for both systems. Take the Stage 3 quiz and write the last deep dive, with a vote on season two.

## Tutor opener

Paste this to start the week's opening quiz with the socratic-tutor skill. From the second session on, start with `resume from:` and the state saved in `progress.md`.

```text
Teach me week 4 of my course: context and cost.
Use exactly these subskills:
1. The context budget
2. Prompt caching and prefix order
3. Tool design
4. Structured output
5. Routing by difficulty
6. Measuring cost and latency
Target level 4 on each. Stop after 15 minutes and give me today's session.
Ask in Thai when I answer in Thai.
```

## Stage 3: Context and cost engineering

Advanced use is mostly deciding what goes into the context window and what each call costs. You already do the first for agents, and this stage adds the numbers. About 6 hours.

**Ideas to own**

- Context is a budget. Aim for the smallest set of high-signal tokens that gets the result.
- Order matters for cost. Put stable content first and changing content last, so prompt caching can reuse the prefix.
- Tools are prompts. Their names, descriptions and return shapes decide how well an agent uses them. Return less, and make it relevant.
- Anything a program reads should come back as structured output against a schema.
- Long tasks need compaction, notes kept outside the window, and sub-agents with clean contexts.
- Route by difficulty. Send easy cases to a small model, escalate the hard ones, and batch whatever is not urgent.
- Measure cost and latency per feature, at the median and the slow tail.

**Build**

Take the flow you graded in Stage 1 and halve its cost without lowering its score. Trim the context, add caching, move steps to a smaller model where the eval allows, and batch what can wait.

**Pass bar**

- A before-and-after table: cost per run, slow-tail latency and eval score.
- A score that did not drop.
- A one-page context budget for the flow: what is in the window, in what order, and why.

**Check yourself**

1. Why does a timestamp at the top of a system prompt defeat caching?
2. A tool returns 5,000 tokens of JSON and the agent needs two fields. What do you change?
3. When does routing to a small model cost more overall?

**Resources**

- [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), Anthropic
- [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching), Claude API docs. The same docs cover batch processing and structured outputs.
- AI Engineering, Chip Huyen: the chapter on inference optimization

**Teach it back:** how you halved an agent's bill and proved nothing got worse.
