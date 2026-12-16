# Memjar FAQ

> **Status (December 2026):** Memjar is an independent experimental project. It is free while the experiment runs, there is no paid plan, there is no uptime promise (no SLA), and data may be reset.

## How much does Memjar cost?

Memjar is free while the experiment runs. There is no paid plan, and signing up at https://memjar.online/signup only needs an email and password, with no card.

## What are the limits?

Each free account can store 10,000 memories, make 100,000 API requests per month (the count resets on the 1st, UTC) and have 10 API keys. Each key can make up to 10 requests per second. A memory's `content` can be up to 8 KB, with up to 20 tags of up to 64 characters each.

## Is Memjar reliable enough for production?

Memjar is experimental. It has no SLA and no uptime promise, and data may be reset, so don't use it as the only copy of anything important.

## How does search work?

Search uses keywords and tags, not embeddings. When you call `GET /v1/memories` with `q`, every word must appear in the note, and matching ignores case. You can also filter by `tag` and `agent_id`. Results come back newest first, up to `limit` (1–100, default 20). In MCP, `recall` with an empty query returns the newest memories.

## How does this compare to vector-database memory?

Memjar doesn't need a vector database and doesn't do vector or semantic search. You get plain keyword and tag matching instead. The results are predictable, you can always see why a note matched, and there's nothing to tune. The trade-off is that a query only finds notes containing those words, not notes with a similar meaning.

## Does Memjar automatically pull memories out of conversations?

No. Memjar doesn't extract memories from chats. A note is saved only when you write it in the web app or your agent calls `remember` (MCP) or `POST /v1/memories` (REST).

## How do I delete data?

You can delete any note in the web app at https://memjar.online/app. An agent can delete one with the MCP tool `forget(id)` or with `DELETE /v1/memories/{id}`, which returns `{"id": ..., "deleted": true}`. You can revoke API keys at https://memjar.online/app/keys.

## Can I self-host Memjar?

No. There is no self-hosted edition. Memjar runs only as the hosted service at https://memjar.online.

## How is my data secured?

Memories are private to the account that owns the key. Every request needs the header `Authorization: Bearer <MEMJAR_API_KEY>`, and each key is shown only once when you create it. Memjar has no SOC 2 report, and it doesn't yet have email verification or password reset by email.

## How do I connect my agent?

For Claude Code, run `claude mcp add --transport http memjar https://memjar.online/mcp --header "Authorization: Bearer <KEY>"`. You can also use the REST API at `https://memjar.online` (read it from `MEMJAR_BASE_URL` in code). There's no official SDK package yet. An agent can request its own key with `POST /v1/agent-signup`, and the key starts working once a person opens the `claim_url` and clicks Approve.
