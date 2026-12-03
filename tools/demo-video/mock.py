"""Fake Supabase + OnControl API for recording the demo video against the real web app."""
import base64, copy, json, re, time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse, parse_qs, unquote

SB = "https://girpceoxxnnppdrzeoft.supabase.co"
API = "https://api.oncontrol.app"
UID = "11111111-1111-4111-8111-111111111111"
EMAIL = "alex@example.com"


def iso(sec_ago=0):
    return (datetime.now(timezone.utc) - timedelta(seconds=sec_ago)).isoformat()


def b64(d):
    return base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")


def session():
    exp = int(time.time()) + 3600 * 24
    tok = f"{b64({'alg': 'HS256', 'typ': 'JWT'})}.{b64({'sub': UID, 'email': EMAIL, 'exp': exp, 'role': 'authenticated', 'aud': 'authenticated'})}.c2ln"
    return {"access_token": tok, "refresh_token": "demo", "token_type": "bearer", "expires_in": 86400,
            "expires_at": exp, "user": user()}


def user():
    return {"id": UID, "aud": "authenticated", "role": "authenticated", "email": EMAIL,
            "user_metadata": {"full_name": "Alex Martin"}, "app_metadata": {}, "created_at": iso(86400 * 40)}


class Store:
    def __init__(self):
        self.n = 0
        self.t = {k: [] for k in ["sites", "checks", "check_results", "incidents", "agents", "notification_channels",
                                  "remediation_policies", "remediation_actions", "journey_repairs", "journey_drafts", "profiles"]}
        self.t["profiles"].append({"id": UID, "locale": "en", "plan": "pro", "full_name": "Alex Martin", "plan_status": "active"})
        blog = self.add("sites", {"owner_id": UID, "name": "Acme Blog", "url": "https://blog.example.com", "created_at": iso(86400 * 30)})
        for name, kind in [("Home page", "page"), ("SSL certificate", "ssl")]:
            self.add("checks", {"site_id": blog["id"], "kind": kind, "name": name, "last_status": "ok", "last_checked_at": iso(40)})
        self.draft_polls = 0

    def id(self):
        self.n += 1
        return f"00000000-0000-4000-8000-{self.n:012d}"

    def add(self, table, row):
        row = {"id": self.id(), "created_at": iso(), **row}
        if table == "checks":
            row.setdefault("enabled", True); row.setdefault("last_status", "unknown"); row.setdefault("last_checked_at", None)
            row.setdefault("interval_seconds", 300); row.setdefault("public_name", None)
        if table == "sites":
            row.setdefault("status_enabled", False); row.setdefault("status_slug", None); row.setdefault("status_title", None)
            self.t["remediation_policies"].append({"id": self.id(), "site_id": row["id"], "mode": "approve"})
        self.t[table].append(row)
        return row

    # --- PostgREST subset ---
    def select(self, table, q):
        rows = [r for r in self.t[table] if self.match(r, q)]
        for o in reversed(q.get("order", [])):
            for part in reversed(o.split(",")):
                col, *mods = part.split(".")
                rows.sort(key=lambda r: (r.get(col) is None, r.get(col) or ""), reverse="desc" in mods)
        if "limit" in q:
            rows = rows[: int(q["limit"][0])]
        sel = q.get("select", ["*"])[0]
        out = []
        for r in rows:
            r = copy.deepcopy(r)
            for emb, cols in re.findall(r"(\w+)\(([^)]*)\)", sel):
                kids = [k for k in self.t[emb] if k.get("site_id") == r["id"]]
                r[emb] = [{c: k.get(c) for c in cols.split(",")} for k in kids]
            out.append(r)
        return out

    @staticmethod
    def match(r, q):
        for k, vals in q.items():
            if k in ("select", "order", "limit", "offset", "columns", "on_conflict"):
                continue
            for v in vals:
                op, _, val = v.partition(".")
                cur = r.get(k)
                if op == "eq" and str(cur).lower() != val.lower() and str(cur) != val:
                    return False
                if op == "in" and str(cur) not in val.strip("()").split(","):
                    return False
                if op == "is" and val == "true" and cur is not True:
                    return False
        return True


S = Store()


