"""Telegram link flow + channel senders, with HTTP calls captured instead of sent."""
import os, sys, asyncio
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.update(TELEGRAM_BOT_TOKEN="123:abc", PUBLIC_API_URL="https://api.test")
import tests.test_flow as F
from app import alerts, telegram, config
config.TELEGRAM_BOT_TOKEN = "123:abc"
sent = []
async def fake_tg(method, payload): sent.append((method, payload)); return {"ok": True}
telegram.tg = fake_tg
posts = []
async def fake_post(url, **kw): posts.append((url, kw.get("json")))
alerts._post = fake_post
alerts.notify = alerts.__dict__["notify"] if "notify" in alerts.__dict__ else None
import importlib; importlib.reload(alerts); alerts._post = fake_post
F.S["profiles"] = [{"id": "user-1", "locale": "fr"}]; F.S["telegram_link_codes"] = []; F.S["notification_channels"] = []

c = F.c
assert c.post("/sites/site-1/telegram-link", headers={"Authorization": "Bearer bad"}).status_code == 401
url = c.post("/sites/site-1/telegram-link", headers={"Authorization": "Bearer good"}).json()["url"]
code = url.split("start=")[1]; assert url.startswith("https://t.me/OnControlAlertsBot?start=")
F.S["telegram_link_codes"][0]["sites"] = {"name": "Shop"}
h = {"X-Telegram-Bot-Api-Secret-Token": telegram.webhook_secret()}
assert c.post("/telegram/webhook", json={"message": {"chat": {"id": 1}, "text": "/start x"}}, headers={"X-Telegram-Bot-Api-Secret-Token": "nope"}).status_code == 403
c.post("/telegram/webhook", json={"message": {"chat": {"id": 555}, "from": {"language_code": "fr"}, "text": f"/start {code}"}}, headers=h)
ch = F.S["notification_channels"][0]; assert ch["kind"] == "telegram" and ch["target"] == "555" and ch["locale"] == "fr"
assert "Connecté" in sent[-1][1]["text"]
c.post("/telegram/webhook", json={"message": {"chat": {"id": 556}, "text": f"/start {code}"}}, headers=h)  # reused code
assert "invalide" not in sent[-1][1]["text"] and "invalid" in sent[-1][1]["text"]
print("telegram link ✔ (secret checked, one-time code, locale fr)")

# senders
import socket
_real = socket.getaddrinfo
def fake_gai(host, port, *a, **k):
    if host in ("127.0.0.1", "localhost"): return [(2, 1, 6, "", ("127.0.0.1", port))]
    return [(2, 1, 6, "", ("93.184.216.34", port))]
socket.getaddrinfo = fake_gai
for chx in F.S["notification_channels"]: chx.setdefault("enabled", True)
F.S["notification_channels"] += [
  {"id": "d", "site_id": "site-1", "kind": "discord", "target": "https://discord.com/api/webhooks/1/x", "locale": "en", "enabled": True},
  {"id": "s", "site_id": "site-1", "kind": "slack", "target": "https://hooks.slack.com/services/T/B/x", "locale": "ar", "enabled": True},
  {"id": "w", "site_id": "site-1", "kind": "webhook", "target": "http://127.0.0.1/hook", "locale": "en", "enabled": True},
  {"id": "e", "site_id": "site-1", "kind": "discord", "target": "https://evil.example/api/webhooks/1", "locale": "en", "enabled": True}]
asyncio.run(alerts.notify({"id": "site-1", "name": "Shop", "url": "https://shop"}, "Checkout", "down", "HTTP 500", "DB down"))
hosts = [u.split("/")[2] for u, _ in posts]
print("delivered to:", hosts)
assert "api.telegram.org" in hosts and "discord.com" in hosts and "hooks.slack.com" in hosts
assert "127.0.0.1" not in hosts and "evil.example" not in hosts
fails = [a["details"]["channel"] for a in F.S["audit_log"] if a["event"] == "alert.failed"]
print("blocked (SSRF/allowlist):", fails); assert sorted(fails) == ["discord", "webhook"]
tgmsg = next(j for u, j in posts if "telegram" in u); assert "Ouvrir" in tgmsg["reply_markup"]["inline_keyboard"][0][0]["text"]
print("channels ✔")

# account language wins over a stale per-channel locale
F.S["profiles"] = [{"id": "user-1", "locale": "ar"}]
posts.clear()
F.S["notification_channels"] = [{"id": "t", "site_id": "site-1", "kind": "telegram", "target": "555", "locale": "fr", "enabled": True}]
asyncio.run(alerts.notify({"id": "site-1", "name": "Shop", "url": "https://shop"}, "nginx", "down", "inactive"))
txt = [j for u, j in posts if "telegram" in u][-1]["text"]
assert "عطل" in txt, txt
print("account language ✔ (profile ar beats channel fr)")
