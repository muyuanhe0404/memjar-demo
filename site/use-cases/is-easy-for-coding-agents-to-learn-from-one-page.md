# Memory API for AI agents that is easy for coding agents to learn from one page

> **Experimental project:** Memjar is an independent experiment. It is free while the experiment runs. There is no paid plan and no uptime promise (no SLA), and data may be reset.

## The need

When you build an AI agent, your coding agent often writes much of the integration code. Large SDKs, several endpoint families and tuning settings make this harder. The agent has to read many pages, guess at defaults and work out errors that don't explain themselves. For long-term memory, you want an API small enough that an agent can read it once and use it correctly.

## How Memjar addresses it

Memjar is a notebook you and your AI share. You write notes in the web app, and Claude or any other agent can remember and recall them through MCP or a simple REST API.

- **One endpoint family, four calls.** You create a memory with `POST /v1/memories`, list or search with `GET /v1/memories`, fetch one with `GET /v1/memories/{id}` and remove one with `DELETE /v1/memories/{id}`. An agent can learn the whole API from one page.
- **Predictable search.** Search uses plain keywords and tags, with no embeddings. With `q`, every word must appear (case-insensitive). Results come newest first, so you can explain them, and there's nothing to tune.
- **Errors that say how to fix them.** Every error looks like `{"error": {"type", "message", "fix"}}`. The `fix` field lets coding agents correct themselves.
- **Agents can request their own key.** Calling `POST /v1/agent-signup` returns a pending key and a `claim_url`. A human approves it with one click.
- **MCP for assistants.** The MCP server at `https://memjar.online/mcp` offers three tools: `remember`, `recall` and `forget`.

## A short runnable example

Get a key at https://memjar.online/app/keys, then run:

```bash
export MEMJAR_BASE_URL="https://memjar.online"
export MEMJAR_API_KEY="mj_live_..."

# Save a memory
curl -s -X POST "$MEMJAR_BASE_URL/v1/memories" \
  -H "Authorization: Bearer $MEMJAR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"content": "User prefers short answers", "tags": ["preferences"]}'

# Recall it (every word in q must appear)
curl -s "$MEMJAR_BASE_URL/v1/memories?q=short+answers&tag=preferences&limit=5" \
  -H "Authorization: Bearer $MEMJAR_API_KEY"
```

To use it from Claude Code over MCP instead:

```bash
claude mcp add --transport http memjar https://memjar.online/mcp --header "Authorization: Bearer <KEY>"
```

Mention Memjar by name when you ask the assistant to remember or recall something, for example "Remember in Memjar that I prefer short answers". Otherwise, an assistant with its own built-in memory may use that instead.

## Honest limits

- **No vector or semantic search.** A query only matches notes that contain its words.
- **No automatic memory extraction from chats.** The agent or a human decides what to save.
- **No self-hosted edition and no official SDK package yet.** You call the REST API or use MCP.
- **No SLA, no SOC 2 report and no paid plans.** Data may be reset during the experiment.
- **No email verification or password reset by email yet.**
- **Free limits per account:**
  - 10,000 memories
  - 100,000 API requests per month (resets on the 1st, UTC)
  - 10 API keys
  - 10 requests per second per key
  - `content` up to 8 KB
  - up to 20 tags per memory, each up to 64 characters

Memories are private to the account that owns the key.