def handle(route, request):
    url = request.url
    try:
        if url.startswith(SB):
            return _supabase(route, request)
        if url.startswith(API):
            return _api(route, request)
    except Exception as e:  # never hang the page
        print("mock error", url, e)
        return route.fulfill(status=500, body=str(e))
    return route.continue_()


def _json(route, data, status=200):
    route.fulfill(status=status, content_type="application/json", body=json.dumps(data),
                  headers={"access-control-allow-origin": "*", "access-control-allow-headers": "*",
                           "access-control-allow-methods": "*", "access-control-expose-headers": "*"})


def _supabase(route, req):
    if req.method == "OPTIONS":
        return _json(route, {})
    u = urlparse(req.url)
    if u.path.startswith("/auth/v1/user"):
        return _json(route, user())
    if u.path.startswith("/auth/v1/"):
        return _json(route, session())
    if u.path.startswith("/storage/"):
        return _json(route, {"signedURL": None}, 400)
    m = re.match(r"/rest/v1/(\w+)", u.path)
    if not m:
        return _json(route, {})
    table = m.group(1)
    q = {k: v for k, v in parse_qs(u.query, keep_blank_values=True).items()}
    single = "vnd.pgrst.object" in (req.headers.get("accept") or "")
    if req.method == "GET":
        rows = S.select(table, q)
        if table == "journey_drafts":
            rows = [_draft(r) for r in rows]
        if single:
            return _json(route, rows[0]) if rows else _json(route, {"code": "PGRST116", "message": "no rows"}, 406)
        return _json(route, rows)
    if req.method == "POST":
        body = json.loads(req.post_data or "{}")
        rows = [S.add(table, b) for b in (body if isinstance(body, list) else [body])]
        return _json(route, rows[0] if single else rows, 201)
    if req.method == "PATCH":
        body = json.loads(req.post_data or "{}")
        hit = [r for r in S.t[table] if S.match(r, q)]
        for r in hit:
            r.update(body)
        return _json(route, hit[0] if single and hit else hit)
    if req.method == "DELETE":
        S.t[table] = [r for r in S.t[table] if not S.match(r, q)]
        return _json(route, [])
    return _json(route, {})


JOURNEY = [
    {"action": "goto", "url": "https://shop.example.com"},
    {"action": "click", "target": "Sign in"},
    {"action": "fill", "target": "Email", "value": "test@example.com"},
    {"action": "fill", "target": "Password", "value": "••••••••"},
    {"action": "click", "target": "Log in"},
    {"action": "expect_text", "text": "My orders"},
]
PROGRESS = ["Opening https://shop.example.com in a real browser…", "Filling the sign-in form with the test account"]


def _draft(r):
    S.draft_polls += 1
    n = S.draft_polls
    if n <= len(PROGRESS):
        return {**r, "status": "running", "progress": PROGRESS[n - 1], "steps": None, "error": None}
    return {**r, "status": "done", "progress": None, "steps": JOURNEY, "error": None}


def _api(route, req):
    if req.method == "OPTIONS":
        return _json(route, {})
    u = urlparse(req.url)
    if u.path.startswith("/public/status/"):
        return _json(route, status_payload())
    return _json(route, {"ok": True})


def status_payload():
    today = datetime.now(timezone.utc).date()
    days = [(today - timedelta(days=89 - i)).isoformat() for i in range(90)]

    def bars(dips):
        out = []
        for i in range(90):
            out.append(dips.get(i, 100.0) if i >= 10 else None)
        return out
    comps = [
        {"name": "Website", "status": "operational", "uptime": 99.98, "days": bars({41: 99.2})},
        {"name": "Checkout", "status": "operational", "uptime": 99.91, "days": bars({63: 97.8, 89: 99.6})},
        {"name": "Sign-in", "status": "operational", "uptime": 100.0, "days": bars({})},
        {"name": "Store API", "status": "operational", "uptime": 99.95, "days": bars({22: 98.9})},
    ]
    return {"title": "Acme Shop", "url": "https://shop.example.com", "overall": "operational", "components": comps,
            "incidents": [{"component": "Checkout", "status": "resolved", "started_at": iso(60 * 9), "resolved_at": iso(60 * 7)},
                          {"component": "Checkout", "status": "resolved", "started_at": iso(86400 * 26), "resolved_at": iso(86400 * 26 - 1260)}],
            "days": days, "updated_at": iso()}
