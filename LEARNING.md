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
| 0 | Why plain chat fails on filings | [AI capabilities and limitations](https://academy.claude.com/courses/ai-capabilities-and-limitations) | `tools/u0_no_docs.py`: 30 questions, no documents. FY2025 numbers: both models say "I don't know" (0/18 made up; the 19th asks a share count that has not changed in years, Opus knew it). Old facts: Opus 5/6, Haiku 0/6 and confidently wrong (founded 1972, listed 1994). → `runs/u0_no_docs.json` | [x] |
| 1 | Tokens, and what Thai costs | [04_parameters.ipynb](https://github.com/anthropics/courses/blob/master/anthropic_api_fundamentals/04_parameters.ipynb) (Tokens section) | `tools/u1_tokens.py`, `tools/u1_recount.py`: the PTT Thai report is about 1M tokens when every page is read as an image (0.96M text only, 1.07M with table markup); pdftotext counted 1.63M and 1.23M because of layout spaces, a menu repeated on every spread and broken marks. Same report, Thai costs about 2.2× the tokens of English → `runs/u1_tokens.json`, `runs/u1_recount.json` | [x] |
| 2 | Messy data | [Unicode in PDF Documents](https://unicodefyi.com/guide/unicode-in-pdf/), [PDF support](https://platform.claude.com/docs/en/build-with-claude/pdf-support), [Vision](https://platform.claude.com/docs/en/build-with-claude/vision) | `tools/u2_messy.py`: 49 Thai SET50 reports, 47 have broken text on at least 10% of their Thai pages (36 by the narrow definition), 0 of 47 English → `runs/u2_messy.json`. `tools/ocr_bench2.py`: six readers on 91 pages, grouped by the state of the embedded text: ok (intact, used as the answer key), fix (damaged, repaired by the rules of `u2_messy.py`), lost (letters missing, so only numbers and consonants can be compared), 30 pages each (12 paragraph pages, 9 number tables, 9 company-name lists) plus 1 A3 org chart; Claude and Akson read every page twice. First reading, by task. Paragraph characters wrong of 77,103 (the 24 ok and fix pages): Akson 2, Opus 4, Haiku 17, typhoon 57, Paxa 213, tesseract 1,483. Table numbers missing of 2,264: Opus 0, Haiku 0, Akson 0, Paxa 2, typhoon 29, tesseract 144. Table rows not intact of 392: Opus 0, Akson 0, Haiku 1, Paxa 5, typhoon 18, tesseract 185. Company names wrong of 368 (ok and fix pages): Akson 2, Opus 5, Haiku 33, Paxa 53, typhoon 88, tesseract 109. Org chart, Thai names wrong of 39: Opus 0, Akson 1, Haiku 4, Paxa 13, tesseract 14, typhoon 39. Seconds per page: tesseract 5.4, Paxa 6.5, Akson 6.6, Haiku 12.0, Opus 19.1, typhoon 86.7. One reading of the 91 pages, per-page times added up: typhoon 2 h 12 min, Opus 29 min, Haiku 18 min, Akson 10 min, Paxa 10 min, tesseract 8 min. typhoon and tesseract ran on a MacBook Pro with an M1 Max and 64 GB of memory; at that speed typhoon needs about 18 days for all 17,900 Thai pages, so with a budget paying per page beats running a reader locally here (both local readers lose every accuracy row to Akson, Opus and Haiku). Baht per page for the four paid APIs: Haiku 0.08, Paxa 0.23, Akson 0.27, Opus 2.49 (typhoon and tesseract run on my own machine and are left out of the price comparison). typhoon here is Typhoon OCR 1.5; Typhoon OCR 2 (2B) was also run once through Ollama on the same MacBook and is in the table file, but its counted errors are unchecked and it is not in the comparison → `corpus-v2/ocr-bench2/TABLE.md`. Every counted error of Opus, Haiku, Paxa and typhoon in both readings (683 reader writings) was compared with a crop of the page by one AI and judged again by an AI from another vendor that did not see the first verdicts; they agree on who is at fault for 676, no person has checked yet. Akson joined a day later: its 8 counted errors on the first reading got the same two checks, which agree on all 8; 7 are real and 1 was the scoring (a raised 3 that Akson wrote as LaTeX `$3^3$`), fixed for every reader with no change to the other five; its second reading repeats the same 7. That check showed the scoring counted 59 things that were not reader errors (20 source misprints the reader spelled correctly, 6 Markdown backslashes, 33 running headers, footers and page numbers); the scoring was fixed and the numbers above come from after the fix → `tools/ocr_bench2_ledger.py`, `corpus-v2/ocr-bench2/ledger.json`, `corpus-v2/ocr-bench2/ledger_verdicts.tsv`, `corpus-v2/ocr-bench2/printed_typos.tsv`. Given the PDF file instead of an image, Haiku copies the file's broken embedded text (9 of the 30 fix pages on the first reading, none from images); on the org chart Opus and Haiku both got 25 of 39 names wrong on the first reading, the same 25 that are broken in the embedded text, then 1 and 3 on the second. Cutting a page image through a text column made Paxa get 5 of 15 company names wrong, 4 of them as other names (15 of 15 right on the whole page). `tools/u2_ghost.py`: in the 33 Thai reports still on disk, 1,210 of 12,110 pages carry embedded words with no ink on the page; of 40 flagged pages opened, 36 are real and 4 are false alarms on pale text → `runs/u2_ghost.json`, `runs/u2_ghost_check.tsv`. `--audit`: 339 of the 4,171 pages the checker calls clean carry a sixth kind of damage → `corpus-v2/ocr-bench2/layer_audit.json`. Round one (`tools/ocr_bench.py`, `tools/u2_names.py`) had no answer key, images that were too small and one read per page; kept for the record in `corpus-v2/ocr-bench/` and `runs/u2_names.json` | [~] |
| 3 | What an eval is | [Introduction to evals](https://academy.claude.com/courses/introduction-to-evals), [Demystifying evals](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) | 30-question set (`sessions/01-test-set/questions.tsv`) + scorer (`lib/score.py`). Random floor: 0.0058 expected, 0.00 recorded → `runs/v1_random.json` | [~] |
| 4 | Embeddings | [Building with the Claude API](https://academy.claude.com/courses/building-with-the-claude-api) — Text embeddings | `v2_vector`: recall@5 0.08 with MiniLM → `runs/v2_vector.json`; bge-m3 also 0.08. `tools/u4_break.py`: the 25 answerable questions point at only 6 pages; counting any page that prints the expected text gives 0.16 / 0.20; recall@50 is 0.60 / 0.80 → `runs/u4_break.json` | [~] |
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
