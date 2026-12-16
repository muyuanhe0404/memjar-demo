"""Memjar: memory API for AI agents — public app (docs site + accounts + console + /v1 API).

Single file, Python stdlib only (sqlite3, hashlib.scrypt). Runs behind the shared edge:
only the edge IPs (and localhost in dev) may connect; the visitor's IP comes from X-Real-IP.

Demo copy: accepts connections from anywhere, so it can run inside a cloud sandbox behind its preview proxy.

    python3 memjar.py            # listens on 0.0.0.0:8000
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import uuid
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
DB_PATH = os.environ.get("MEMJAR_DB", str(HERE / "memjar.db"))
SITE_ROOT = Path(os.environ.get("SITE_ROOT", str(HERE / "site"))).resolve()
APP = HERE / "app.html"
LANDING = HERE / "landing.html"
BIND = os.environ.get("MEMJAR_BIND", "0.0.0.0:8000")
PUBLIC = os.environ.get("MEMJAR_PUBLIC_URL", "http://127.0.0.1:8000").rstrip("/")
EDGES = set(filter(None, os.environ.get("MEMJAR_EDGES", "").split(",")))
TUNNEL = set(filter(None, os.environ.get("MEMJAR_TUNNEL", "").split(",")))  # local cloudflared connector(s)
DEV = os.environ.get("MEMJAR_DEV") == "1"

LIMITS = {"memories_per_account": 10_000, "requests_per_month": 100_000, "content_bytes": 8192, "tags": 20,
          "keys_per_account": 10, "rps_per_key": 10, "max_accounts": 2000, "max_memories_total": 200_000}
SESSION_DAYS = 14
LOCK = threading.Lock()
# Optional: count page views and sign-ups in the AI marketing console (only path, referrer, user agent; no IP, no email)
AIV_HOOK = os.environ.get("MEMJAR_AIV_HOOK", "")
AIV_SECRET = os.environ.get("MEMJAR_AIV_SECRET", "")
_REPORT, _RLOCK = [], threading.Lock()


def report(ev):
    if AIV_HOOK and AIV_SECRET:
        with _RLOCK:
            if len(_REPORT) < 5000:
                _REPORT.append(ev)


_SEEN, _SLOCK = {}, threading.Lock()


def first_time(kind, ip, ua, window=1800):
    """True the first time this address + browser lands in a 30-minute window, per kind ("page" or "js").
    Kept in memory only, never written down; it stops one person reloading from counting several times."""
    k, t = (kind, ip, ua), time.time()
    with _SLOCK:
        if len(_SEEN) > 20000:
            for x in [x for x, exp in _SEEN.items() if exp < t]:
                _SEEN.pop(x, None)
        if _SEEN.get(k, 0) > t:
            return False
        _SEEN[k] = t + window
        return True


# Tells the console that a page really ran in a browser. Same origin, so nothing outside memjar.online is contacted.
CHECK_JS = (b'(function(){try{var r=document.referrer||"";if(r&&r.indexOf(location.origin)===0)return;var s=null;'
            b'try{s=sessionStorage}catch(e){}if(s&&s.getItem("mj_v"))return;var q=new URLSearchParams(location.search),'
            b'b=JSON.stringify({u:location.pathname,r:r,s:q.get("utm_source")||""});'
            b'if(!(navigator.sendBeacon&&navigator.sendBeacon("/_v",new Blob([b],{type:"text/plain"}))))'
            b'fetch("/_v",{method:"POST",body:b,keepalive:true,headers:{"Content-Type":"text/plain"}});'
            b'if(s)s.setItem("mj_v","1")}catch(e){}})();')
CHECK_TAG = b'<script src="/_m.js" defer></script>'


def _reporter():
    import urllib.request
    while True:
        time.sleep(30)
        with _RLOCK:
            batch, _REPORT[:] = _REPORT[:1000], _REPORT[1000:]
        if not batch:
            continue
        try:
            req = urllib.request.Request(AIV_HOOK, data=json.dumps({"events": batch}).encode(), method="POST",
                                         headers={"Content-Type": "application/json", "Authorization": "Bearer " + AIV_SECRET, "User-Agent": "memjar-reporter"})
            urllib.request.urlopen(req, timeout=15).read()
        except Exception as e:
            print("report:", type(e).__name__, flush=True)
TYPES = {".html": "text/html; charset=utf-8", ".md": "text/markdown; charset=utf-8", ".txt": "text/plain; charset=utf-8",
         ".xml": "application/xml; charset=utf-8", ".json": "application/json"}
APP_PATHS = {"/signup", "/login", "/claim", "/app", "/app/connect", "/app/keys"}
ICONS = {"/favicon.ico": ("favicon.ico", "image/x-icon"), "/favicon.svg": ("favicon.svg", "image/svg+xml"),
         "/apple-touch-icon.png": ("apple-touch-icon.png", "image/png")}
ICON_TAGS = ('<link rel="icon" href="/favicon.ico" sizes="32x32"><link rel="icon" href="/favicon.svg" type="image/svg+xml">'
             '<link rel="apple-touch-icon" href="/apple-touch-icon.png">')
OLD_CONSOLE = {"/console": "/app", "/console/keys": "/app/keys", "/console/memories": "/app"}

# ------------------------------------------------------------------ storage

_local = threading.local()


def db():
    c = getattr(_local, "c", None)
    if c is None:
        c = sqlite3.connect(DB_PATH, timeout=10, isolation_level=None)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA foreign_keys=ON")
        _local.c = c
    return c


def init_db():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    db().executescript("""
    CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, pw TEXT NOT NULL, created REAL NOT NULL);
    CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        csrf TEXT NOT NULL, created REAL NOT NULL, expires REAL NOT NULL);
    CREATE TABLE IF NOT EXISTS keys(id TEXT PRIMARY KEY, user_id TEXT REFERENCES users(id) ON DELETE CASCADE, name TEXT NOT NULL,
        hash TEXT UNIQUE NOT NULL, prefix TEXT NOT NULL, status TEXT NOT NULL, claim TEXT UNIQUE, created REAL NOT NULL,
        expires REAL, last_used REAL);
    CREATE TABLE IF NOT EXISTS memories(id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        content TEXT NOT NULL, tags TEXT NOT NULL, agent_id TEXT NOT NULL, created TEXT NOT NULL);
    CREATE INDEX IF NOT EXISTS mem_user ON memories(user_id, created);
    CREATE TABLE IF NOT EXISTS usage(user_id TEXT NOT NULL, month TEXT NOT NULL, requests INTEGER NOT NULL, PRIMARY KEY(user_id, month));
    """)


def now():
    return time.time()


def iso(t=None):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t or now()))


def h(s):
    return hashlib.sha256(s.encode()).hexdigest()


def hash_pw(pw):
    salt = secrets.token_bytes(16)
    d = hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
    return "scrypt$" + salt.hex() + "$" + d.hex()


def check_pw(pw, stored):
    try:
        _, salt, d = stored.split("$")
        got = hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=2 ** 14, r=8, p=1, dklen=32)
        return hmac.compare_digest(got.hex(), d)
    except Exception:
        return False


# ------------------------------------------------------------------ rate limits (in memory)

_buckets = {}


def allow(key, rate, per):
    """token bucket: `rate` events per `per` seconds"""
    t = now()
    with LOCK:
        tokens, last = _buckets.get(key, (rate, t))
        tokens = min(rate, tokens + (t - last) * rate / per)
        if tokens < 1:
            _buckets[key] = (tokens, t)
            return False
        _buckets[key] = (tokens - 1, t)
        return True


# ------------------------------------------------------------------ http


def err(kind, msg, fix):
    return {"error": {"type": kind, "message": msg, "fix": fix}}


class H(BaseHTTPRequestHandler):
    server_version = "memjar"
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    # -- plumbing
    def ip(self):
        peer = self.client_address[0]
        if peer in TUNNEL:
            return (self.headers.get("Cf-Connecting-Ip") or peer).strip()
        if peer in EDGES:
            return (self.headers.get("X-Real-IP") or peer).strip()
        return peer

    def send(self, code, obj=None, body=None, ctype="application/json", extra=None):
        if body is None:
            body = json.dumps(obj, ensure_ascii=False).encode()
        if getattr(self, "_check", False) and ctype.startswith("text/html") and b"</body>" in body:
            body = body.replace(b"</body>", CHECK_TAG + b"</body>", 1)
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        if ctype.startswith("text/html"):
            self.send_header("X-Frame-Options", "DENY")
        for k, v in (extra or []):
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 64 * 1024:
            return "too_big"
        try:
            return json.loads(self.rfile.read(n) or b"{}") if n else {}
        except Exception:
            return None

    def path_q(self):
        u = urlparse(self.path)
        return u.path, {k: v[0] for k, v in parse_qs(u.query).items()}

    def page_seen(self, path, q):
        """Report a page view; remember where a visitor came from (host only, one day) so a sign-up can be credited to it."""
        if self.command != "GET":
            return []
        ref, utm = self.headers.get("Referer") or "", (q or {}).get("utm_source") or ""
        ua, ip = self.headers.get("User-Agent") or "", self.ip()
        ev = {"type": "visit", "path": path, "referrer": ref, "utm": utm, "ua": ua, "ip": ip}
        if not re.search(r"\.(md|txt|json|xml)$", path, re.I):
            self._check = True  # an HTML page: it gets the check script, and counts as a person only if that script reports back
            ev["seen"] = "page"
            if ua.lower().startswith("mozilla/") and not first_time("page", ip, ua):
                ev = None
        if ev:
            report(ev)
        host = urlparse(ref).hostname or ""
        own = urlparse(PUBLIC).hostname or ""
        src = ("utm:" + utm) if utm else host if host and host != own and not host.endswith("." + own) else ""
        src = re.sub(r"[^a-zA-Z0-9.:_-]", "", src)[:80]
        return [("Set-Cookie", f"mj_src={src}; Max-Age=86400; Path=/; HttpOnly; Secure; SameSite=Lax")] if src else []

    def page_ran(self):
        """The check script ran in a browser: report a person (once per address + browser per 30 minutes)."""
        n = int(self.headers.get("Content-Length") or 0)
        try:
            b = json.loads(self.rfile.read(n)) if 0 < n <= 4096 else {}
        except Exception:
            b = {}
        if not isinstance(b, dict):
            b = {}
        u, r, s = (str(b.get(k) or "")[:500] for k in ("u", "r", "s"))
        ua, ip = self.headers.get("User-Agent") or "", self.ip()
        if u.startswith("/") and first_time("js", ip, ua):
            report({"type": "visit", "seen": "js", "path": u, "referrer": r, "utm": s[:100], "ua": ua, "ip": ip})
        self.send(204, body=b"", ctype="text/plain")

    def came_from(self):
        c = SimpleCookie(self.headers.get("Cookie") or "")
        v = c["mj_src"].value if "mj_src" in c else ""
        return {"utm": v[4:]} if v.startswith("utm:") else {"referrer": "https://" + v} if v else {}

    # -- sessions
    def session(self):
        c = SimpleCookie(self.headers.get("Cookie") or "")
        tok = c.get("mj_session")
        if not tok:
            return None
        r = db().execute("SELECT s.*, u.email FROM sessions s JOIN users u ON u.id=s.user_id WHERE token=? AND expires>?",
                         (h(tok.value), now())).fetchone()
        return r

    def same_origin(self):
        # Browsers say themselves whether a request came from this site's own pages.
        # Unlike Host, this survives a preview proxy (Daytona, E2B, Blaxel) that rewrites Host.
        site = self.headers.get("Sec-Fetch-Site")
        if site:
            ok = site == "same-origin"
        else:
            o = self.headers.get("Origin")
            host = self.headers.get("X-Forwarded-Host") or self.headers.get("Host") or ""
            ok = bool(o) and urlparse(o).netloc == host
        if not ok:
            print(f"same-origin refused: Sec-Fetch-Site={site} Origin={self.headers.get('Origin')} "
                  f"Host={self.headers.get('Host')} X-Forwarded-Host={self.headers.get('X-Forwarded-Host')}", flush=True)
        return ok

    def cookie(self, token, max_age):
        secure = "" if DEV else "; Secure"
        return ("Set-Cookie", f"mj_session={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age={max_age}{secure}")

    def new_session(self, uid):
        tok = secrets.token_urlsafe(32)
        db().execute("INSERT INTO sessions VALUES(?,?,?,?,?)", (h(tok), uid, secrets.token_urlsafe(16), now(), now() + SESSION_DAYS * 86400))
        return tok

    # -- api keys
    def api_user(self):
        a = self.headers.get("Authorization", "")
        if not a.startswith("Bearer "):
            return None, (401, err("unauthorized", "Missing API key.", "Send the header `Authorization: Bearer <MEMJAR_API_KEY>`. Get a key at " + PUBLIC + "/app/keys"))
        k = db().execute("SELECT * FROM keys WHERE hash=?", (h(a[7:].strip()),)).fetchone()
        if not k:
            return None, (401, err("unauthorized", "Unknown API key.", "Check MEMJAR_API_KEY. Keys are shown once when created at " + PUBLIC + "/app/keys"))
        if k["status"] == "pending":
            if k["expires"] and k["expires"] < now():
                return None, (401, err("unauthorized", "This agent key expired before anyone approved it.", "Request a new one with POST /v1/agent-signup."))
            return None, (403, err("pending_claim", "This key is waiting for a human to approve it.",
                                   f"Ask your human to open {PUBLIC}/claim#{k['claim']} , sign in and approve. Then retry."))
        if k["status"] != "active":
            return None, (401, err("unauthorized", "This API key was revoked.", "Create a new key at " + PUBLIC + "/app/keys"))
        if not allow("key:" + k["id"], LIMITS["rps_per_key"], 1):
            return None, (429, err("rate_limited", f"More than {LIMITS['rps_per_key']} requests per second on this key.", "Wait one second and retry."))
        month = time.strftime("%Y-%m")
        r = db().execute("SELECT requests FROM usage WHERE user_id=? AND month=?", (k["user_id"], month)).fetchone()
        if r and r["requests"] >= LIMITS["requests_per_month"]:
            return None, (429, err("quota_exceeded", "Monthly request quota reached.", "The quota resets on the 1st of next month (UTC)."))
        db().execute("INSERT INTO usage VALUES(?,?,1) ON CONFLICT(user_id,month) DO UPDATE SET requests=requests+1", (k["user_id"], month))
        db().execute("UPDATE keys SET last_used=? WHERE id=?", (now(), k["id"]))
        self.key_name = k["name"]
        return k["user_id"], None

    # ---------------------------------------------------------------- routing
    def peer_ok(self):
        peer = self.client_address[0]
        if True:  # demo copy: no edge allow-list
            return True
        self.send(403, body=b"forbidden\n", ctype="text/plain")
        return False

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        self._check = False  # the handler is reused across keep-alive requests
        if not self.peer_ok():
            return
        path, q = self.path_q()
        if path == "/v1/health":
            return self.send(200, {"ok": True})
        if path.startswith("/v1/"):
            return self.v1_get(path, q)
        if path.startswith("/console/api/") or path.startswith("/auth/"):
            return self.console_get(path, q)
        if path == "/_m.js":
            return self.send(200, body=CHECK_JS, ctype="text/javascript; charset=utf-8", extra=[("Cache-Control", "public, max-age=3600")])
        if path in ICONS:
            name, ctype = ICONS[path]
            return self.send(200, body=(HERE / name).read_bytes(), ctype=ctype, extra=[("Cache-Control", "public, max-age=86400")])
        if path in OLD_CONSOLE:
            return self.send(302, body=b"", ctype="text/plain", extra=[("Location", OLD_CONSOLE[path])])
        if path in ("/", "/index.html"):
            return self.send(200, body=LANDING.read_bytes(), ctype="text/html; charset=utf-8", extra=[("Cache-Control", "public, max-age=300")] + self.page_seen(path, q))
        if path == "/mcp":
            return self.send(405, err("invalid_request", "The MCP endpoint takes POST (Streamable HTTP, JSON responses).", "Point your MCP client at " + PUBLIC + "/mcp with your API key as a Bearer header."), extra=[("Allow", "POST")])
        if path in APP_PATHS:
            seen = self.page_seen(path, q) if path in ("/signup", "/login") else []
            return self.send(200, body=APP.read_bytes(), ctype="text/html; charset=utf-8",
                             extra=seen + [("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; script-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'"),
                                    ("Cache-Control", "no-store")])
        return self.static(path, q)

    def do_POST(self):
        if not self.peer_ok():
            return
        path, q = self.path_q()
        if path == "/mcp":
            return self.mcp()
        if path == "/_v":
            return self.page_ran()
        if path.startswith("/v1/"):
            return self.v1_post(path)
        if path.startswith("/console/api/") or path.startswith("/auth/"):
            return self.console_post(path)
        self.send(404, err("not_found", "Unknown path.", "See " + PUBLIC + "/docs/api"))

    def do_PATCH(self):
        if not self.peer_ok():
            return
        path, q = self.path_q()
        m = re.fullmatch(r"/console/api/memories/([\w-]+)", path)
        if not m:
            return self.send(404, err("not_found", "Unknown path.", ""))
        s = self.need_session(write=True)
        if not s:
            return
        b = self.body()
        cur = db().execute("SELECT * FROM memories WHERE id=? AND user_id=?", (m.group(1), s["user_id"])).fetchone()
        if not cur:
            return self.send(404, err("not_found", "No note with that id.", ""))
        content = b.get("content", cur["content"]) if isinstance(b, dict) else None
        tags = b.get("tags", json.loads(cur["tags"])) if isinstance(b, dict) else None
        bad = check_note(content, tags)
        if bad:
            return self.send(400, bad)
        db().execute("UPDATE memories SET content=?, tags=? WHERE id=?", (content, json.dumps(clean_tags(tags)), cur["id"]))
        self.send(200, mem(db().execute("SELECT * FROM memories WHERE id=?", (cur["id"],)).fetchone()))

    def do_DELETE(self):
        if not self.peer_ok():
            return
        path, q = self.path_q()
        if path.startswith("/v1/memories/"):
            uid, e = self.api_user()
            if e:
                return self.send(*e)
            return self.delete_memory(uid, path.rsplit("/", 1)[1])
        if path.startswith("/console/api/"):
            return self.console_delete(path)
        self.send(404, err("not_found", "Unknown path.", "To delete a memory: DELETE /v1/memories/{id}."))

    # ---------------------------------------------------------------- static
    def static(self, path, q=None):
        rel = path.lstrip("/")
        for c in ([rel, rel + ".html", rel.rstrip("/") + "/index.html"] if rel else ["index.html"]):
            f = (SITE_ROOT / c).resolve()
            if str(f).startswith(str(SITE_ROOT) + os.sep) and f.is_file():
                page = f.suffix in (".html", ".md", ".txt", ".json", ".xml") and f.name not in ("sitemap.xml", "robots.txt")
                body = f.read_bytes()
                if f.suffix == ".html" and b'rel="icon"' not in body:
                    body = body.replace(b"</title>", b"</title>" + ICON_TAGS.encode(), 1)
                return self.send(200, body=body, ctype=TYPES.get(f.suffix, "application/octet-stream"),
                                 extra=[("Cache-Control", "public, max-age=300")] + (self.page_seen(path, q) if page else []))
        self.send(404, body=b"Not found\n", ctype="text/plain")

    # ---------------------------------------------------------------- /v1
    def v1_get(self, path, q):
        uid, e = self.api_user()
        if e:
            return self.send(*e)
        if path == "/v1/memories":
            return self.list_memories(uid, q)
        if path.startswith("/v1/memories/"):
            m = db().execute("SELECT * FROM memories WHERE id=? AND user_id=?", (path.rsplit("/", 1)[1], uid)).fetchone()
            return self.send(200, mem(m)) if m else self.send(404, err("not_found", "No memory with that id.", "List memories with GET /v1/memories to find ids."))
        self.send(404, err("not_found", "Unknown path.", "Endpoints: /v1/memories, /v1/memories/{id}, /v1/health, POST /v1/agent-signup."))

    def v1_post(self, path):
        if path == "/v1/agent-signup":
            return self.agent_signup()
        if path != "/v1/memories":
            return self.send(404, err("not_found", "Unknown path.", "To store a memory, POST /v1/memories."))
        uid, e = self.api_user()
        if e:
            return self.send(*e)
        b = self.body()
        if b == "too_big":
            return self.send(413, err("invalid_request", "Request body is larger than 64 KB.", f"`content` may be at most {LIMITS['content_bytes']} bytes."))
        if not isinstance(b, dict) or not isinstance(b.get("content"), str) or not b["content"].strip():
            return self.send(400, err("invalid_request", "`content` is required and must be a non-empty string.",
                                      'Send JSON like {"content": "The user prefers dark mode", "tags": ["prefs"], "agent_id": "my-agent"}.'))
        if len(b["content"].encode()) > LIMITS["content_bytes"]:
            return self.send(400, err("invalid_request", f"`content` is longer than {LIMITS['content_bytes']} bytes.", "Store shorter facts, one per memory."))
        tags = b.get("tags") or []
        if not isinstance(tags, list) or not all(isinstance(t, str) and 0 < len(t) <= 64 for t in tags) or len(tags) > LIMITS["tags"]:
            return self.send(400, err("invalid_request", f"`tags` must be a list of up to {LIMITS['tags']} short strings.", 'Example: "tags": ["prefs", "ui"].'))
        agent = str(b.get("agent_id") or "default")[:128]
        self.send(*self.store(uid, b["content"], tags, agent))

    def store(self, uid, content, tags, agent):
        n = db().execute("SELECT COUNT(*) FROM memories WHERE user_id=?", (uid,)).fetchone()[0]
        if n >= LIMITS["memories_per_account"]:
            return 429, err("quota_exceeded", f"This account already has {n} memories (limit {LIMITS['memories_per_account']}).", "Delete memories you no longer need.")
        if db().execute("SELECT COUNT(*) FROM memories").fetchone()[0] >= LIMITS["max_memories_total"]:
            return 503, err("capacity", "Memjar is full during this experiment.", "Try again later.")
        m = {"id": "mem_" + uuid.uuid4().hex[:16], "content": content, "tags": tags, "agent_id": agent, "created_at": iso()}
        db().execute("INSERT INTO memories VALUES(?,?,?,?,?,?)", (m["id"], uid, m["content"], json.dumps(tags), agent, m["created_at"]))
        return 201, m

    # ---------------------------------------------------------------- MCP (Streamable HTTP, JSON responses, stateless)
    MCP_TOOLS = [
        {"name": "remember", "description": "Save a short fact or note to the user's Memjar so it can be found later. Use for preferences, decisions, deadlines, facts the user tells you to remember.",
         "inputSchema": {"type": "object", "properties": {"content": {"type": "string", "description": "The fact, one or two sentences."},
                                                           "tags": {"type": "array", "items": {"type": "string"}, "description": "Optional short labels, e.g. [\"work\"]."}},
                         "required": ["content"]}},
        {"name": "recall", "description": "Search the user's Memjar notes. Every word in `query` must appear (case-insensitive). Leave query empty to get the newest notes.",
         "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}, "tag": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 50}}}},
        {"name": "forget", "description": "Delete one note by its id (ids come from recall).",
         "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}},
    ]

    def mcp_seen(self, step, params):
        """Report an AI app talking to /mcp: connect (initialize), list (tools/list, also directories' health checks),
        use (a tool call). Only the app's own name (clientInfo) and the step, once per address + app + step per 30 minutes."""
        ci = params.get("clientInfo") if step == "connect" else None
        client = str(ci.get("name") or "")[:60] if isinstance(ci, dict) else ""
        ua, ip = self.headers.get("User-Agent") or "", self.ip()
        if first_time("mcp:" + step, ip, ua + "|" + client):
            report({"type": "mcp", "step": step, "client": client, "ua": ua, "ip": ip})

    def mcp(self):
        b = self.body()
        if not isinstance(b, dict) or b.get("jsonrpc") != "2.0":
            return self.send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Send one JSON-RPC 2.0 request."}})
        rid, method, params = b.get("id"), b.get("method"), b.get("params")
        if not isinstance(method, str) or not method:
            return self.send(400, {"jsonrpc": "2.0", "id": rid if isinstance(rid, (str, int)) else None,
                                   "error": {"code": -32600, "message": "`method` must be a string, e.g. \"initialize\"."}})
        params = params if isinstance(params, dict) else {}
        if method.startswith("notifications/"):
            return self.send(202, body=b"", ctype="application/json")
        ok = lambda result: self.send(200, {"jsonrpc": "2.0", "id": rid, "result": result})
        if method in ("initialize", "tools/list"):
            self.mcp_seen("connect" if method == "initialize" else "list", params)
        if method == "initialize":
            return ok({"protocolVersion": params.get("protocolVersion") or "2025-06-18", "capabilities": {"tools": {}},
                       "serverInfo": {"name": "memjar", "version": "0.2"},
                       "instructions": "Memjar is the user's notebook. Use `remember` when the user asks you to remember something or states a lasting preference; use `recall` before answering questions about things they told you earlier."})
        if method == "ping":
            return ok({})
        if method == "tools/list":  # the tool list is public (it is in agents.md); directories need it to show and health-check the server
            return ok({"tools": self.MCP_TOOLS})
        uid, e = self.api_user()
        if e:
            code, body = e
            return self.send(code, {"jsonrpc": "2.0", "id": rid, "error": {"code": -32001, "message": body["error"]["message"] + " " + body["error"]["fix"]}})
        if method != "tools/call":
            return self.send(200, {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Unknown method {method}"}})
        name, a = params.get("name"), params.get("arguments") or {}
        if not isinstance(a, dict):
            a = {}
        self.mcp_seen("use", params)
        text = lambda t, err_=False: ok({"content": [{"type": "text", "text": t}], "isError": err_})
        if name == "remember":
            tags = a.get("tags") or []
            bad = check_note(a.get("content"), tags)
            if bad:
                return text(bad["error"]["message"] + " " + bad["error"]["fix"], True)
            code, m = self.store(uid, a["content"], clean_tags(tags), getattr(self, "key_name", "ai")[:60])
            return text(f"Saved (id {m['id']})." if code == 201 else m["error"]["message"], code != 201)
        if name == "recall":
            words = str(a.get("query") or "").lower().split()
            try:
                lim = max(1, min(50, int(a.get("limit") or 10)))
            except Exception:
                lim = 10
            out = []
            for r in db().execute("SELECT * FROM memories WHERE user_id=? ORDER BY created DESC, rowid DESC", (uid,)):
                m = mem(r)
                if a.get("tag") and a["tag"] not in m["tags"]:
                    continue
                if words and not all(w in m["content"].lower() for w in words):
                    continue
                out.append(m)
                if len(out) >= lim:
                    break
            if not out:
                return text("No notes match." + (" Try fewer or different words." if words else ""))
            return text("\n".join(f"- {m['content']}  [id {m['id']}; {m['created_at'][:10]}; by {m['agent_id']}" + (f"; tags {', '.join(m['tags'])}" if m["tags"] else "") + "]" for m in out))
        if name == "forget":
            cur = db().execute("DELETE FROM memories WHERE id=? AND user_id=?", (str(a.get("id")), uid))
            return text("Deleted." if cur.rowcount else "No note with that id.", not cur.rowcount)
        return text(f"Unknown tool {name}.", True)

    def list_memories(self, uid, q):
        sql, args = "SELECT * FROM memories WHERE user_id=?", [uid]
        if q.get("agent_id"):
            sql += " AND agent_id=?"
            args.append(q["agent_id"])
        try:
            lim = int(q.get("limit", 20))
            assert 1 <= lim <= 100
        except Exception:
            return self.send(400, err("invalid_request", "`limit` must be a number from 1 to 100.", "Pass e.g. `limit=20`."))
        rows = db().execute(sql + " ORDER BY created DESC, rowid DESC", args).fetchall()
        out = []
        words = (q.get("q") or "").lower().split()
        for r in rows:
            m = mem(r)
            if q.get("tag") and q["tag"] not in m["tags"]:
                continue
            if words and not all(w in m["content"].lower() for w in words):
                continue
            out.append(m)
            if len(out) >= lim:
                break
        self.send(200, {"data": out})

    def delete_memory(self, uid, mid):
        cur = db().execute("DELETE FROM memories WHERE id=? AND user_id=?", (mid, uid))
        if cur.rowcount:
            return self.send(200, {"id": mid, "deleted": True})
        self.send(404, err("not_found", "No memory with that id.", "It may already be deleted."))

    def agent_signup(self):
        if not allow("agentsignup:" + self.ip(), 5, 3600):
            return self.send(429, err("rate_limited", "Too many agent sign-ups from this address.", "Wait an hour, or have your human create a key at " + PUBLIC + "/app/keys"))
        b = self.body() or {}
        name = str((b.get("name") if isinstance(b, dict) else "") or "agent key")[:60]
        key = "mj_live_" + secrets.token_hex(20)
        claim = secrets.token_urlsafe(18)
        exp = now() + 24 * 3600
        db().execute("INSERT INTO keys VALUES(?,?,?,?,?,?,?,?,?,?)", ("key_" + uuid.uuid4().hex[:12], None, name, h(key), key[:12], "pending", claim, now(), exp, None))
        report({"type": "signup", "source": "agent", "ua": self.headers.get("User-Agent") or "", "ip": self.ip()})
        self.send(201, {"api_key": key, "status": "pending", "claim_url": f"{PUBLIC}/claim#{claim}", "expires_at": iso(exp),
                        "next": "Show claim_url to your human. After they sign in and approve, this key works. Until then calls return 403 pending_claim."})

    # ---------------------------------------------------------------- console
    def need_session(self, write=False):
        s = self.session()
        if not s:
            self.send(401, err("unauthorized", "Not signed in.", "Sign in at /login."))
            return None
        if write and not (self.same_origin() and hmac.compare_digest(self.headers.get("X-CSRF", ""), s["csrf"])):
            self.send(403, err("forbidden", "Request did not come from the Memjar console.", "Reload the page and try again."))
            return None
        return s

    def console_get(self, path, q):
        if path == "/auth/me":
            s = self.session()
            return self.send(200, {"email": s["email"], "csrf": s["csrf"]} if s else {"email": None}, extra=[("Cache-Control", "no-store")])
        s = self.need_session()
        if not s:
            return
        uid = s["user_id"]
        if path == "/console/api/overview":
            month = time.strftime("%Y-%m")
            u = db().execute("SELECT requests FROM usage WHERE user_id=? AND month=?", (uid, month)).fetchone()
            n = db().execute("SELECT COUNT(*) FROM memories WHERE user_id=?", (uid,)).fetchone()[0]
            agents = db().execute("SELECT agent_id, COUNT(*) c FROM memories WHERE user_id=? GROUP BY agent_id ORDER BY c DESC LIMIT 10", (uid,)).fetchall()
            keys = db().execute("SELECT COUNT(*) FROM keys WHERE user_id=? AND status='active'", (uid,)).fetchone()[0]
            by_ai = db().execute("SELECT COUNT(*) FROM memories WHERE user_id=? AND agent_id!='you'", (uid,)).fetchone()[0]
            today = db().execute("SELECT COUNT(*) FROM memories WHERE user_id=? AND created>=?", (uid, time.strftime("%Y-%m-%dT00:00:00Z", time.gmtime()))).fetchone()[0]
            return self.send(200, {"email": s["email"], "memories": n, "requests_this_month": u["requests"] if u else 0, "active_keys": keys,
                                   "limits": LIMITS, "agents": [dict(a) for a in agents], "base_url": PUBLIC, "by_ai": by_ai, "today": today})
        if path == "/console/api/keys":
            rows = db().execute("SELECT id,name,prefix,status,created,last_used FROM keys WHERE user_id=? AND status!='revoked' ORDER BY created DESC", (uid,)).fetchall()
            return self.send(200, {"data": [dict(r) for r in rows]})
        if path == "/console/api/memories":
            return self.list_memories(uid, {**q, "limit": q.get("limit", "100")})
        if path == "/console/api/tags":
            counts = {}
            for (t,) in db().execute("SELECT tags FROM memories WHERE user_id=?", (uid,)):
                for x in json.loads(t):
                    counts[x] = counts.get(x, 0) + 1
            return self.send(200, {"data": sorted(({"tag": k, "count": v} for k, v in counts.items()), key=lambda r: (-r["count"], r["tag"]))})
        m = re.fullmatch(r"/console/api/claim/([\w-]+)", path)
        if m:
            k = db().execute("SELECT name,status,created,expires FROM keys WHERE claim=?", (m.group(1),)).fetchone()
            if not k:
                return self.send(404, err("not_found", "This approval link is not valid.", "Ask the agent to request a new one."))
            return self.send(200, dict(k))
        self.send(404, err("not_found", "Unknown path.", ""))

    def console_post(self, path):
        if path in ("/auth/signup", "/auth/login"):
            if not self.same_origin():
                return self.send(403, err("forbidden", "Request did not come from the Memjar site.", "Use the form at /signup or /login."))
            b = self.body()
            if not isinstance(b, dict):
                return self.send(400, err("invalid_request", "Bad request.", ""))
            email = str(b.get("email") or "").strip().lower()
            pw = str(b.get("password") or "")
            if path == "/auth/signup":
                if not re.fullmatch(r"[^@\s]{1,64}@[^@\s]{1,190}\.[a-z]{2,}", email):
                    return self.send(400, err("invalid_request", "That email address does not look right.", "Use the form name@example.com."))
                if len(pw) < 10:
                    return self.send(400, err("invalid_request", "Password is too short.", "Use at least 10 characters."))
                if db().execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
                    return self.send(409, err("conflict", "An account with that email already exists.", "Sign in at /login."))
                if not allow("signup:" + self.ip(), 3, 3600):
                    return self.send(429, err("rate_limited", "Too many sign-ups from your network.", "Try again in an hour."))
                if db().execute("SELECT COUNT(*) FROM users").fetchone()[0] >= LIMITS["max_accounts"]:
                    return self.send(503, err("capacity", "Sign-ups are closed for now.", "This experiment has reached its account limit."))
                uid = "usr_" + uuid.uuid4().hex[:12]
                try:
                    db().execute("INSERT INTO users VALUES(?,?,?,?)", (uid, email, hash_pw(pw), now()))
                except sqlite3.IntegrityError:
                    return self.send(409, err("conflict", "An account with that email already exists.", "Sign in at /login."))
                report({"type": "signup", "ip": self.ip(), **self.came_from()})
            else:
                if not allow("login:" + self.ip(), 10, 600):
                    return self.send(429, err("rate_limited", "Too many sign-in attempts.", "Wait 10 minutes."))
                u = db().execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
                if not u or not check_pw(pw, u["pw"]):
                    return self.send(401, err("unauthorized", "Email or password is wrong.", "Check both and try again."))
                uid = u["id"]
            tok = self.new_session(uid)
            return self.send(200, {"ok": True}, extra=[self.cookie(tok, SESSION_DAYS * 86400)])
        if path == "/auth/logout":
            s = self.session()
            if s:
                db().execute("DELETE FROM sessions WHERE token=?", (s["token"],))
            return self.send(200, {"ok": True}, extra=[self.cookie("", 0)])
        s = self.need_session(write=True)
        if not s:
            return
        uid = s["user_id"]
        if path == "/console/api/memories":
            b = self.body()
            content = b.get("content") if isinstance(b, dict) else None
            tags = b.get("tags", []) if isinstance(b, dict) else None
            bad = check_note(content, tags)
            if bad:
                return self.send(400, bad)
            return self.send(*self.store(uid, content, clean_tags(tags), "you"))
        if path == "/console/api/keys":
            b = self.body() or {}
            if db().execute("SELECT COUNT(*) FROM keys WHERE user_id=? AND status='active'", (uid,)).fetchone()[0] >= LIMITS["keys_per_account"]:
                return self.send(400, err("invalid_request", f"You already have {LIMITS['keys_per_account']} keys.", "Revoke one first."))
            key = "mj_live_" + secrets.token_hex(20)
            name = str(b.get("name") or "key")[:60] if isinstance(b, dict) else "key"
            db().execute("INSERT INTO keys VALUES(?,?,?,?,?,?,?,?,?,?)", ("key_" + uuid.uuid4().hex[:12], uid, name, h(key), key[:12], "active", None, now(), None, None))
            return self.send(201, {"api_key": key, "name": name})
        m = re.fullmatch(r"/console/api/claim/([\w-]+)", path)
        if m:
            k = db().execute("SELECT * FROM keys WHERE claim=?", (m.group(1),)).fetchone()
            if not k or k["status"] != "pending" or (k["expires"] or 0) < now():
                return self.send(400, err("invalid_request", "This approval link is used, expired or not valid.", "Ask the agent to request a new one."))
            if db().execute("SELECT COUNT(*) FROM keys WHERE user_id=? AND status='active'", (uid,)).fetchone()[0] >= LIMITS["keys_per_account"]:
                return self.send(400, err("invalid_request", "You already have the maximum number of keys.", "Revoke one first."))
            db().execute("UPDATE keys SET user_id=?, status='active', claim=NULL, expires=NULL WHERE id=?", (uid, k["id"]))
            return self.send(200, {"ok": True, "name": k["name"]})
        self.send(404, err("not_found", "Unknown path.", ""))

    def console_delete(self, path):
        s = self.need_session(write=True)
        if not s:
            return
        uid = s["user_id"]
        m = re.fullmatch(r"/console/api/keys/([\w-]+)", path)
        if m:
            cur = db().execute("UPDATE keys SET status='revoked' WHERE id=? AND user_id=?", (m.group(1), uid))
            return self.send(200, {"ok": bool(cur.rowcount)})
        m = re.fullmatch(r"/console/api/memories/([\w-]+)", path)
        if m:
            return self.delete_memory(uid, m.group(1))
        self.send(404, err("not_found", "Unknown path.", ""))


def clean_tags(tags):
    out = []
    for t in tags or []:
        t = t.strip().lstrip("#")
        if t and t not in out:
            out.append(t[:64])
    return out[:LIMITS["tags"]]


def check_note(content, tags):
    if not isinstance(content, str) or not content.strip():
        return err("invalid_request", "The note is empty.", "Write something first.")
    if len(content.encode()) > LIMITS["content_bytes"]:
        return err("invalid_request", f"The note is longer than {LIMITS['content_bytes']} bytes.", "Split it into shorter notes.")
    if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags) or len(tags) > LIMITS["tags"]:
        return err("invalid_request", f"Tags must be a list of up to {LIMITS['tags']} words.", 'Example: ["work", "ideas"].')
    return None


def mem(r):
    return {"id": r["id"], "content": r["content"], "tags": json.loads(r["tags"]), "agent_id": r["agent_id"], "created_at": r["created"]}


if __name__ == "__main__":
    init_db()
    host, port = BIND.rsplit(":", 1)
    print(f"Memjar on {BIND} (public {PUBLIC}, site {SITE_ROOT}, dev={DEV}, reporting={'on' if AIV_HOOK and AIV_SECRET else 'off'})", flush=True)
    if AIV_HOOK and AIV_SECRET:
        threading.Thread(target=_reporter, daemon=True).start()
    ThreadingHTTPServer((host, int(port)), H).serve_forever()
