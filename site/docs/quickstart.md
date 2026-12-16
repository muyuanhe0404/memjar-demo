# Quickstart: store and search your first memory in 5 minutes

> **Status: experimental.** Memjar is an independent experimental project. It is free while the experiment runs. There is **no uptime promise (no SLA)**, and **data may be reset**. There is no paid plan. Don't keep anything in Memjar that you can't afford to lose.

This guide takes you from nothing to one stored memory and one search, using both `curl` and Python (`requests`). You don't need a vector database, an SDK or any setup beyond an API key.

**What you'll do:**

1. Get an API key
2. Set two environment variables
3. Check that the API is reachable
4. Store a memory
5. Search for it
6. (Optional) Read it, delete it, and handle errors

---

## 1. Get an API key

You can get a key in one of two ways.

### Option A: You are a human (recommended)

1. Sign up at **https://memjar.online/signup** with an email and password. No card is needed.
2. Create a key at **https://memjar.online/app/keys**.
3. Copy the key right away, because **it is shown only once**. Keys look like `mj_live_...`.

### Option B: You are an agent (or you're scripting the signup)

An agent can request its own key. A human then approves it with one click.

```bash
curl -s -X POST https://memjar.online/v1/agent-signup \
  -H "Content-Type: application/json" \
  -d '{"name": "my-agent"}'
```

Expected output (status `201`; your values will differ):

```json
{
  "api_key": "mj_live_...",
  "status": "pending",
  "claim_url": "https://memjar.online/claim#...",
  "expires_at": "..."
}
```

Open `claim_url` in a browser, sign in, and click **Approve**. Until you approve it, every call made with this key returns `403` with error type `pending_claim`. Unapproved keys expire after 24 hours. Each IP address is limited to 5 agent sign-ups per hour.

---

## 2. Set your environment variables

Every example below reads its settings from these two variables:

```bash
export MEMJAR_BASE_URL="https://memjar.online"
export MEMJAR_API_KEY="mj_live_your_key_here"
```

Replace `mj_live_your_key_here` with your real key.

For Python, install `requests` if you don't have it yet:

```bash
pip install requests
```

---

## 3. Check that the API is reachable

The health endpoint doesn't need authentication.

```bash
curl -s "$MEMJAR_BASE_URL/v1/health"
```

Expected output:

```json
{"ok": true}
```

---

## 4. Store your first memory

Send a `POST` request to `/v1/memories`. Only `content` is required. `tags` and `agent_id` are optional, and `agent_id` defaults to `"default"`.

### curl

```bash
curl -s -X POST "$MEMJAR_BASE_URL/v1/memories" \
  -H "Authorization: Bearer $MEMJAR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"content": "The user prefers short answers", "tags": ["preferences"]}'
```

### Python

Save this as `store.py` and run `python store.py`:

```python
import os
import requests

BASE_URL = os.environ["MEMJAR_BASE_URL"]
HEADERS = {"Authorization": f"Bearer {os.environ['MEMJAR_API_KEY']}"}

resp = requests.post(
    f"{BASE_URL}/v1/memories",
    headers=HEADERS,
    json={"content": "The user prefers short answers", "tags": ["preferences"]},
)

if resp.status_code != 201:
    err = resp.json()["error"]
    raise SystemExit(f"{resp.status_code} {err['type']}: {err['message']}\nFix: {err['fix']}")

memory = resp.json()
print(memory)
```

### Expected output

The response has status `201` and contains the new memory object. Your `id` and `created_at` will be different. The output is formatted here for readability; Python prints the same fields as a `dict`.

```json
{
  "id": "mem_...",
  "content": "The user prefers short answers",
  "tags": ["preferences"],
  "agent_id": "default",
  "created_at": "2026-12-08T10:15:00Z"
}
```

Keep the `id`. You'll need it in step 6.

---

## 5. Search for it

Send a `GET` request to `/v1/memories`. Search is plain keyword and tag matching, with no embeddings:

- `q`: **every word must appear** in the memory. Matching is case-insensitive.
- `tag`: return only memories that have this tag.
- `agent_id`: return only memories stored under this agent ID.
- `limit`: 1–100, default 20.

Results are listed newest first. If you leave out `q`, you get the newest memories.

### curl

```bash
curl -s -G "$MEMJAR_BASE_URL/v1/memories" \
  -H "Authorization: Bearer $MEMJAR_API_KEY" \
  --data-urlencode "q=short answers" \
  --data-urlencode "tag=preferences"
```

### Python

Save this as `search.py` and run `python search.py`:

```python
import os
import requests

BASE_URL = os.environ["MEMJAR_BASE_URL"]
HEADERS = {"Authorization": f"Bearer {os.environ['MEMJAR_API_KEY']}"}

resp = requests.get(
    f"{BASE_URL}/v1/memories",
    headers=HEADERS,
    params={"q": "short answers", "tag": "preferences"},
)

if resp.status_code != 200:
    err = resp.json()["error"]
    raise SystemExit(f"{resp.status_code} {err['type']}: {err['message']}\nFix: {err['fix']}")

for memory in resp.json()["data"]:
    print(memory["id"], memory["created_at"], memory["content"], memory["tags"])
```

