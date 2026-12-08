<!-- Generated from docs/learning-path.md by tools/split_export.py. Do not edit here: edit the live doc, re-export it, and re-run the script. -->

# Week 1, 7 to 13 December: How models work

- **From zero:** What a token is
- **To hero:** You can predict how a model will behave
- **Sunday deep dive:** What Thai costs in tokens, and why
- **Starter exercise for followers:** Guess, then count the tokens in one paragraph in Thai and in English

## Sessions

- [ ] **Session 1, tokens.** Read the first half of the foundation models chapter in *AI Engineering*. Write a tiny byte-pair tokenizer from scratch and count tokens for one passage in Thai and in English, with yours and with a real one.
- [ ] **Session 2, sampling.** Finish the chapter. Send one prompt 20 times at three temperatures and chart how often the answer changes.
- [ ] **Session 3, the context window.** Plant one fact at the start, middle and end of a long context and measure recall. Add ten irrelevant documents and measure again.
- [ ] **Session 4, size and reasoning.** Run 20 questions with known answers on a small and a large model, with and without extended reasoning. Record accuracy, time and cost.
- [ ] **Session 5, deep dive.** Take the Stage 2 quiz. Write the deep dive on what Thai costs in tokens, with your tokenizer code.

## Tutor opener

Paste this to start the week's opening quiz with the socratic-tutor skill. From the second session on, start with `resume from:` and the state saved in `progress.md`.

```text
Teach me week 1 of my course: how language models work.
Use exactly these subskills:
1. Tokens and byte-pair encoding
2. What Thai costs in tokens
3. Next-token prediction and the context window
4. Sampling and temperature
5. Recall as the window fills
6. Model size and reasoning
Target level 4 on each. Stop after 15 minutes and give me today's session.
Ask in Thai when I answer in Thai.
```

## Stage 2: How models behave

You have the mathematics from Andrew Ng's course. What you need now is a working picture of tokens, context and sampling that lets you predict a failure before it costs you. About 5 hours.

**Ideas to own**

- Text becomes tokens, and cost, limits and speed are all counted in tokens. The same sentence can cost more in Thai than in English.
- The model predicts the next token from what is in its context window. It knows nothing else about your session.
- Sampling makes output vary. Temperature trades consistency for variety, so one good answer proves little.
- Long contexts degrade. Recall drops as the window fills, and irrelevant text hurts.
- Extra reasoning buys accuracy with time and money. Treat it as a dial.
- Training has a cutoff date. For anything recent the model is guessing unless you give it retrieval or tools.
- An embedding turns text into a vector. Near vectors mean similar wording, which is different from agreeing or being true.
- Benchmark rankings say little about your task. Your own eval from Stage 1 is the ranking that counts.

**Build**

Run eight predict-then-test experiments with the Stage 1 harness, writing your prediction before each. A suggested set: token counts for one passage in Thai and English; answer stability over 20 runs at two temperatures; recall of a fact at the start, middle and end of a long context; accuracy with and without extended reasoning; a small model against a large one on your eval; the effect of ten irrelevant documents; JSON validity with and without structured output; and embedding similarity for two sentences with opposite meanings.

**Pass bar**

- Eight experiments, each with a prediction, a result and one sentence on why.
- At least two predictions that turned out wrong. If none did, the experiments were too easy.

**Check yourself**

1. Why can one prompt give two different answers?
2. Why might a fact in the middle of a long prompt be missed?
3. Two sentences with opposite meanings have nearly the same embedding. What does that break?

**Resources**

- [Deep Dive into LLMs like ChatGPT](https://www.youtube.com/watch?v=7xTGNNLPyMI), Andrej Karpathy: about three and a half hours, for a general technical audience
- [AI Engineering](https://www.oreilly.com/library/view/ai-engineering/9781098166298/), Chip Huyen (O'Reilly, 2025): the chapter on foundation models. The book is a good single companion for this whole path.
- [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), Anthropic, September 2025: the part on context as a limited attention budget

**Teach it back:** what Thai costs in tokens, with your own measurements.
