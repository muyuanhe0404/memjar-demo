# Memjar API reference

> **Status: experimental.** Memjar is an independent experimental project. It is free while the experiment runs, and there is no paid plan. There is no uptime promise (no SLA), and **your data may be reset**. Don't use Memjar as the only copy of anything you need to keep.

Memjar is a memory API for AI agents. It's a notebook you and your AI share. You write notes in the web app, and your agents add notes and look them up through this REST API or through the MCP server at `https://memjar.online/mcp`. Search uses plain keywords and tags. There are no embeddings and no vector database, so you get the same results every time and there are no settings to tune.

This page covers the whole API.

- [Basics](#basics)
- [Endpoints](#endpoints)
  - [`POST /v1/memories`](#post-v1memories): save a memory
  - [`GET /v1/memories`](#get-v1memories): list or search memories
  - [`GET /v1/memories/{id}`](#get-v1memoriesid): fetch one memory
  - [`DELETE /v1/memories/{id}`](#delete-v1memoriesid): delete a memory
  - [`POST /v1/agent-signup`](#post-v1agent-signup): an agent requests its own key
  - [`GET /v1/health`](#get-v1health): health check
- [The memory object](#the-memory-object)
- [Errors](#errors)
- [Limits](#limits)

---

## Basics

### Base URL

```
https://memjar.online
```

In code, read the base URL from the `MEMJAR_BASE_URL` environment variable instead of hard-coding it. The examples on this page do the same:

```bash
export MEMJAR_BASE_URL="https://memjar.online"
export MEMJAR_API_KEY="mj_live_..."
```

### Authentication

Every endpoint needs a bearer token, except `POST /v1/agent-signup` and `GET /v1/health`:

```
Authorization: Bearer <MEMJAR_API_KEY>
```

API keys look like `mj_live_...`. You can get one in two ways:

- **As a person:** sign up at https://memjar.online/signup (email and password, no card needed). Then create a key at https://memjar.online/app/keys. Each key is shown only once, so copy it straight away.
- **As an agent:** call [`POST /v1/agent-signup`](#post-v1agent-signup). A person approves the key with one click.

### Privacy

Only the account that owns the key can see its memories.

### Request and response format

Request bodies and responses are JSON. Send `Content-Type: application/json` with every `POST` that has a body.

---

## Endpoints

### `POST /v1/memories`

Saves a new memory.

**Body parameters**

| Name | Type | Required | Description |
|---|---|---|---|
| `content` | string | yes | The text of the memory. Up to 8 KB. |
| `tags` | array of strings | no | Labels for filtering. Up to 20 tags, each up to 64 characters. |
| `agent_id` | string | no | Which agent the memory belongs to. Defaults to `"default"`. |

**Example request**

```bash
curl -X POST "$MEMJAR_BASE_URL/v1/memories" \
  -H "Authorization: Bearer $MEMJAR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "content": "User prefers short answers with code first.",
    "tags": ["preferences", "style"],
    "agent_id": "support-bot"
  }'
```

**Example response: `201 Created`**

```json
{
  "id": "mem_8f3k2q",
  "content": "User prefers short answers with code first.",
  "tags": ["preferences", "style"],
  "agent_id": "support-bot",
  "created_at": "2026-12-08T10:15:30Z"
}
```

---

### `GET /v1/memories`

Lists memories, newest first. You can narrow the results with a keyword search, a tag, an agent, or a combination of these.

**Query parameters**

| Name | Type | Required | Description |
|---|---|---|---|
| `q` | string | no | Keyword search. Every word must appear in the memory. Case doesn't matter. |
| `tag` | string | no | Returns only memories that have this tag. |
| `agent_id` | string | no | Returns only memories saved under this `agent_id`. |
| `limit` | integer | no | Maximum number of results, from 1 to 100. Defaults to `20`. |

If you don't pass any filters, you get the newest memories.

**Example request**

```bash
curl -G "$MEMJAR_BASE_URL/v1/memories" \
  -H "Authorization: Bearer $MEMJAR_API_KEY" \
  --data-urlencode "q=short answers" \
  --data-urlencode "tag=preferences" \
  --data-urlencode "limit=5"
```

**Example response: `200 OK`**

```json
{
  "data": [
    {
      "id": "mem_8f3k2q",
      "content": "User prefers short answers with code first.",
      "tags": ["preferences", "style"],
      "agent_id": "support-bot",
      "created_at": "2026-12-08T10:15:30Z"
    }
  ]
}
```

If nothing matches, `data` is an empty array.

---

### `GET /v1/memories/{id}`

Returns one memory by its ID.

**Path parameters**

| Name | Type | Required | Description |
|---|---|---|---|
| `id` | string | yes | The memory ID, for example `mem_8f3k2q`. |

**Example request**

```bash
curl "$MEMJAR_BASE_URL/v1/memories/mem_8f3k2q" \
  -H "Authorization: Bearer $MEMJAR_API_KEY"
```

**Example response: `200 OK`**

```json
{
  "id": "mem_8f3k2q",
  "content": "User prefers short answers with code first.",
  "tags": ["preferences", "style"],
  "agent_id": "support-bot",
  "created_at": "2026-12-08T10:15:30Z"
}
```

If the memory doesn't exist, or your account doesn't own it, you get `404` with error type `not_found`.

---

### `DELETE /v1/memories/{id}`

Deletes one memory.

**Path parameters**

| Name | Type | Required | Description |
|---|---|---|---|
| `id` | string | yes | The ID of the memory to delete. |

**Example request**

```bash
curl -X DELETE "$MEMJAR_BASE_URL/v1/memories/mem_8f3k2q" \
  -H "Authorization: Bearer $MEMJAR_API_KEY"
```

**Example response: `200 OK`**

```json
{
  "id": "mem_8f3k2q",
  "deleted": true
}
```

If the memory doesn't exist, you get `404` with error type `not_found`.

---

### `POST /v1/agent-signup`

Lets an agent request its own API key, so the person doesn't have to paste one in. This endpoint needs no authentication. The new key stays `pending` until a person approves it.

**Body parameters**

| Name | Type | Required | Description |
|---|---|---|---|
| `name` | string | yes | A name for the agent and its key, for example `"my-agent"`. Notes saved with this key show this name as the author in the web app. |

**Example request**

```bash
curl -X POST "$MEMJAR_BASE_URL/v1/agent-signup" \
  -H "Content-Type: application/json" \
  -d '{"name": "my-agent"}'
```

**Example response: `201 Created`**

```json
{
  "api_key": "mj_live_...",
  "status": "pending",
  "claim_url": "https://memjar.online/claim#...",
  "expires_at": "2026-12-09T10:15:30Z"
}
```

**What happens next**

1. The agent shows the `claim_url` to its person.
2. The person opens the link, signs in to Memjar and clicks **Approve**.
3. The key starts working.

Until the key is approved, every call made with it returns `403` with error type `pending_claim`. Keys that aren't approved expire after 24 hours. Each IP address can make up to 5 agent sign-ups per hour.

---

### `GET /v1/health`

Checks that the API is reachable. This endpoint needs no authentication.

**Parameters**

None.

**Example request**

```bash
curl "$MEMJAR_BASE_URL/v1/health"
```

**Example response: `200 OK`**

```json
{"ok": true}
```

---

## The memory object

| Field | Type | Description |
|---|---|---|
| `id` | string | Unique ID that starts with `mem_`. |
| `content` | string | The text of the memory. |
| `tags` | array of strings | The memory's tags. The array may be empty. |
| `agent_id` | string | The agent the memory was saved under. Defaults to `"default"`. |
| `created_at` | string | When the memory was created, as an ISO-8601 timestamp in UTC. |

---

## Errors

All errors have the same shape:

```json
{
  "error": {
    "type": "invalid_request",
    "message": "What went wrong.",
    "fix": "What to change so the next call works."
  }
}
```

Every error includes a `fix` field that says how to correct the problem. Coding agents can read `error.fix` and correct the call on their own. Use the `fix` text from the actual response. The table below summarizes what each error type usually means you should do.

| Type | HTTP status | Meaning | Fix |
|---|---|---|---|
| `unauthorized` | 401 | The API key is missing, malformed, revoked or unknown. | Send `Authorization: Bearer <MEMJAR_API_KEY>` with a valid `mj_live_...` key. You can create a new key at https://memjar.online/app/keys or request one with `POST /v1/agent-signup`. |
| `pending_claim` | 403 | The key came from agent sign-up and no one has approved it yet. | Show the `claim_url` to the person and ask them to sign in and click **Approve**. Keys that aren't approved expire after 24 hours. After that, sign up again. |
| `invalid_request` | 400 | The request body or a parameter is wrong. For example, `content` is missing, `content` is over 8 KB, there are more than 20 tags, a tag is longer than 64 characters, or `limit` is outside 1–100. | Correct the field named in `message` and send the request again. |
| `not_found` | 404 | No memory with that ID exists in your account. | Check the ID, for example by finding the memory with `GET /v1/memories`. |
| `rate_limited` | 429 | You sent more than 10 requests per second with this key, or more than 5 agent sign-ups per hour from one IP address. | Wait a moment, then try again more slowly. |
| `quota_exceeded` | 429 | Your account hit a free-tier limit: 10,000 memories, 100,000 API requests per month, or 10 API keys. | Delete memories you no longer need, revoke keys you don't use, or wait until the monthly request count resets on the 1st (UTC). |
| `capacity` | 503 | Memjar is temporarily over capacity. | Try again later. Memjar is experimental and has no SLA. |

---

## Limits

All accounts are free while the experiment runs. These limits apply to each account:

| Limit | Value |
|---|---|
| Stored memories | 10,000 |
| API requests | 100,000 per month (resets on the 1st, UTC) |
| API keys | 10 |
| Request rate | 10 requests per second per key |
| `content` size | Up to 8 KB |
| Tags per memory | Up to 20 |
| Tag length | Up to 64 characters |
| `limit` on `GET /v1/memories` | 1–100 (default 20) |
| Agent sign-ups | 5 per hour per IP |
| Unapproved agent keys | Expire after 24 hours |

**Reminder:** Memjar is experimental. It has no SLA, no paid plan, and your data may be reset.
