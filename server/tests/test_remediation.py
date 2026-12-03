import os, sys, asyncio
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import tests.test_flow as F
from app import alerts, telegram, config, remediation
import importlib; importlib.reload(alerts)
config.TELEGRAM_BOT_TOKEN = "123:abc"
tg_calls, posts = [], []
async def fake_tg(method, payload): tg_calls.append((method, payload)); return {"ok": True}
async def fake_post(url, **kw): posts.append((url, kw.get("json")))
telegram.tg = fake_tg; alerts._post = fake_post
picked = {"action": "restart_nginx", "reason": "nginx is inactive; restarting it should restore the site."}
async def fake_ai(site, check, result, actions, lang="English"):
    assert "restart_nginx" in actions; return picked
remediation.ask_ai = fake_ai
for t in ("remediation_policies", "profiles", "telegram_link_codes"): F.S.setdefault(t, [])
F.S["profiles"] = [{"id": "user-1", "locale": "fr"}]
F.S["notification_channels"] = [{"id": "tg", "site_id": "site-1", "kind": "telegram", "target": "555", "locale": "fr", "enabled": True}]
F.S["remediation_policies"] = [{"site_id": "site-1", "mode": "approve", "max_actions_per_hour": 5}]
F.S["remediation_actions"] = []; F.S["incidents"] = []
c = F.c
tok = c.post("/sites/site-1/enrollment-token", headers={"Authorization": "Bearer good"}).json()["token"]
en = c.post("/agent/enroll", json={"token": tok, "hostname": "vps-1"}).json()
auth = {"Authorization": f"Bearer {en['agent_id']}.{en['key']}"}
ACT = {"restart_nginx": "systemctl restart nginx", "renew_ssl": "certbot renew --quiet"}

# 1) nginx down -> incident -> AI picks restart_nginx -> approval with buttons on Telegram
c.post("/agent/heartbeat", json={"results": [{"kind": "service", "name": "nginx", "ok": False, "detail": "inactive"}], "actions": ACT}, headers=auth)
a = F.S["remediation_actions"][-1]; assert a["status"] == "pending_approval" and a["action_id"] == "restart_nginx"
msg = [j for u, j in posts if "telegram" in u][-1]
kb = msg["reply_markup"]["inline_keyboard"][0]; assert kb[0]["callback_data"] == f"a:{a['id']}:y" and "Valider" in kb[0]["text"]
print("1 ✔ AI proposed", a["action_id"], "→ Telegram buttons:", [b["text"] for b in kb])

# 2) a chat NOT linked to this site cannot approve; the linked chat can
h = {"X-Telegram-Bot-Api-Secret-Token": telegram.webhook_secret()}
c.post("/telegram/webhook", json={"callback_query": {"id": "q1", "data": f"a:{a['id']}:y", "from": {"language_code": "en"}, "message": {"message_id": 9, "chat": {"id": 999}}}}, headers=h)
assert a["status"] == "pending_approval"
c.post("/telegram/webhook", json={"callback_query": {"id": "q2", "data": f"a:{a['id']}:y", "message": {"message_id": 9, "chat": {"id": 555}}}}, headers=h)
assert a["status"] == "approved" and a["decided_via"] == "telegram:555"
c.post("/telegram/webhook", json={"callback_query": {"id": "q3", "data": f"a:{a['id']}:n", "message": {"message_id": 9, "chat": {"id": 555}}}}, headers=h)
assert a["status"] == "approved"   # second press can't flip it
print("2 ✔ unlinked chat refused, linked chat approved, double-press ignored")

# 3) agent picks it up, runs it, reports -> 'fix applied' notice; next heartbeat closes the incident
cmds = c.post("/agent/heartbeat", json={"results": [], "actions": ACT}, headers=auth).json()["commands"]
assert [(x["id"], x["action_id"]) for x in cmds] == [(a["id"], "restart_nginx")]
c.post("/agent/action-result", json={"id": a["id"], "success": True, "output": "ok"}, headers=auth)
assert a["status"] == "executed"
assert "appliqué" in [j for u, j in posts if "telegram" in u][-1]["text"]
c.post("/agent/heartbeat", json={"results": [{"kind": "service", "name": "nginx", "ok": True, "detail": "active"}], "actions": ACT}, headers=auth)
assert all(i["status"] == "resolved" for i in F.S["incidents"])
print("3 ✔ executed → 'fix applied' sent → incident resolved")

# 4) auto mode queues immediately; monitor mode does nothing; AI 'null' does nothing
F.S["remediation_policies"][0]["mode"] = "auto"
c.post("/agent/heartbeat", json={"results": [{"kind": "service", "name": "nginx", "ok": False, "detail": "inactive"}], "actions": ACT}, headers=auth)
# auto mode: approved and, the agent being online in this same heartbeat, handed over at once
assert F.S["remediation_actions"][-1]["status"] in ("approved", "sent") and F.S["remediation_actions"][-1]["decided_via"] == "auto"
c.post("/agent/heartbeat", json={"results": [{"kind": "service", "name": "nginx", "ok": True}], "actions": ACT}, headers=auth)
n = len(F.S["remediation_actions"]); F.S["remediation_policies"][0]["mode"] = "monitor"
c.post("/agent/heartbeat", json={"results": [{"kind": "service", "name": "nginx", "ok": False}], "actions": ACT}, headers=auth)
assert len(F.S["remediation_actions"]) == n
print("4 ✔ auto queues immediately, monitor never acts")

# 5) the AI can't invent an action outside the allowlist (real validator)
importlib.reload(remediation)
async def run():
    import httpx
    class R:
        def raise_for_status(self): pass
        def json(self): return {"content": [{"type": "thinking", "thinking": "..."}, {"type": "text", "text": '{"action":"rm_rf_everything","reason":"x"}'}]}
    class C:
        def __init__(self, **k): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): pass
        async def post(self, *a, **k): return R()
    remediation.httpx.AsyncClient = C; config.ANTHROPIC_API_KEY = "k"
    return await remediation.ask_ai({"url": "x"}, {"name": "nginx", "kind": "service"}, {}, ACT)
assert asyncio.run(run()) is None
print("5 ✔ AI answer outside the allowlist is discarded")
