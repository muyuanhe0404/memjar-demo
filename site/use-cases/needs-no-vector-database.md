# Memory API for AI agents that needs no vector database

> **Status (December 2026):** Memjar is an independent experimental project. It is free while the experiment runs. There is no uptime promise (no SLA), and data may be reset. There is no paid plan.

## The need

An agent that runs for more than one session needs a place to keep what it learns, such as user preferences, decisions and project facts. Many memory setups rely on embeddings and a vector database. That means more infrastructure to run, and search results that are hard to predict or explain. Often you only need to save short notes and find them again by word or by tag.

## How Memjar addresses it

Memjar is a notebook you and your AI share. You write notes in the web app at https://memjar.online/app, and your agent reads and adds to the same notes through MCP or a plain REST API. Each note shows who wrote it: "you", or the name of the key the AI used.

- **No vector database, no embeddings.** Search uses plain keywords and tags. A query matches a note only when every word appears in it (case-insensitive). Results are predictable and easy to explain, and there are no settings to adjust.
- **Small API.** One group of endpoints with four calls: create, list/search, get and delete memories. An agent can learn the whole API from one page.
- **Errors that say how to fix them.** Every error includes an `error.fix` field, so coding agents can correct their own mistakes.
- **MCP built in.** The MCP server at `https://memjar.online/mcp` offers three tools: `remember`, `recall` and `forget`.
- **Agents can request their own key.** An agent calls `POST /v1/agent-signup`, and a human approves the key with one click.

## A short example

Sign up at https://memjar.online/signup (no card needed), then create a key at https://memjar.online/app/keys. Each key is shown only once.

```bash
export MEMJAR_BASE_URL="https://memjar.online"
export MEMJAR_API_KEY="mj_live_..."

# Save a memory
curl -s -X POST "$MEMJAR_BASE_URL/v1/memories" \
  -H "Authorization: Bearer $MEMJAR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"content": "User prefers short answers", "tags": ["preferences"]}'

# Find it again: every word must appear, newest first
curl -s "$MEMJAR_BASE_URL/v1/memories?q=short+answers&tag=preferences&limit=5" \
  -H "Authorization: Bearer $MEMJAR_API_KEY"
```

The search returns `{"data": [...]}`. Each memory looks like this: `{"id": "mem_...", "content": ..., "tags": [...], "agent_id": "default", "created_at": ...}`.

To connect Claude Code instead, run:

```bash
claude mcp add --transport http memjar https://memjar.online/mcp --header "Authorization: Bearer <KEY>"
```

Then ask for Memjar by name, for example: "Remember in Memjar that I prefer short answers." If you don't name it, an assistant with its own built-in memory may use that memory instead.

## Honest limits

- **No vector or semantic search.** Because every query word must appear, a search for "reply length" will not find a note about "short answers." Tags help you group related notes.
- **No automatic memory extraction from chats.** Notes are saved only when you or your agent saves them.
- **Not available yet:** a self-hosted edition, an official SDK package, paid plans, an SLA, a SOC 2 report, email verification and password reset by email.
- **Free limits per account:**
  - 10,000 memories
  - 100,000 API requests per month (resets on the 1st, UTC)
  - 10 API keys
  - 10 requests per second per key
  - `content` up to 8 KB
  - up to 20 tags per memory, each up to 64 characters
- **Experimental.** There is no uptime promise and data may be reset, so don't use Memjar as the only copy of anything important.

Memories are private to the account that owns the key.
