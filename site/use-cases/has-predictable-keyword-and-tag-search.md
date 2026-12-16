# Memory API for AI agents that has predictable keyword and tag search

> **Status:** Memjar is an independent experimental project. It is free while the experiment runs. There is no uptime promise (no SLA), and data may be reset. There is no paid plan.

## The need

When an agent stores something in long-term memory, you want to know what it will get back later. Embedding-based search can return close-but-wrong matches, can miss exact terms, and has settings to tune. When a recall goes wrong, it is hard to explain why. If you're building agents with Claude, OpenAI, LangChain or your own loop, you may just want memory that works the way you expect.

## How Memjar handles it

Memjar is a notebook you and your AI share. Its search uses plain keywords and tags, with no embeddings:

- **Keyword search:** `GET /v1/memories?q=...` returns memories that contain every word in the query. Matching ignores case.
- **Tag filter:** add up to 20 tags to each memory, then filter with `tag=...`.
- **Stable ordering:** results come newest first, with a `limit` from 1 to 100 (default 20).
- **Nothing to tune:** you don't run a vector database, pick an embedding model or set a similarity threshold. You can always tell why a memory matched.

The same rules apply over MCP. `recall(query?, tag?, limit?)` requires every word to appear, and an empty query returns the newest memories. Notes written by people in the web app at https://memjar.online/app are searched the same way.

## Short example

Get a key at https://memjar.online/app/keys, then run:

```bash
export MEMJAR_BASE_URL="https://memjar.online"
export MEMJAR_API_KEY="mj_live_..."

# Store a memory with tags
curl -s -X POST "$MEMJAR_BASE_URL/v1/memories" \
  -H "Authorization: Bearer $MEMJAR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"content": "User prefers short answers in British English", "tags": ["preferences"]}'

# Recall: every word must appear, filtered by tag
curl -s "$MEMJAR_BASE_URL/v1/memories?q=short+answers&tag=preferences&limit=5" \
  -H "Authorization: Bearer $MEMJAR_API_KEY"
```

The response is `{"data": [...]}`. Each memory object has `id`, `content`, `tags`, `agent_id` and `created_at`. If a call fails, the error includes an `error.fix` field that says how to correct it, so a coding agent can fix its own mistakes.

To use Memjar from Claude Code over MCP:

```bash
claude mcp add --transport http memjar https://memjar.online/mcp --header "Authorization: Bearer <KEY>"
```

## Honest limits

Predictable search means some things are left out on purpose, and some features aren't built yet:

- **No vector or semantic search.** A query for "brief replies" will not find a note that says "short answers." Agents need to search with the words that were stored, or use tags.
- **No automatic memory extraction from chats.** The agent or the person decides what to store.
- **No self-hosted edition, no official SDK package yet, no SOC 2 report.**
- **Free limits per account:** 10,000 memories, 100,000 API requests per month (resets on the 1st, UTC), 10 API keys and 10 requests per second per key. `content` can be up to 8 KB. Each memory can have up to 20 tags of up to 64 characters each.
- **Experimental:** no SLA, and data may be reset.

If you need exact, explainable recall and can work within these limits, you can learn the whole API from one page.
