import os, sys, asyncio
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import tests.test_flow as F
from app import alerts, telegram, config, remediation
import importlib; importlib.reload(alerts)
config.TELEGRAM_BOT_TOKEN = "123:abc"
tg_calls, posts = [], []
async def fake_tg(m, p): tg_calls.append((m, p)); return {"ok": True}
async def fake_post(url, **kw): posts.append((url, kw.get("json")))
telegram.tg = fake_tg; alerts._post = fake_post
c, S = F.c, F.S
S["profiles"] = [{"id": "user-1", "locale": "fr"}]
S["notification_channels"] = [{"id": "tg", "site_id": "site-1", "kind": "telegram", "target": "555", "locale": "fr", "enabled": True}]
S["remediation_policies"] = [{"site_id": "site-1", "mode": "approve", "max_actions_per_hour": 5}]
S["remediation_actions"].clear(); S["incidents"].clear()
tok = c.post("/sites/site-1/enrollment-token", headers={"Authorization": "Bearer good"}).json()["token"]
en = c.post("/agent/enroll", json={"token": tok, "hostname": "vps"}).json()
auth = {"Authorization": f"Bearer {en['agent_id']}.{en['key']}"}
ACT = {"restart_nginx": "systemctl restart nginx"}
c.post("/agent/heartbeat", json={"results": [], "actions": ACT}, headers=auth)

# AI declines -> owner is told how to run a fix manually
async def none_ai(*a, **k): return None
remediation.ask_ai = none_ai
c.post("/agent/heartbeat", json={"results": [{"kind": "service", "name": "nginx", "ok": False, "detail": "inactive"}], "actions": ACT}, headers=auth)
last = [j for u, j in posts if "telegram" in u][-1]["text"]
assert "aucun correctif" in last and "Lancer un correctif" in last
print("1 ✔ AI declined → owner told to run a fix from the dashboard")

# manual run: owner only, allowlisted only
assert c.post("/sites/site-1/actions", json={"action_id": "restart_nginx"}, headers={"Authorization": "Bearer bad"}).status_code == 401
assert c.post("/sites/site-1/actions", json={"action_id": "rm_rf"}, headers={"Authorization": "Bearer good"}).status_code == 400
r = c.post("/sites/site-1/actions", json={"action_id": "restart_nginx"}, headers={"Authorization": "Bearer good"})
assert r.status_code == 200 and S["remediation_actions"][-1]["status"] == "approved"
cmds = c.post("/agent/heartbeat", json={"results": [], "actions": ACT}, headers=auth).json()["commands"]
assert any(x["action_id"] == "restart_nginx" for x in cmds)
print("2 ✔ manual 'Run' works for owner + allowlisted action only, agent picks it up")

# telegram: reused link from the already-linked chat says 'connected', not 'invalid'
S["telegram_link_codes"] = [{"code": "old", "site_id": "site-1", "locale": "fr", "used_at": "2026-01-01", "expires_at": "9999", "sites": {"name": "Shop"}}]
h = {"X-Telegram-Bot-Api-Secret-Token": telegram.webhook_secret()}
c.post("/telegram/webhook", json={"message": {"chat": {"id": 555}, "text": "/start old"}}, headers=h)
assert "Connecté" in tg_calls[-1][1]["text"]
c.post("/telegram/webhook", json={"message": {"chat": {"id": 777}, "from": {"language_code": "fr"}, "text": "/start old"}}, headers=h)
assert "invalide" in tg_calls[-1][1]["text"]
print("3 ✔ reused link: linked chat → 'Connecté', other chat → 'invalide'")
