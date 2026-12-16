# agents.md — Using Memjar from a coding agent

> **Status (December 2026):** Memjar is an independent experimental project. It is free while the experiment runs. There is no uptime promise (no SLA), and **data may be reset**. There is no paid plan. Don't use Memjar as the only copy of anything important.

Memjar is a notes store that a human and AI agents share. Humans write notes in the web app at `https://memjar.online/app`. Agents read and write the same notes through MCP or a REST API. This file covers the REST API, with a short section on MCP.

---

## 1. When to use it

Use Memjar when:

- The agent needs memory that lasts across sessions or runs: user preferences, project facts, decisions, earlier results.
- You want predictable retrieval. Search is plain keyword and tag matching. Memjar has no embeddings and nothing to tune.
- A human should be able to read, edit or delete what the agent stored. They can do this in the web app.

Don't use it for:

- Semantic or similarity search. Memjar has no vector or semantic search. A query matches only if every word appears in the note.
- Automatic extraction of memories from chat transcripts. Memjar doesn't do this, so you must call `POST /v1/memories` explicitly.
- Large payloads. `content` is limited to 8 KB.
- Data that must not be lost. Data may be reset (see Status).

Search tips that follow from how matching works:

- Store notes as short, self-contained sentences that use words you'll search for later.
- Add tags for categories you'll filter on, such as `preferences` or `project:foo`. Filtering by tag is exact and reliable.
- Keep queries short (1–3 distinctive words). Every word must appear, so extra words reduce the number of results.

---

## 2. Configuration (environment variables)

| Variable | Required | Value |
|---|---|---|
| `MEMJAR_BASE_URL` | yes | `https://memjar.online` |
| `MEMJAR_API_KEY` | yes | A key that starts with `mj_live_` |

Always read both values from the environment. Never hard-code the key, and never print it or write it to logs.

```bash
export MEMJAR_BASE_URL="https://memjar.online"
export MEMJAR_API_KEY="mj_live_..."
```

There's no official SDK package yet. Use HTTP directly, for example with curl or Python `requests`.

---

## 3. Authentication

Send this header on every request except `GET /v1/health` and `POST /v1/agent-signup`:

```
Authorization: Bearer <MEMJAR_API_KEY>
```

Memories are private to the account that owns the key.

### 3.1 If a human gives you a key

The human signs up at `https://memjar.online/signup` (email and password, no card). They then create a key at `https://memjar.online/app/keys`. The key is shown only once, so ask them to set it as `MEMJAR_API_KEY`.

### 3.2 If you have no key, request one yourself

`POST /v1/agent-signup` needs no auth.

```bash
curl -sS -X POST "$MEMJAR_BASE_URL/v1/agent-signup" \
  -H "Content-Type: application/json" \
  -d '{"name": "my-agent"}'
```

```python
import os, requests

BASE = os.environ["MEMJAR_BASE_URL"]
r = requests.post(f"{BASE}/v1/agent-signup", json={"name": "my-agent"}, timeout=10)
r.raise_for_status()
signup = r.json()
# signup["api_key"], signup["status"] == "pending", signup["claim_url"], signup["expires_at"]
```

Response `201`:

```json
{
  "api_key": "mj_live_...",
  "status": "pending",
  "claim_url": "https://memjar.online/claim#...",
  "expires_at": "..."
}
```

Steps after you get the response:

1. Store `api_key` securely, for example as `MEMJAR_API_KEY`.
2. **Show `claim_url` to the human.** Ask them to open it, sign in and click **Approve**.
3. Until they approve, every call with this key returns `403` with type `pending_claim`. Don't retry in a loop. Wait until the human confirms they approved.
4. A key that isn't approved within 24 hours expires. If that happens, sign up again.
5. Agent sign-ups are limited to 5 per hour per IP. Don't call this endpoint repeatedly.

---

## 4. Calls

All request and response bodies are JSON. In the Python examples below, `requests` is imported and `BASE`/`H` are defined as follows:

```python
import os, requests

BASE = os.environ["MEMJAR_BASE_URL"]
H = {"Authorization": f"Bearer {os.environ['MEMJAR_API_KEY']}"}
```

### Memory object

```json
{
  "id": "mem_...",
  "content": "string",
  "tags": ["string"],
  "agent_id": "string",
  "created_at": "ISO-8601 UTC timestamp"
}
```

### 4.1 Create a memory: `POST /v1/memories`

Body fields:

- `content`: string, **required**, up to 8 KB.
- `tags`: array of strings, optional, up to 20 tags of up to 64 characters each.
- `agent_id`: string, optional, default `"default"`.

The response is `201` with the memory object.

```bash
curl -sS -X POST "$MEMJAR_BASE_URL/v1/memories" \
  -H "Authorization: Bearer $MEMJAR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"content": "User prefers short answers.", "tags": ["preferences"], "agent_id": "my-agent"}'
```

```python
r = requests.post(
    f"{BASE}/v1/memories",
    headers=H,
    json={"content": "User prefers short answers.", "tags": ["preferences"], "agent_id": "my-agent"},
    timeout=10,
)
r.raise_for_status()
memory = r.json()  # memory["id"] == "mem_..."
```

### 4.2 Search or list memories: `GET /v1/memories`

Query parameters (all optional):

- `q`: every word must appear in the note. Matching is case-insensitive.
- `tag`: an exact tag to filter on.
- `agent_id`: return only memories written under this `agent_id`.
- `limit`: 1–100, default 20.

The response is `200 {"data": [memory, ...]}`, newest first. Without `q`, you get the newest memories.

