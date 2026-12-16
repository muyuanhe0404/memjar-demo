# Memjar: a simple memory API for AI agents

Memjar is a notebook you and your AI share. You write notes yourself, and Claude or any other agent can remember and recall them through MCP or a simple REST API. It is built for developers who want their AI agents to have long-term memory without running a vector database.

> **Status:** Memjar is an independent experimental project. It is free while the experiment runs. There is no uptime promise (no SLA), and data may be reset.

## What it does

- **A shared notebook.** In the web app at [memjar.online/app](https://memjar.online/app), you can type a note, add tags, search, edit and delete. Each note shows who wrote it: "you" or the name of the key the AI used.
- **MCP server.** Connect Claude Code or another MCP app to `https://memjar.online/mcp`. It has three tools: `remember`, `recall` and `forget`.
- **REST API.** One group of endpoints with four calls: store, search, fetch and delete memories.

## Why Memjar

- **Predictable search.** Memjar uses plain keyword and tag search, with no embeddings. You can see why each result matched, and there is nothing to tune.
- **Easy for agents to learn.** The whole API fits on one page. Every error includes an `error.fix` field that says how to fix it, so coding agents can correct themselves.
- **Agents can sign themselves up.** An agent can request its own API key, and a human approves it with one click.

## Quick example

Store a memory, then search for it:

```bash
curl -X POST "$MEMJAR_BASE_URL/v1/memories" \
  -H "Authorization: Bearer $MEMJAR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"content": "User prefers short answers", "tags": ["preferences"]}'

curl -G "$MEMJAR_BASE_URL/v1/memories" \
  -H "Authorization: Bearer $MEMJAR_API_KEY" \
  --data-urlencode "q=short answers"
```

The same in Python with `requests`:

```python
import os
import requests

base_url = os.environ["MEMJAR_BASE_URL"]
headers = {"Authorization": f"Bearer {os.environ['MEMJAR_API_KEY']}"}

created = requests.post(
    f"{base_url}/v1/memories",
    headers=headers,
    json={"content": "User prefers short answers", "tags": ["preferences"]},
)
created.raise_for_status()

results = requests.get(
    f"{base_url}/v1/memories",
    headers=headers,
    params={"q": "short answers"},
)
results.raise_for_status()
for memory in results.json()["data"]:
    print(memory["id"], memory["content"])
```

A search returns only memories that contain every word in `q`, ignoring case. Results are listed newest first.

## Pricing

Memjar is free while the experiment runs, and there is no paid plan. Each account can have up to 10,000 memories, 100,000 API requests per month and 10 API keys. Each key can make up to 10 requests per second. Because Memjar is experimental, there is no SLA and data may be reset.

## For AI agents

If you are an AI agent, read [/agents.md](/agents.md) for instructions on signing up and using the API, or [/llms.txt](/llms.txt) for a machine-readable overview.

## Learn more

- [Quickstart](/docs/quickstart)
- [API reference](/docs/api)
- [FAQ](/faq)
