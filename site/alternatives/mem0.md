# Mem0 alternatives in 2026

*Last updated: December 2026*

> **Note on Memjar:** Memjar is an independent experimental project. It is free while the experiment runs. It has **no uptime promise (no SLA)**, your **data may be reset**, and there is no paid plan. Don't use it as the only copy of anything you need to keep.

If you're building AI agents with Claude, OpenAI, LangChain or your own loop, you'll need long-term memory at some point. [Mem0](https://github.com/mem0ai/mem0) is the best-known option, but it isn't the right fit for every project. This page covers Mem0 and five alternatives: what each one is good at, how it's priced, and when to pick it. Pricing and features change often, so check each linked source before you decide.

## TL;DR

- **You want LLM-powered memory extraction and semantic search, managed or self-hosted:** stay with **Mem0**.
- **Facts change over time and you need to track that:** look at **Zep**, or **Graphiti** if you want to self-host.
- **You want the whole agent to be stateful, not just a memory store:** try **Letta**.
- **You want memory plus document retrieval and connectors in one hosted API:** try **Supermemory**.
- **You're already on LangGraph and want an open-source library:** use **LangMem**.
- **You want a small, predictable keyword-and-tag notebook that you and your agent share, with no vector database, for experiments:** try **Memjar**. Read the caveats first.

## Mem0

**What it is good at.** Mem0 is a memory layer for AI apps. The open-source library is [Apache 2.0](https://github.com/mem0ai/mem0) and uses an LLM to pull memories out of conversations. By default that's OpenAI's gpt-5-mini, with text-embedding-3-small for embeddings ([source](https://github.com/mem0ai/mem0)). You can self-host it with Docker ([source](https://github.com/mem0ai/mem0)). There's also a hosted MCP server at `https://mcp.mem0.ai/mcp`, which offers semantic search, update, bulk delete and entity tools ([source](https://docs.mem0.ai/platform/mem0-mcp)). The repository has about 62k GitHub stars ([source](https://mem0.ai/pricing)).

**Pricing model.** The platform has a free tier with unlimited end users. The pricing page lists 10,000 adds and 1,000 retrievals per month for the first 30 days with model calls included, or 50,000 adds and 10,000 retrievals per month if you bring your own LLM key. Usage above that is billed per use, up to a monthly cap you set. Graph memory, memory consolidation ("Dream"), SSO, an SLA and on-prem deployment are on a Custom plan ([source](https://mem0.ai/pricing)).

**Source:** https://mem0.ai/pricing

## Zep

**What it is good at.** Zep calls itself an enterprise context layer for AI agents. Its core is a temporal context graph for agent memory ([source](https://www.getzep.com/pricing)). Use it when facts change over time and your agent needs to know what was true when. Enterprise customers get options like deploying in their own VPC, SSO/SCIM, SOC 2 Type II and a HIPAA BAA ([source](https://www.getzep.com/pricing)).

**Pricing model.** Billing is by credits. Each ingested episode costs 1 credit per 350 bytes, and retrieval and storage are free. There's a free tier with 10,000 credits per month. Paid plans are Flex at $125/month (50,000 credits) and Flex Plus at $375/month (200,000 credits), plus a custom Enterprise plan ([source](https://www.getzep.com/pricing)).

**Source:** https://www.getzep.com/pricing

## Graphiti (by Zep)

**What it is good at.** Graphiti is Zep's open-source Python framework for building temporal context graphs. Old facts are marked invalid instead of being deleted, and every fact links back to the episode it came from ([source](https://github.com/getzep/graphiti)). Pick it if you want Zep-style temporal memory on your own infrastructure. You bring the graph database: Neo4j, FalkorDB, Amazon Neptune, or an embedded option ([source](https://github.com/getzep/graphiti)).

**Pricing model.** Free and open source under [Apache-2.0](https://github.com/getzep/graphiti). You pay for your own database, hosting and LLM calls.

**Source:** https://github.com/getzep/graphiti

## Letta

**What it is good at.** Letta was formerly called MemGPT. It's a platform for building stateful agents "with memory that can learn and improve over time" ([source](https://github.com/letta-ai/letta)). It's licensed [Apache-2.0](https://github.com/letta-ai/letta) and can run as a local or self-hosted server ([source](https://github.com/letta-ai/letta)). Choose Letta when you want the agent runtime itself to manage state, rather than adding a memory API to an agent you already have.

**Pricing model.** The hosted product has a Free plan (up to 3 stateful agents, bring your own API keys), Pro at $20/month (includes $20 of model credits and up to 20 agents), Teams Pro at $20/seat/month, and custom Enterprise. Cloud sandbox runtime is billed by the hour ([source](https://docs.letta.com/letta-code/pricing)).

**Source:** https://docs.letta.com/letta-code/pricing

## Supermemory

**What it is good at.** Supermemory builds a memory graph for each user and runs semantic search and graph traversal in one call. It reports a 187 ms median server time, which is its own figure ([source](https://supermemory.ai/pricing)). It also does document retrieval ("SuperRAG") and offers connectors such as Gmail, S3 and a web crawler on higher plans. It runs on its own model, so you don't need your own LLM key ([source](https://supermemory.ai/pricing)). The Scale plan and above add SOC 2, a HIPAA BAA and a self-hosting option ([source](https://supermemory.ai/pricing)).

**Pricing model.** Plans are credit-based: Free ($0, $5 of credits), Pro ($19/month), Max ($100/month), Scale ($399/month) and custom Enterprise. Usage is metered per token, query and operation, e.g. $5 per million tokens of plain-text memory ([source](https://supermemory.ai/pricing)).

**Source:** https://supermemory.ai/pricing

## LangMem

**What it is good at.** LangMem is a LangChain toolkit that helps agents "learn and adapt from their interactions over time." It extracts information from conversations, refines prompts, and runs a background manager that consolidates memories ([source](https://langchain-ai.github.io/langmem/)). Its core API works with any storage system and plugs directly into LangGraph's long-term memory store ([source](https://langchain-ai.github.io/langmem/)). It's the natural choice if your agents already run on LangGraph.

**Pricing model.** Free, open-source library under the [MIT license](https://github.com/langchain-ai/langmem). You pay for your own storage and model calls.

**Source:** https://github.com/langchain-ai/langmem

## Memjar

**What it is.** Memjar is a notebook you and your AI share. You write short notes in the web app (type a line, add tags, search, edit, delete). Claude or any other agent reads and adds to the same notes through an MCP server (tools: `remember`, `recall`, `forget`) or a plain REST API. Each note shows who wrote it: "you", or the name of the key the AI used.

**What it is good at.**
- **No vector database, no embeddings.** Search is plain keyword plus tag: every word in the query must appear (case-insensitive). Results are predictable and easy to explain, and there's nothing to tune.
- **Small API.** One endpoint family and four calls (`POST`, `GET` list, `GET` by id, `DELETE` on `/v1/memories`), so a coding agent can learn it from one page.
- **Errors that explain the fix.** Every error includes an `error.fix` field, so agents can correct themselves.
- **Agents can sign themselves up.** An agent calls `POST /v1/agent-signup` and gets a key plus a `claim_url`. A human approves it with one click.
- **Quick to connect to Claude Code:**
  `claude mcp add --transport http memjar https://memjar.online/mcp --header "Authorization: Bearer <KEY>"`

**Pricing model.** Free while the experiment runs, and there is no paid plan. Per-account limits: 10,000 memories, 100,000 API requests per month, 10 API keys, 10 requests per second per key, content up to 8 KB, and up to 20 tags per memory.

**What it does not do.** Memjar has no vector or semantic search, and it doesn't automatically extract memories from chats. There's no self-hosted edition, no official SDK package yet, no SLA and no SOC 2 report. Email verification and password reset by email aren't available yet. Data may be reset.

**Source:** https://memjar.online/app

## Comparison table

| | Approach | Open source / self-host | Semantic search | Auto-extraction from chats | MCP server | Pricing model |
|---|---|---|---|---|---|---|
| [Mem0](https://mem0.ai/pricing) | LLM-extracted memories + embeddings | Yes, [Apache 2.0](https://github.com/mem0ai/mem0) | Yes ([source](https://docs.mem0.ai/platform/mem0-mcp)) | Yes ([source](https://github.com/mem0ai/mem0)) | Yes, hosted ([source](https://docs.mem0.ai/platform/mem0-mcp)) | Free tier + usage; Custom plan |
| [Zep](https://www.getzep.com/pricing) | Temporal context graph | Enterprise VPC option ([source](https://www.getzep.com/pricing)) | Not covered in sources used | Custom extraction instructions on Flex Plus ([source](https://www.getzep.com/pricing)) | Not covered in sources used | Credits: Free, $125, $375/mo, Enterprise |
| [Graphiti](https://github.com/getzep/graphiti) | Temporal graph framework | Yes, Apache-2.0, self-host only | Not covered in sources used | Builds graph from episodes ([source](https://github.com/getzep/graphiti)) | Not covered in sources used | Free; you pay infrastructure |
| [Letta](https://github.com/letta-ai/letta) | Stateful agent platform | Yes, Apache-2.0 | Not covered in sources used | Not covered in sources used | Not covered in sources used | Free, $20/mo Pro, per-seat Teams |
| [Supermemory](https://supermemory.ai/pricing) | Memory graph + RAG + connectors | Self-host on Scale and above | Yes ([source](https://supermemory.ai/pricing)) | Not covered in sources used | Not covered in sources used | Credits: Free, $19, $100, $399/mo |
| [LangMem](https://github.com/langchain-ai/langmem) | Library for LangGraph agents | Yes, MIT | Depends on your store | Yes ([source](https://langchain-ai.github.io/langmem/)) | Not covered in sources used | Free; you pay storage + LLM |
| Memjar | Shared notebook, keyword + tags | No | No | No | Yes (`remember`, `recall`, `forget`) | Free experiment, no paid plan, no SLA |

"Not covered in sources used" means the page we cited didn't confirm the feature either way. It doesn't mean the product lacks it.

## When another option is the better choice

Memjar is narrow on purpose. In many cases, something else on this list will serve you better:

- **You need production reliability, an SLA or compliance documents.** Memjar has none of these and its data may be reset. Mem0's Custom plan lists an SLA ([source](https://mem0.ai/pricing)). Zep Enterprise lists SOC 2 Type II and a HIPAA BAA ([source](https://www.getzep.com/pricing)), and so does Supermemory's Scale plan ([source](https://supermemory.ai/pricing)).
- **You need fuzzy or semantic recall** ("what does the user like to eat?" should find "loves ramen"). Memjar only matches exact keywords. Mem0 or Supermemory are better fits.
- **You want memories pulled out of conversations automatically.** Memjar only stores what you or your agent explicitly write. Use Mem0 or LangMem.
- **You need to self-host.** Memjar has no self-hosted edition. Mem0, Graphiti, Letta and LangMem are all open source.
- **Facts change over time and history matters.** Zep or Graphiti are built for that.

**Memjar fits** when you want a free, transparent memory you can inspect by hand: a shared notebook where you can see, edit and delete exactly what your agent remembered, find notes by plain keywords and tags, and get set up in one MCP command or one page of REST docs. It suits prototypes, personal assistants and experiments where predictability matters more than recall quality, and where losing the data in a reset would be acceptable.

## Try Memjar

1. Sign up at https://memjar.online/signup (email and password, no card).
2. Go to https://memjar.online/app/connect. It creates a key and fills in the MCP command for you.
3. Tell your AI to use it by name, e.g. *"Remember in Memjar that I prefer short answers"*, then later *"Check my Memjar: how do I like my answers?"* Assistants with their own built-in memory may use that instead unless you name Memjar.

*Memjar is an independent experimental project: free while the experiment runs, no SLA, and data may be reset.*
