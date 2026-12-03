"""End-to-end flow against an in-memory fake of the Supabase REST layer."""
import asyncio, threading, uuid, os, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.update(SUPABASE_URL="http://fake", SUPABASE_SECRET_KEY="x", ENABLE_SCHEDULER="0")
from app import db, alerts, scheduler, main
from fastapi.testclient import TestClient

S = {t: [] for t in "sites checks agents agent_secrets agent_enrollments check_results incidents remediation_actions remediation_policies profiles telegram_link_codes audit_log notification_channels".split()}
SENT = []

def match(row, params):
    for k, v in params.items():
        if k in ("select", "limit"): continue
        op, _, val = v.partition(".")
        rv = row.get(k)
        if op == "eq" and str(rv).lower() != val.lower(): return False
        if op == "in" and rv not in val.strip("()").split(","): return False
        if op == "is" and rv is not None: return False
        if op == "gt" and not (rv is not None and str(rv) > val): return False
        if op == "lt" and not (rv and str(rv) < val): return False
    return True

def join(t, r):
    r = dict(r)
    if t in ("checks", "agents"):
        r["sites"] = next((s for s in S["sites"] if s["id"] == r["site_id"]), None)
    if t == "incidents":
        r["checks"] = next((c for c in S["checks"] if c["id"] == r.get("check_id")), None)
        r["sites"] = next((x for x in S["sites"] if x["id"] == r["site_id"]), None)
    if t == "agent_secrets":
        r["agents"] = next(a for a in S["agents"] if a["id"] == r["agent_id"])
    return r

async def select(t, p=None): return [join(t, r) for r in S[t] if match(r, p or {})]
async def insert(t, rows, returning=True):
    rows = rows if isinstance(rows, list) else [rows]; out = []
    for r in rows:
        r = dict(r); r.setdefault("id", str(uuid.uuid4()))
        if t == "checks": r.setdefault("enabled", True); r.setdefault("config", {}); r.setdefault("last_checked_at", None); r.setdefault("interval_seconds", 60)
        if t == "incidents":
            r.setdefault("status", "open"); r.setdefault("parent_id", None); r.setdefault("last_alert_at", None)
            r.setdefault("started_at", __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat())
        if t in ("agent_enrollments", "telegram_link_codes"): r.setdefault("used_at", None); r.setdefault("expires_at", "9999")
        S[t].append(r); out.append(r)
    return out
async def update(t, m, vals):
    hit = [r for r in S[t] if match(r, m)]
    for r in hit: r.update(vals)
    return hit
async def auth_user(jwt): return {"id": "user-1"} if jwt == "good" else None
async def notify(site, check, kind, detail, diagnosis=None, related=None):
    SENT.append((kind, check, detail)); RELATED.append(related or [])
RELATED = []
db.select, db.insert, db.update, db.auth_user = select, insert, update, auth_user
alerts.notify = notify

# mock customer website
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        code = 200 if self.path == "/ok" else 503
        self.send_response(code); self.end_headers(); self.wfile.write(b"<title>Shop</title>")
    def log_message(self, *a): pass
srv = HTTPServer(("127.0.0.1", 8799), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
# This local server plays the customer's public site: only 127.0.0.1:8799 is let through, every other
# internal address keeps being refused (see test_server_ssrf.py for the real rules).
from app import egress
_real_resolve = egress.resolve_public
async def _test_resolve(host, port):
    return ("127.0.0.1", "") if (host, port) == ("127.0.0.1", 8799) else await _real_resolve(host, port)
egress.resolve_public = _test_resolve

S["sites"].append({"id": "site-1", "owner_id": "user-1", "name": "Shop", "url": "http://127.0.0.1:8799"})
S["checks"] += [
  {"id": "c-ok", "site_id": "site-1", "kind": "api", "name": "health", "config": {"url": "http://127.0.0.1:8799/ok"}, "interval_seconds": 60, "last_checked_at": None, "enabled": True},
  {"id": "c-bad", "site_id": "site-1", "kind": "page", "name": "home", "config": {"url": "http://127.0.0.1:8799/bad"}, "interval_seconds": 60, "last_checked_at": None, "enabled": True},
]
c = TestClient(main.app)
assert c.get("/health").json()["ok"]

# 1) external checks
asyncio.run(scheduler.run_due_checks())
assert [r["ok"] for r in S["check_results"]] == [True, False] or sorted(r["ok"] for r in S["check_results"]) == [False, True]
assert len([i for i in S["incidents"] if i["status"] == "open"]) == 1 and SENT[-1][0] == "down"
print("external checks ✔ incident opened, alert:", SENT[-1])

# 2) enrollment: wrong user rejected, owner gets token
assert c.post("/sites/site-1/enrollment-token", headers={"Authorization": "Bearer bad"}).status_code == 401
tok = c.post("/sites/site-1/enrollment-token", headers={"Authorization": "Bearer good"}).json()["token"]
en = c.post("/agent/enroll", json={"token": tok, "hostname": "web-01"}).json()
assert c.post("/agent/enroll", json={"token": tok}).status_code == 401  # one-time
auth = {"Authorization": f"Bearer {en['agent_id']}.{en['key']}"}
assert c.post("/agent/heartbeat", json={}, headers={"Authorization": f"Bearer {en['agent_id']}.wrong"}).status_code == 401
print("enrollment ✔ one-time token, bad key rejected")

# 3) heartbeat: nginx fails -> incident; then recovers -> resolved
c.post("/agent/heartbeat", json={"results": [{"kind": "service", "name": "nginx", "ok": False, "detail": "inactive"}]}, headers=auth)
assert SENT[-1] == ("down", "nginx", "inactive")
S["remediation_actions"].append({"id": "a1", "site_id": "site-1", "target_agent_id": en["agent_id"], "action_id": "restart_nginx", "status": "approved",
                                 "decided_at": __import__("app.agents", fromlist=["now_iso"]).now_iso()})
hb = c.post("/agent/heartbeat", json={"results": [{"kind": "service", "name": "nginx", "ok": True, "detail": "active"}]}, headers=auth).json()
assert SENT[-1][0] == "up" and hb["commands"][0]["action_id"] == "restart_nginx" and hb["commands"][0]["expires_at"]
assert S["remediation_actions"][0]["status"] == "sent"
hb2 = c.post("/agent/heartbeat", json={"results": []}, headers=auth).json()
assert hb2["commands"] == [], "an action is handed to the agent only once"
assert c.post("/agent/action-result", json={"id": "a1", "success": True, "output": "ok"}, headers=auth).json()["ok"]
assert S["remediation_actions"][0]["status"] == "executed"
print("heartbeat ✔ incident opened+resolved, approved action delivered and reported")
print("audit events:", [a["event"] for a in S["audit_log"]])
