<!-- Generated from docs/learning-path.md by tools/split_export.py. Do not edit here: edit the live doc, re-export it, and re-run the script. -->

# FDE 101: the four-week zero-to-hero course

Four weeks take you from how a model works to a measured, affordable system, and you learn it in public on Agent Dev Thai. It runs from Dec 7, 2026 to Jan 3, 2027 as FDE 101, your New Year challenge. Each week is ten hours in five two-hour sessions: two hours of reading, six of building and two of publishing.

FDE stands for [forward deployed engineer](https://www.deeplearning.ai/the-batch/forward-deployed-engineers-and-the-future-of-ai-engineering), an engineer placed inside a client company to build AI workflows around that company's needs. FDE 101 teaches the technical core of that job: how models behave, evaluation, retrieval and cost. The client's side, their data, permissions and platforms, comes in Stages 6, 7, 11 and 12.

Every week starts from zero and builds its tools from scratch, with no frameworks, so followers can read every line. The weeks cover Stages 2, 1, 4 and 3 of the full path, so those stages' ideas, pass bars and quizzes apply.

| Week | Dates | From zero | To hero | Sunday deep dive |
| --- | --- | --- | --- | --- |
| 1 | 7 to 13 Dec | What a token is | You can predict how a model will behave | What Thai costs in tokens, and why |
| 2 | 14 to 20 Dec | What a test means when answers vary | A graded agent with a tested judge in CI | I graded 40 real runs of my own agent |
| 3 | 21 to 27 Dec | Similarity worked out by hand | A measured retrieval system in Thai and English | RAG from scratch: what each change did |
| 4 | 28 Dec to 3 Jan | What is in the window and what it costs | The same systems at half the cost | Four weeks from zero: the numbers |

## Week files

- [Week 1, 7 to 13 December: How models work](week-1-how-models-work.md)
- [Week 2, 14 to 20 December: Evaluation](week-2-evaluation.md)
- [Week 3, 21 to 27 December: RAG from scratch](week-3-rag-from-scratch.md)
- [Week 4, 28 December to 3 January: Context and cost](week-4-context-and-cost.md)

## Learning in public on Agent Dev Thai

FDE 101 is zero to hero, learned together. You publish as you go: a short log after every session and a deep dive every Sunday, starting with a kickoff post on Dec 6, 2026.

- **Kickoff:** the four-week plan, the two ways to follow and the repo. Ask who is in.
- **Daily log, 20 in all:** five lines after each session. Say what you tried, what you predicted, what you measured, what you got wrong and what comes next. About ten minutes.
- **Sunday deep dive, four in all:** a long post with the code and the numbers. About an hour.
- **One public repo:** a folder for each session, with notes in Thai, the code and the results.
- **Two ways to follow:** a starter track with one no-code exercise a week, and a builder track that codes along from the repo.
- **Predict first:** ask for guesses before you reveal a number. It is the habit the course itself trains.
- **Keep it yours:** use numbers from your own agent stack, and leave out work systems and anything about clients.
- **Afterwards:** the vote picks season two from the full path or the production agents track, and the series becomes the outline of an Academy track.

| Week | Starter exercise for followers |
| --- | --- |
| 1 | Guess, then count the tokens in one paragraph in Thai and in English |
| 2 | Save ten real answers from an AI tool you use and mark each pass or fail, with the reason |
| 3 | Write ten questions about one PDF, note the page that answers each, and score an AI's answers |
| 4 | Take your longest prompt, cut every line the model does not need, and compare the answers |

## Reading list

| Read | Part | Hours | Week |
| --- | --- | --- | --- |
| [AI Engineering](https://www.oreilly.com/library/view/ai-engineering/9781098166298/), Chip Huyen | The foundation models chapter and the inference optimization chapter | 3 | 1, 4 |
| [Evals for AI Engineers](https://www.oreilly.com/library/view/evals-for-ai/9798341660717/), Shankar and Husain | Chapters 3, 5 and 7 | 2.5 | 2, 3 |
| [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents), Anthropic | All | 0.5 | 2 |
| [Introducing Contextual Retrieval](https://www.anthropic.com/engineering/contextual-retrieval) and its [cookbook](https://platform.claude.com/cookbook/capabilities-contextual-embeddings-guide), Anthropic | All | 1 | 3 |
| [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), Anthropic | All | 0.5 | 4 |
| [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching), Claude API docs | All | 0.5 | 4 |

Required reading totals 8 hours, two a week, and the hours are estimates. Optional for week 1: Karpathy's [Deep Dive into LLMs like ChatGPT](https://www.youtube.com/watch?v=7xTGNNLPyMI), a video of about three and a half hours.

After week 4, the vote and your own needs pick the next stage from the full path: the company data stages if a data team is in the picture, fine-tuning or classic machine learning for depth.