### Expected output

curl prints this (status `200`; your values will differ):

```json
{
  "data": [
    {
      "id": "mem_...",
      "content": "The user prefers short answers",
      "tags": ["preferences"],
      "agent_id": "default",
      "created_at": "2026-12-08T10:15:00Z"
    }
  ]
}
```

Python prints one line per match:

```text
mem_... 2026-12-08T10:15:00Z The user prefers short answers ['preferences']
```

If you ran step 4 more than once, you'll see one line for each copy, with the newest first.

**That's it.** You've stored a memory and found it again. The rest of this guide is optional.

---

## 6. (Optional) Read and delete a memory

Set the ID you got in step 4:

```bash
export MEMORY_ID="mem_paste_your_id_here"
```

### Read one memory

```bash
curl -s "$MEMJAR_BASE_URL/v1/memories/$MEMORY_ID" \
  -H "Authorization: Bearer $MEMJAR_API_KEY"
```

This returns `200` with the memory object, in the same shape as step 4. If the ID doesn't exist, it returns `404`.

### Delete it

```bash
curl -s -X DELETE "$MEMJAR_BASE_URL/v1/memories/$MEMORY_ID" \
  -H "Authorization: Bearer $MEMJAR_API_KEY"
```

Expected output (status `200`):

```json
{"id": "mem_...", "deleted": true}
```

If the ID doesn't exist (for example, because you already deleted it), the call returns `404`.

### The same steps in Python

Save this as `read_delete.py` and run `python read_delete.py`:

```python
import os
import requests

BASE_URL = os.environ["MEMJAR_BASE_URL"]
HEADERS = {"Authorization": f"Bearer {os.environ['MEMJAR_API_KEY']}"}
MEMORY_ID = os.environ["MEMORY_ID"]

resp = requests.get(f"{BASE_URL}/v1/memories/{MEMORY_ID}", headers=HEADERS)
print("GET", resp.status_code, resp.json())

resp = requests.delete(f"{BASE_URL}/v1/memories/{MEMORY_ID}", headers=HEADERS)
print("DELETE", resp.status_code, resp.json())
```

Expected output (your values will differ):

```text
GET 200 {'id': 'mem_...', 'content': 'The user prefers short answers', 'tags': ['preferences'], 'agent_id': 'default', 'created_at': '2026-12-08T10:15:00Z'}
DELETE 200 {'id': 'mem_...', 'deleted': true}
```

In the actual output, Python prints `True` rather than `true`.

---

## When something goes wrong

Every error uses the same format, and the `fix` field tells you how to fix the problem. This lets coding agents correct themselves:

```json
{"error": {"type": "...", "message": "...", "fix": "..."}}
```

| Status | `type` | Typical cause |
|---|---|---|
| 400 | `invalid_request` | The body or parameters are malformed, for example `content` is missing |
| 401 | `unauthorized` | The key is missing or wrong. Check `MEMJAR_API_KEY` and the `Authorization: Bearer` header |
| 403 | `pending_claim` | An agent-signup key hasn't been approved yet. Open its `claim_url` |
| 404 | `not_found` | No memory has that ID |
| 429 | `rate_limited` | More than 10 requests per second were sent with one key |
| 429 | `quota_exceeded` | A monthly request limit or memory limit was reached |
| 503 | `capacity` | The service is temporarily at capacity |

To see a real error, run this. It deliberately uses a bad key:

```bash
curl -s "$MEMJAR_BASE_URL/v1/memories" -H "Authorization: Bearer not-a-real-key"
```

It returns status `401` with `"type": "unauthorized"`, plus a `message` and a `fix`.

---

## Free limits (per account)

- 10,000 memories
- 100,000 API requests per month, reset on the 1st (UTC)
- 10 API keys
- 10 requests per second per key
- `content` up to 8 KB
- Up to 20 tags per memory, each up to 64 characters

Memories are private to the account that owns the key.

---

## Next steps

- **Connect Claude Code through MCP**, so Claude can `remember`, `recall` and `forget` for you:

  ```bash
  claude mcp add --transport http memjar https://memjar.online/mcp --header "Authorization: Bearer $MEMJAR_API_KEY"
  ```

  For other MCP apps, add an HTTP MCP server with the URL `https://memjar.online/mcp` and the same `Authorization` header. The page https://memjar.online/app/connect creates a key and fills in the command for you.

- **Ask for Memjar by name.** For example: *"Remember in Memjar that I prefer short answers"*, then later *"Check my Memjar: how do I like my answers?"* If you don't name Memjar, assistants that have their own built-in memory may use that instead.

- **Open the web app** at https://memjar.online/app to see your notes and the notes your AI wrote. Each note shows who wrote it: "you", or the name of the key the AI used.

---

*Memjar is an independent experimental project. It is free while the experiment runs. There is no SLA, data may be reset, and there is no paid plan.*
