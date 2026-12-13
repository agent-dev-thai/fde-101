# LEARNING — resource first, then build

Every unit runs the same four steps, in order. Do not start Build until Read is done.

1. **Read** — the resource below. No code.
2. **Explain** — the concept in your own words + one prediction → Monday post
3. **Build** — the smallest change that tests the prediction → Wednesday post
4. **Break** — read the failures, name them, count them → Friday post

Sunday deep dive = the week's units, with the numbers from `TABLE.md`.

Finished product: a Thai/English bot over SET 56-1 filings — RAG for narrative,
a semantic layer for numbers, page citations, refusal, evals, cost per question.

Status: `[x]` done · `[~]` built, post not yet out · `[ ]` not started.

## Season 1 — from "the bot reads the PDF" to "the bot answers with page citations"

| # | Unit | Read | Build | Status |
|---|---|---|---|---|
| 0 | Why plain chat fails on filings | [AI capabilities and limitations](https://academy.claude.com/courses/ai-capabilities-and-limitations) | `tools/u0_no_docs.py`: 30 questions, no documents. FY2025 numbers: both models say "I don't know" (0/18 made up; the 19th asks a share count that has not changed in years, Opus knew it). Old facts: Opus 5/6, Haiku 0/6 and confidently wrong (founded 1972, listed 1994). → `runs/u0_no_docs.json` | [~] |
| 1 | Tokens, and what Thai costs | [04_parameters.ipynb](https://github.com/anthropics/courses/blob/master/anthropic_api_fundamentals/04_parameters.ipynb) (Tokens section) | `tools/u1_tokens.py`, `tools/u1_recount.py`: the PTT Thai report is about 1M tokens when every page is read as an image (0.96M text only, 1.07M with table markup); pdftotext counted 1.63M and 1.23M because of layout spaces, a menu repeated on every spread and broken marks. Same report, Thai costs about 2.2× the tokens of English → `runs/u1_tokens.json`, `runs/u1_recount.json` | [~] |
| 2 | Messy data | — (this repo is the resource: `HANDOFF.md` notes) | Extract 862 pages; measure U+FFFD and missing tone marks | [~] |
| 3 | What an eval is | [Introduction to evals](https://academy.claude.com/courses/introduction-to-evals), [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) | 30-question set + scorer, random floor 0.00 | [~] |
| 4 | Embeddings | [Building with the Claude API](https://academy.claude.com/courses/building-with-the-claude-api) — Text embeddings | `v2_vector`: 0.08; bge-m3 also 0.08 | [~] |
| 5 | Fix the ruler | [Introduction to evals](https://academy.claude.com/courses/introduction-to-evals) | `questions-v2.tsv`: more pages, multi-page gold (v1 stays frozen) | [ ] |
| 6 | Chunking | [Introducing Contextual Retrieval](https://www.anthropic.com/engineering/contextual-retrieval) — chunking part | Token-based chunks vs 1,200 chars vs one chunk per page | [ ] |
| 7 | Keyword search + Thai word segmentation | [RAG guide](https://github.com/anthropics/claude-cookbooks/blob/main/capabilities/retrieval_augmented_generation/guide.ipynb) | `v3_hybrid` | [ ] |
| 8 | Reranking | [RAG guide](https://github.com/anthropics/claude-cookbooks/blob/main/capabilities/retrieval_augmented_generation/guide.ipynb) — reranking | `v4_rerank` | [ ] |
| 9 | Contextual retrieval | [Introducing Contextual Retrieval](https://www.anthropic.com/engineering/contextual-retrieval), [contextual-embeddings cookbook](https://github.com/anthropics/claude-cookbooks/tree/main/capabilities/contextual-embeddings) | `v5_contextual` | [ ] |
| 10 | Answer, cite, refuse | [Building with the Claude API](https://academy.claude.com/courses/building-with-the-claude-api) — RAG and citations | Answer layer with page citations; refuse the 5 unanswerable | [ ] |

## Season 2 — from "answers" to "an enterprise-shaped product"

| # | Unit | Read | Build | Status |
|---|---|---|---|---|
| 11 | Semantic layer | Resource TBD — pick one and verify before linking | `metrics.yaml`: revenue, net profit, margin, YoY, with TH/EN names | [ ] |
| 12 | Tool use and routing | [Tool use with the Messages API](https://academy.claude.com/courses/tool-use-with-the-messages-api) | Router: narrative → RAG, number → metric tool | [ ] |
| 13 | LLM judge | [Introduction to evals](https://academy.claude.com/courses/introduction-to-evals) | Judge agrees with your labels on 18 of 20 | [ ] |
| 14 | Cost and caching | [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching), [cost_optimization.ipynb](https://github.com/anthropics/claude-cookbooks/blob/main/cost_optimization/cost_optimization.ipynb) | Same score, half the cost | [ ] |
| 15 | Latency and traces | [latency_optimization.ipynb](https://github.com/anthropics/claude-cookbooks/blob/main/latency_optimization/latency_optimization.ipynb), [opentelemetry_tracing.ipynb](https://github.com/anthropics/claude-cookbooks/blob/main/observability/opentelemetry_tracing.ipynb) | One trace per answer; p50/p95 | [ ] |
| 16 | Permissions | — | "analyst" vs "public" see different documents | [ ] |
| 17 | MCP | [Introduction to MCP](https://academy.claude.com/courses/introduction-to-model-context-protocol) | Expose the bot as an MCP server | [ ] |
| 18 | Ship | [Claude Code 101](https://academy.claude.com/courses/claude-code-101) | Chat page + "not investment advice" | [ ] |

## Rules

- One unit at a time. Read before build.
- A unit is done when its run is in `runs/` and its row is in `CHANGELOG.md`.
- The prediction is written down before the build, wrong ones included.