```bash
curl -sS -G "$MEMJAR_BASE_URL/v1/memories" \
  -H "Authorization: Bearer $MEMJAR_API_KEY" \
  --data-urlencode "q=short answers" \
  --data-urlencode "tag=preferences" \
  --data-urlencode "limit=10"
```

```python
r = requests.get(
    f"{BASE}/v1/memories",
    headers=H,
    params={"q": "short answers", "tag": "preferences", "limit": 10},
    timeout=10,
)
r.raise_for_status()
memories = r.json()["data"]
```

If you get no results, drop words from `q` or search by `tag` only. You can also omit `q` to get the newest memories.

### 4.3 Get one memory: `GET /v1/memories/{id}`

The response is `200` with the memory object, or `404` if it doesn't exist.

```bash
curl -sS "$MEMJAR_BASE_URL/v1/memories/mem_123" \
  -H "Authorization: Bearer $MEMJAR_API_KEY"
```

```python
r = requests.get(f"{BASE}/v1/memories/mem_123", headers=H, timeout=10)
if r.status_code == 404:
    memory = None
else:
    r.raise_for_status()
    memory = r.json()
```

### 4.4 Delete a memory: `DELETE /v1/memories/{id}`

The response is `200 {"id": "...", "deleted": true}`, or `404` if it doesn't exist.

```bash
curl -sS -X DELETE "$MEMJAR_BASE_URL/v1/memories/mem_123" \
  -H "Authorization: Bearer $MEMJAR_API_KEY"
```

```python
r = requests.delete(f"{BASE}/v1/memories/mem_123", headers=H, timeout=10)
if r.status_code != 404:
    r.raise_for_status()
```

The API has no update call. To change a memory, delete it and create a new one.

### 4.5 Health check: `GET /v1/health`

No auth is needed. The response is `{"ok": true}`.

```bash
curl -sS "$MEMJAR_BASE_URL/v1/health"
```

```python
ok = requests.get(f"{BASE}/v1/health", timeout=5).json().get("ok") is True
```

### 4.6 Agent sign-up: `POST /v1/agent-signup`

See section 3.2.

### 4.7 MCP (alternative to REST)

- Server: `https://memjar.online/mcp` (HTTP transport). Use the same `Authorization: Bearer <KEY>` header.
- To add it to Claude Code:

  ```bash
  claude mcp add --transport http memjar https://memjar.online/mcp --header "Authorization: Bearer <KEY>"
  ```

- Tools:
  - `remember(content, tags?)`
  - `recall(query?, tag?, limit?)`: every word must appear; an empty query returns the newest memories.
  - `forget(id)`
- If the assistant also has built-in memory, it may use that instead. To make sure it uses Memjar, refer to it by name, for example "Remember in Memjar that ..." or "Check my Memjar: ...".

---

## 5. Errors

Every error response has this format:

```json
{
  "error": {
    "type": "string",
    "message": "string",
    "fix": "string"
  }
}
```

**Always read `error.fix`.** It says how to correct the request. Branch on `error.type`, not on `message`.

```python
def memjar_error(r):
    try:
        e = r.json()["error"]
        return e["type"], e["message"], e["fix"]
    except Exception:
        return None, r.text, None
```

| HTTP | `type` | Cause | Recovery |
|---|---|---|---|
| 400 | `invalid_request` | The body or parameters are invalid. For example, `content` is missing, `content` is over 8 KB, there are more than 20 tags, a tag is over 64 characters, or `limit` is outside 1–100. | Apply `error.fix`, correct the request and retry once. Don't retry the request unchanged. |
| 401 | `unauthorized` | The key is missing, malformed, wrong or revoked. | Check that the `Authorization: Bearer <key>` header is present and that `MEMJAR_API_KEY` is set. If the key was revoked, get a new one (section 3). Don't retry with the same key. |
| 403 | `pending_claim` | The key came from agent sign-up and hasn't been approved yet. | Show the human the `claim_url` and ask them to approve it. Wait for their confirmation before retrying. After 24 hours the key expires; sign up again. |
| 404 | `not_found` | No memory with this `id`, or it was already deleted. | Treat as absent. For a delete, the memory is already gone, so continue. Don't retry. |
| 429 | `rate_limited` | Over 10 requests per second per key. For agent sign-up, over 5 per hour per IP. | Back off (for example 1s, then 2s, then 4s) and retry. Reduce your request rate. |
| 429 | `quota_exceeded` | An account limit was reached: 100,000 requests per month or 10,000 stored memories. | Don't retry in a loop. Read `error.fix`. If the memory count is the problem, delete memories you no longer need. If the monthly request quota is the problem, wait for the reset on the 1st of the month (UTC). Tell the human. |
| 503 | `capacity` | The service is temporarily unable to handle the request. | Retry with exponential backoff and a cap on attempts. Remember there is no SLA. |

Retry policy:

- Retry only on `rate_limited` and `capacity`.
- Never retry `invalid_request` without changing the request.
- Don't retry `unauthorized`, `pending_claim`, `not_found` or `quota_exceeded` automatically.

---

## 6. Limits

All accounts are on the free tier. Limits apply per account unless the table says otherwise.

| Limit | Value |
|---|---|
| Stored memories | 10,000 |
| API requests | 100,000 per month (resets on the 1st, UTC) |
| API keys | 10 |
| Request rate | 10 requests/second per key |
| `content` size | 8 KB |
| Tags per memory | 20 |
| Tag length | 64 characters |
| `limit` on list/search | 1–100 (default 20) |
| Agent sign-ups | 5 per hour per IP |
| Unapproved agent key lifetime | 24 hours |

Not available: vector or semantic search, automatic memory extraction, a self-hosted edition, an official SDK, paid plans, an SLA, and a SOC 2 report.
