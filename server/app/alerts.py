"""Alert delivery in the recipient's language: email (Resend), Telegram, Discord, Slack, generic webhook, WhatsApp."""
import html
import ipaddress
import logging
import socket
from datetime import datetime, timezone
from urllib.parse import urlparse

import httpx

from . import config, db

log = logging.getLogger("oncontrol.alerts")

T = {
    "en": {"down": "🔴 {site}: {check} is failing", "up": "🟢 {site}: {check} recovered",
           "detail": "Details", "diag": "AI diagnosis", "dash": "Open dashboard"},
    "fr": {"down": "🔴 {site} : {check} est en panne", "up": "🟢 {site} : {check} est rétabli",
           "detail": "Détails", "diag": "Diagnostic IA", "dash": "Ouvrir le tableau de bord"},
    "ar": {"down": "🔴 {site}: عطل في {check}", "up": "🟢 {site}: تعافى {check}",
           "detail": "التفاصيل", "diag": "تشخيص الذكاء الاصطناعي", "dash": "افتح لوحة التحكم"},
}


def dashboard_url(site_id: str) -> str:
    return f"{config.APP_URL}/dashboard/site/{site_id}"


def render(locale: str, kind: str, site: str, check: str, detail: str, diagnosis: str | None):
    t = T.get(locale, T["en"])
    subject = t[kind].format(site=site, check=check)
    body = f"{subject}\n\n{t['detail']}: {detail}"
    if diagnosis:
        body += f"\n\n🤖 {t['diag']}:\n{diagnosis}"
    return subject, body


def safe_public_url(url: str, allowed_hosts: tuple[str, ...] | None = None) -> bool:
    """Block SSRF: https only, optional host allowlist, and never private/internal addresses."""
    try:
        u = urlparse(url)
        if u.scheme != "https" or not u.hostname:
            return False
        if allowed_hosts and u.hostname not in allowed_hosts:
            return False
        for info in socket.getaddrinfo(u.hostname, 443):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return False
        return True
    except (ValueError, OSError):
        return False


async def _post(url: str, **kw):
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.post(url, **kw)
        r.raise_for_status()
        return r


async def send_email(to: str, subject: str, body: str):
    if not config.RESEND_API_KEY:
        log.info("[email disabled] %s -> %s", subject, to)
        return
    await _post("https://api.resend.com/emails", headers={"Authorization": f"Bearer {config.RESEND_API_KEY}"},
                json={"from": config.ALERT_FROM, "to": [to], "subject": subject, "text": body})


async def send_telegram(chat_id: str, subject: str, body: str, site_id: str, locale: str):
    if not config.TELEGRAM_BOT_TOKEN:
        log.info("[telegram disabled] -> %s", chat_id)
        return
    text = f"<b>{html.escape(subject)}</b>\n\n{html.escape(body.split(chr(10), 2)[-1])}"[:4000]
    await _post(f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage", json={
        "chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True,
        "reply_markup": {"inline_keyboard": [[{"text": T.get(locale, T["en"])["dash"], "url": dashboard_url(site_id)}]]},
    })


async def send_discord(url: str, kind: str, subject: str, body: str, site_id: str):
    if not safe_public_url(url, ("discord.com", "discordapp.com", "canary.discord.com", "ptb.discord.com")):
        raise ValueError("invalid Discord webhook URL")
    await _post(url, json={"username": "OnControl", "embeds": [{
        "title": subject[:250], "description": body.split("\n", 2)[-1][:4000], "url": dashboard_url(site_id),
        "color": 0xFF5D5D if kind == "down" else 0x3DDC97,
        "timestamp": datetime.now(timezone.utc).isoformat()}]})


async def send_slack(url: str, subject: str, body: str, site_id: str, locale: str):
    if not safe_public_url(url, ("hooks.slack.com",)):
        raise ValueError("invalid Slack webhook URL")
    await _post(url, json={"text": subject, "blocks": [
        {"type": "section", "text": {"type": "mrkdwn", "text": f"*{subject}*\n{body.split(chr(10), 2)[-1][:2800]}"}},
        {"type": "actions", "elements": [{"type": "button", "text": {"type": "plain_text", "text": T.get(locale, T["en"])["dash"]},
                                          "url": dashboard_url(site_id)}]}]})


async def send_webhook(url: str, payload: dict):
    if not safe_public_url(url):
        raise ValueError("webhook URL must be public https")
    await _post(url, json=payload, headers={"User-Agent": "OnControl-Webhook/1.0"})


async def send_whatsapp(to: str, body: str):
    # NB: outside the 24h customer-service window Meta requires an approved template message.
    if not (config.WA_TOKEN and config.WA_PHONE_ID):
        log.info("[whatsapp disabled] -> %s", to)
        return
    await _post(f"https://graph.facebook.com/v21.0/{config.WA_PHONE_ID}/messages",
                headers={"Authorization": f"Bearer {config.WA_TOKEN}"},
                json={"messaging_product": "whatsapp", "to": to.lstrip("+"), "type": "text", "text": {"body": body[:4000]}})


async def notify(site: dict, check_name: str, kind: str, detail: str, diagnosis: str | None = None):
    channels = await db.select("notification_channels",
                               {"site_id": f"eq.{site['id']}", "enabled": "eq.true", "select": "*"})
    for ch in channels:
        loc = ch.get("locale", "en")
        subject, body = render(loc, kind, site["name"], check_name, detail, diagnosis)
        try:
            k = ch["kind"]
            if k == "email":
                await send_email(ch["target"], subject, body)
            elif k == "telegram":
                await send_telegram(ch["target"], subject, body, site["id"], loc)
            elif k == "discord":
                await send_discord(ch["target"], kind, subject, body, site["id"])
            elif k == "slack":
                await send_slack(ch["target"], subject, body, site["id"], loc)
            elif k == "webhook":
                await send_webhook(ch["target"], {
                    "event": "incident.opened" if kind == "down" else "incident.resolved",
                    "site": {"id": site["id"], "name": site["name"], "url": site.get("url")},
                    "check": check_name, "detail": detail, "ai_diagnosis": diagnosis,
                    "dashboard_url": dashboard_url(site["id"]), "at": datetime.now(timezone.utc).isoformat()})
            elif k == "whatsapp":
                await send_whatsapp(ch["target"], body)
        except (httpx.HTTPError, ValueError) as e:
            err = str(e).replace(config.TELEGRAM_BOT_TOKEN, "***") if config.TELEGRAM_BOT_TOKEN else str(e)
            log.error("alert via %s failed: %s", ch["kind"], err[:200])
            await db.audit(site["id"], "system", "alert.failed", {"channel": ch["kind"], "error": err[:200]})
