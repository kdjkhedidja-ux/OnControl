"""Live demo: /public/demo shows only the demo site (and only when DEMO_SITE_ID is set), alerts that went
out are recorded, and the demo inbox accepts the demo site's webhook alerts."""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import tests.test_flow as F            # in-memory fake of the database
from app import alerts, demo

c = F.c
os.environ.pop("DEMO_SITE_ID", None)
assert c.get("/public/demo").status_code == 404, "no demo unless DEMO_SITE_ID is set"
assert c.post("/demo/inbox", json={}).status_code == 404

S = F.S
S["sites"] += [{"id": "demo-site", "owner_id": "demo-user", "name": "Atlas Supply", "url": "https://demo.oncontrol.app"},
               {"id": "other", "owner_id": "user-9", "name": "Private shop", "url": "https://secret.example"}]
S["checks"] += [{"id": "ck-php", "site_id": "demo-site", "kind": "service", "name": "php8.3-fpm", "enabled": True, "last_status": "failing", "last_checked_at": "2026-12-03T17:00:00Z"},
                {"id": "ck-x", "site_id": "other", "kind": "api", "name": "secret api", "enabled": True, "last_status": "ok", "last_checked_at": "2026-12-03T17:00:00Z"}]
S["check_results"] += [{"check_id": "ck-php", "site_id": "demo-site", "ok": False, "detail": "inactive", "latency_ms": None, "created_at": "2026-12-03T17:00:00Z"},
                       {"check_id": "ck-x", "site_id": "other", "ok": True, "detail": "secret detail", "latency_ms": 5, "created_at": "2026-12-03T17:00:00Z"}]
S["agents"] += [{"id": "ag-d", "site_id": "demo-site", "hostname": "oncontrol-demo", "status": "online", "version": "0.4.0", "last_seen_at": "2026-12-03T17:00:00Z"}]
S["incidents"] += [{"id": "inc-d", "site_id": "demo-site", "check_id": "ck-php", "status": "open", "title": "php8.3-fpm down",
                    "ai_diagnosis": "PHP-FPM stopped", "started_at": "2026-12-03T17:00:00Z", "resolved_at": None}]
S["remediation_actions"] += [{"id": "ra-d", "site_id": "demo-site", "incident_id": "inc-d", "action_id": "restart_php_fpm", "status": "executed",
                              "reason": "service stopped", "output": "x" * 2000, "requested_at": "2026-12-03T17:01:00Z", "executed_at": "2026-12-03T17:02:00Z"}]
S["audit_log"] += [{"site_id": "other", "actor": "system", "event": "incident.opened", "details": {"check": "secret api"}, "created_at": "2026-12-03T17:00:00Z"}]

# a real alert goes out on the demo site's webhook channel and is recorded as sent
S["notification_channels"] += [{"id": "ch-d", "site_id": "demo-site", "kind": "webhook", "target": "https://staging-api.oncontrol.app/demo/inbox", "enabled": True}]
posted = []
async def fake_webhook(url, payload): posted.append((url, payload))
alerts.send_webhook = fake_webhook
async def en(_): return "en"
alerts.account_locale = en
import importlib
alerts_mod = importlib.reload(alerts)          # test_flow replaced alerts.notify; use the real one here
alerts_mod.send_webhook = fake_webhook
alerts_mod.account_locale = en
DEMO = next(x for x in S["sites"] if x["id"] == "demo-site")
RA = next(x for x in S["remediation_actions"] if x["id"] == "ra-d")
asyncio.run(alerts_mod.notify(DEMO, "php8.3-fpm", "down", "inactive", "PHP-FPM stopped"))
asyncio.run(alerts_mod.notify_action(DEMO, RA, "executed"))
assert len(posted) == 2, posted
sent = [e for e in S["audit_log"] if e["event"] == "alert.sent"]
assert len(sent) == 2 and all(e["site_id"] == "demo-site" and e["details"]["subject"] for e in sent), sent
for e in S["audit_log"]:
    e.setdefault("created_at", "2026-12-03T17:03:00Z")

os.environ["DEMO_SITE_ID"] = "demo-site"
demo._cache.clear()
r = c.get("/public/demo")
assert r.status_code == 200, r.text
d = r.json()
assert d["site"] == {"name": "Atlas Supply", "url": "https://demo.oncontrol.app"}
assert [x["name"] for x in d["checks"]] == ["php8.3-fpm"] and d["checks"][0]["history"] == [False]
assert d["agent"]["status"] == "online" and d["incidents"][0]["check"] == "php8.3-fpm"
assert len(d["actions"][0]["output"]) == 400
assert {e["event"] for e in d["events"]} >= {"alert.sent"} and all("secret" not in str(e) for e in d["events"])
assert "secret" not in r.text and "owner_id" not in r.text, "only the demo site, no owner ids"
assert c.post("/demo/inbox", json={"event": "incident.opened"}).status_code == 204
for verb in ("post", "put", "delete"):
    assert getattr(c, verb)("/public/demo").status_code in (404, 405)
print("live demo is read-only and limited to the demo site ✔")
