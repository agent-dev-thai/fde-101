<!-- Generated from docs/learning-path.md by tools/split_export.py. Do not edit here: edit the live doc, re-export it, and re-run the script. -->

# Week 3, 21 to 27 December: RAG from scratch

- **From zero:** Similarity worked out by hand
- **To hero:** A measured retrieval system in Thai and English
- **Sunday deep dive:** RAG from scratch: what each change did
- **Starter exercise for followers:** Write ten questions about one PDF, note the page that answers each, and score an AI's answers

## Sessions

- [ ] **Session 11, similarity.** Embed ten sentences and compute their similarity in your own code. Find two that sit close together and mean the opposite. Pick three annual reports, two in English and one in Thai, and parse them.
- [ ] **Session 12, the baseline.** Write 30 questions in both languages with the page that answers each. Build retrieval with no framework: chunk, embed, store in pgvector and query with SQL. Score retrieval and answers.
- [ ] **Session 13, hybrid search.** Read chapter 7 of *Evals for AI Engineers*. Add keyword search with Thai word segmentation, merge it with vector search, then add a reranker. Score after each.
- [ ] **Session 14, context.** Read Anthropic's Contextual Retrieval post and cookbook. Add context to each chunk and score again. Name the top three failure types and count them.
- [ ] **Session 15, deep dive.** Finish the results table, split by language. Take the Stage 4 quiz and write the deep dive.

## Tutor opener

Paste this to start the week's opening quiz with the socratic-tutor skill. From the second session on, start with `resume from:` and the state saved in `progress.md`.

```text
Teach me week 3 of my course: retrieval-augmented generation.
Use exactly these subskills:
1. Embeddings and similarity
2. Scoring retrieval and answers apart
3. Parsing and chunking
4. Hybrid search and Thai word segmentation
5. Reranking and contextual retrieval
6. Citing a page or declining
Target level 4 on each. Stop after 15 minutes and give me today's session.
Ask in Thai when I answer in Thai.
```

## Stage 4: RAG you can measure

You know the pipeline. What you have not done is prove that a retrieval change helped, and that proof is the skill this stage builds. About 7 hours.

**Ideas to own**

- Retrieval and generation fail separately, so score them separately. Did the right passage come back, and did the answer stay inside it?
- The test set comes before the pipeline. Write 40 questions by reading the documents, each with the page that answers it.
- Error analysis beats metric shopping. Read 50 wrong answers, name the failure types, count them, and fix the biggest.
- Add one technique at a time and keep it only if the score moves: keyword plus vector search, a reranker, context added to each chunk.
- Parsing caps everything. Tables, footnotes and two-column layouts in real PDFs often break more answers than the choice of embedding model.
- Declining is a feature. Every answer cites its page or says it does not know.

**Build**

Build a RAG system over four to six public annual reports in a mix of languages: most in English from listed luxury groups such as LVMH, Kering, Hermès and Richemont, and at least two in Thai from retail groups listed on the Stock Exchange of Thailand. Use TypeScript, Postgres with pgvector, and Claude. Score a plain baseline first, then add hybrid search, a reranker and contextual retrieval, scoring after each. The corpus doubles as study of the industry's vocabulary.

Write the test questions in both languages, and include some asked in Thai about an English document. Report every score per language. Thai has no spaces between words, so keyword search needs a word segmenter before it can match anything.

**Pass bar**

- A results table with at least four rows: the baseline and three changes, each with retrieval recall at 5 and answer correctness, split by language.
- The top three failure types, with counts.
- A page citation on every answer, and a correct refusal on five questions the reports cannot answer.

**Check yourself**

1. Recall at 5 went up and answer quality went down. Give two causes.
2. When does keyword search beat vector search, and what must happen to Thai text first?
3. Your judge model says 90% of answers are correct. How do you know the judge is right?
4. A figure sits in a table that the parser flattened. What are your options?

**Resources**

- [Introducing Contextual Retrieval](https://www.anthropic.com/engineering/contextual-retrieval) and its [cookbook](https://platform.claude.com/cookbook/capabilities-contextual-embeddings-guide), Anthropic
- [Evals for AI Engineers](https://www.oreilly.com/library/view/evals-for-ai/9798341660717/), Shankar and Husain (O'Reilly, October 2026): chapter 3 on error analysis, chapter 7 on evaluating RAG
- [Evalite](https://github.com/mattpocock/evalite), a TypeScript eval runner built on Vitest, MIT licence; version 1 is still in beta
- Your Planora RAG primer from March 2026, for the mechanics

**Teach it back:** why a RAG system needs a test set before it needs a better model.
