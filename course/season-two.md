<!-- Generated from docs/learning-path.md by tools/split_export.py. Do not edit here: edit the live doc, re-export it, and re-run the script. -->

# Production agents: a season two option

The eight-stage "AI agent engineer roadmap" post covers production agent engineering, which the twelve stages touch only in part. Half of it is ground you hold or will hold by 3 January. The other half is four new builds, about 40 hours on my estimate.

| Roadmap stage | Its build | Already covered | New for you |
| --- | --- | --- | --- |
| 1 · State machines | An agent that loops, branches and pauses | Nothing in this path | Checkpoints, and recovery after a crash |
| 2 · Tools and MCP | An MCP server for Postgres with auth and no SDK | Your strength, and the server in Stage 10 | Auth, and the [July 2026 revision](https://blog.modelcontextprotocol.io/posts/2026-07-28/), which retired the handshake and sessions |
| 3 · Memory | Three layers that forget what does not matter | Course week 4 and Stage 3 | A measured rule for what to evict |
| 4 · Multi-agent handoffs | Three agents that pass typed objects | Structured output in course week 4 | One typed handoff. [A2A](https://www.linuxfoundation.org/press/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year) is for agents in separate organisations |
| 5 · Human approval | Pause before a risky action, ask, resume days later | The audit table in Stage 11 | A pause that survives a restart |
| 6 · Sandboxing and security | Agent-written code with no internet and hard limits | The ten attack tests in Stage 11 | Isolation of the code an agent runs |
| 7 · Self-correction and evals | Replay 100 runs on every pull request | Course week 2, at 40 runs | Only the scale |
| 8 · Cost, fallbacks and tracing | A gateway that routes, falls back and logs | Routing and caching in course week 4, traces in Stage 10 | Fallbacks, and traces in a standard format |

The post was saved from social media on 6 December 2026, with no author recorded. Its last rule, a public teardown of every build, is what the Sunday deep dive already does.

**Season two in four weeks**

The rules of the first course apply: build each tool from scratch, measure it, then compare it with one library.

| Week | From zero | To hero | Measured by |
| --- | --- | --- | --- |
| 1 | What happens to a run when its process dies | A run that resumes at the right step after a kill, with no side effect repeated | Kill it at 20 random points and count clean finishes |
| 2 | What an approval has to remember | A flow that stops before a risky action, asks on Telegram and resumes days later | Restart between the ask and the answer, and keep one audit row per decision |
| 3 | Why a container is not a wall | Agent-written code that runs with no network and hard limits | Ten escape and abuse tests, all blocked |
| 4 | What a trace is | A gateway that routes, falls back when a provider fails and traces every step | Failover time, share of steps traced and cost per task |

- **Week 1:** a step runner that checkpoints to Postgres. Compare it with [LangGraph.js](https://docs.langchain.com/oss/javascript/langgraph/durable-execution) and a Postgres checkpointer, or with Temporal through its free [Temporal 101 in TypeScript](https://learn.temporal.io/courses/temporal_101/typescript/) course.
- **Week 2:** an approvals table and a webhook from Telegram. Compare it with LangGraph's [`interrupt()`](https://docs.langchain.com/oss/javascript/langgraph/interrupts), which re-runs the node from its start on resume.
- **Week 3:** Docker with the network off and limits set. Compare it with an [E2B](https://e2b.dev) sandbox, which runs each session in its own microVM.
- **Week 4:** a small gateway in TypeScript. Send its spans to [Langfuse](https://langfuse.com/integrations/native/opentelemetry), named by the [OpenTelemetry GenAI conventions](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-agent-spans.md), which are still marked Development.

**Where the post needs correcting**

- **Evaluation comes first, not seventh.** Every other build needs a score to show it worked.
- **Durability matters more than the state machine.** Anthropic's [guidance](https://www.anthropic.com/engineering/building-effective-agents) is to add complexity only when needed. A plain loop is fine once a crash cannot lose its progress.
- **A checkpoint is not a restart.** LangGraph's persistence docs list fault tolerance as a use of checkpointers. [Temporal](https://temporal.io/blog/temporal-langgraph-plugin-durable-execution), which sells the alternative, argues that something must still notice the crash and restart the run.
- **Docker is the weakest of the post's three sandbox options.** A container shares the host's kernel, and a microVM has its own, as [Vercel's Firecracker explainer](https://vercel.com/i/what-is-firecracker) sets out.
- **Free courses already teach it.** The post says nobody does. LangChain Academy's [Introduction to LangGraph](https://academy.langchain.com/courses/intro-to-langgraph) is free, and so is Temporal 101.

Put this track on the season two vote beside the stages of the full path. Choose the company data group instead if a data team role is live.
