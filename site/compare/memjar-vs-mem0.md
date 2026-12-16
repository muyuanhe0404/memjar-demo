# Memjar vs Mem0

*December 2026*

> **Memjar is an independent experimental project.** It is free while the experiment runs. There is no paid plan and no uptime promise (no SLA), and **your data may be reset**. Don't use it as the only copy of anything you need to keep.

Memjar and Mem0 both give AI agents long-term memory, but they work in very different ways. Mem0 is a managed memory layer, with an open-source version, that [distills conversations into facts and links entities across memories](https://docs.mem0.ai/overview). Memjar is a notebook you and your AI share. You write notes yourself in a web app, and Claude or any other agent can remember and recall them through MCP or a small REST API. Search is plain keyword and tag matching. Memjar does not use embeddings or a vector database.

We built Memjar, so read this page with that in mind. Every claim about Mem0 below links to its source. Where we couldn't verify something about Mem0, we left it out.

## Side by side

| | **Memjar** | **Mem0** |
|---|---|---|
| **What it is** | A shared notebook for you and your AI: web app, MCP server and REST API | A ["fully managed memory layer for your AI apps and agents"](https://docs.mem0.ai/overview), plus an [Apache 2.0 open-source project](https://github.com/mem0ai/mem0) |
| **How memories are created** | Explicitly: you type a note in the web app, or the agent calls `remember` / `POST /v1/memories`. Memjar does not extract memories from chats automatically. | You send messages, and Mem0 [distills them into facts](https://docs.mem0.ai/overview). The open-source version [requires an LLM to function](https://github.com/mem0ai/mem0). |
| **Search** | Keyword search (every word must appear, case-insensitive) plus tag filter, newest first. No vector or semantic search. | Mem0 [runs the vector store and rerankers](https://docs.mem0.ai/overview) for you and [returns the most relevant memories](https://docs.mem0.ai/overview) when you query |
| **Infrastructure you run** | None. It's hosted, and it needs no vector database or LLM key. | Platform: [no infrastructure to run](https://docs.mem0.ai/overview). Open source defaults: [OpenAI `gpt-5-mini`, OpenAI `text-embedding-3-small`, and local Qdrant (or Postgres + pgvector in server mode)](https://docs.mem0.ai/open-source/overview) |
| **Self-hosting** | Not offered | [Open source (Apache 2.0)](https://github.com/mem0ai/mem0). [On-prem deployment](https://mem0.ai/pricing) is listed on the Custom plan. |
| **MCP** | Hosted MCP server at `https://memjar.online/mcp` with three tools: `remember`, `recall`, `forget` | [Official cloud-hosted MCP server](https://github.com/mem0ai/mem0-mcp) (quick install uses `https://mcp.mem0.ai/mcp`) |
| **API surface** | One endpoint family with four memory calls (create, list/search, get, delete). Short enough for an agent to learn from one page. | Richer. For example, the archived Mem0 MCP package exposed [add, search, get, update and delete tools, plus entity management](https://github.com/mem0ai/mem0-mcp) |
| **SDKs** | No official SDK package yet. Use plain HTTP. | [`pip install mem0ai` and `npm install mem0ai`](https://github.com/mem0ai/mem0), plus a [CLI](https://github.com/mem0ai/mem0) |
| **Errors** | Every error includes an `error.fix` field that says how to fix it, so coding agents can correct themselves | Not compared |
| **Agent onboarding** | An agent can request its own API key with `POST /v1/agent-signup`. A human approves it with one click. | Not compared |
| **Human UI** | Web app to write, search, tag, edit and delete notes. Each note shows who wrote it ("you" or the name of the AI's key). | Not compared |
| **Price** | Free while the experiment runs. No paid plans. | [Free plan](https://mem0.ai/pricing): 10,000 adds and 1,000 retrievals/month for the first 30 days, or 50,000 adds and 10,000 retrievals/month with your own LLM key. Usage beyond that is billed, with a monthly cap you set. [Custom plan](https://mem0.ai/pricing) via sales. |
| **Limits** | 10,000 memories, 100,000 API requests/month, 10 keys, 10 requests/second per key, 8 KB per note, 20 tags per note | See [Mem0 pricing](https://mem0.ai/pricing) |
| **Advanced features** | None beyond the above | Listed on the Custom plan: [graph memory, user profiles, memory consolidation, SSO, audit logs](https://mem0.ai/pricing). The Platform also lists [webhooks, multimodal support and custom categories](https://docs.mem0.ai/overview). |
| **SLA / compliance** | No SLA, no SOC 2 report, and data may be reset | [An SLA is listed on the Custom plan](https://mem0.ai/pricing) |
| **Maturity** | Experimental | [70k+ GitHub stars](https://github.com/mem0ai/mem0) |

## Choose Mem0 if…

- **You want memory extracted for you automatically.** Mem0 [turns conversations into facts](https://docs.mem0.ai/overview), so your agent doesn't have to decide what to save. Memjar only stores what you or your agent write explicitly.
- **You need semantic recall.** A question like "what food does the user dislike?" should find "I can't stand cilantro" even when no words match. Mem0 uses [a vector store and rerankers](https://docs.mem0.ai/overview). Memjar's keyword search won't find that match.
- **You need to self-host or deploy on-prem.** Mem0 is [open source under Apache 2.0](https://github.com/mem0ai/mem0), and [on-prem deployment](https://mem0.ai/pricing) is listed on the Custom plan. Memjar has no self-hosted edition.
- **You're shipping to production and need guarantees.** Mem0 lists an [SLA, SSO and audit logs](https://mem0.ai/pricing) on its Custom plan. Memjar is experimental, has no SLA, and its data may be reset.
- **You want official SDKs.** Mem0 ships [Python and Node packages](https://github.com/mem0ai/mem0). Memjar has no SDK package yet.
- **You need graph memory, user profiles or memory consolidation.** Mem0 lists these on its [Custom plan](https://mem0.ai/pricing). Memjar has none of them.

## Choose Memjar if…

- **You don't want to run a vector database, an embedder or an LLM key for memory.** Memjar is plain keyword and tag search on a hosted service, so there is nothing to set up or tune.
- **You want predictable, explainable results.** A note matches if every word in your query appears in it, optionally filtered by tag. When a result shows up, or doesn't, you can see why.
- **You want to write and edit your AI's memory yourself.** The web app at [memjar.online/app](https://memjar.online/app) is a notebook you share with your agents. Each note shows whether you or a specific AI key wrote it.
- **You want an API a coding agent can learn from one page.** There are four memory calls, and every error includes an `error.fix` hint so the agent can correct itself.
- **You want agents to sign themselves up.** An agent calls `POST /v1/agent-signup`, shows you a claim link, and the key works once you click Approve.
- **You're prototyping, experimenting or building a personal assistant,** and a free, experimental service with no SLA (whose data may be reset) is acceptable.

## Try Memjar

**Claude Code:**

```bash
claude mcp add --transport http memjar https://memjar.online/mcp --header "Authorization: Bearer <KEY>"
```

Other MCP apps: add an HTTP MCP server entry with the URL `https://memjar.online/mcp` and the same `Authorization` header. The [Connect page](https://memjar.online/app/connect) creates a key and fills in the command for you.

When you talk to the AI, mention Memjar by name, for example: *"Remember in Memjar that I prefer short answers."* Assistants with their own built-in memory may use that instead if you don't.

**REST API:**

```bash
curl -X POST "$MEMJAR_BASE_URL/v1/memories" \
  -H "Authorization: Bearer $MEMJAR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"content": "User prefers short answers", "tags": ["preferences"]}'

curl "$MEMJAR_BASE_URL/v1/memories?q=short+answers&tag=preferences" \
  -H "Authorization: Bearer $MEMJAR_API_KEY"
```

Sign up at [memjar.online/signup](https://memjar.online/signup) with an email and password. No card is needed.

*Reminder: Memjar is an independent experimental project. It is free while the experiment runs, has no SLA, and data may be reset.*
