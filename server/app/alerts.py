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
           "detail": "Details", "diag": "AI diagnosis", "dash": "Open dashboard", "also": "Also affected"},
    "fr": {"down": "🔴 {site} : {check} est en panne", "up": "🟢 {site} : {check} est rétabli",
           "detail": "Détails", "diag": "Diagnostic IA", "dash": "Ouvrir le tableau de bord", "also": "Également touchés"},
    "ar": {"down": "🔴 {site}: عطل في {check}", "up": "🟢 {site}: تعافى {check}",
           "detail": "التفاصيل", "diag": "تشخيص الذكاء الاصطناعي", "dash": "افتح لوحة التحكم", "also": "متأثر أيضاً"},
}


def dashboard_url(site_id: str) -> str:
    return f"{config.APP_URL}/dashboard/site/{site_id}"


def render(locale: str, kind: str, site: str, check: str, detail: str, diagnosis: str | None,
           related: list[str] | None = None):
    t = T.get(locale, T["en"])
    subject = t[kind].format(site=site, check=check)
    body = f"{subject}\n\n{t['detail']}: {detail}"
    if related:
        body += f"\n{t['also']}: {', '.join(related)}"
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


async def send_telegram(chat_id: str, subject: str, body: str, site_id: str, locale: str, buttons: list | None = None):
    if not config.TELEGRAM_BOT_TOKEN:
        log.info("[telegram disabled] -> %s", chat_id)
        return
    text = f"<b>{html.escape(subject)}</b>\n\n{html.escape(body.split(chr(10), 2)[-1])}"[:4000]
    kb = (buttons or []) + [[{"text": T.get(locale, T["en"])["dash"], "url": dashboard_url(site_id)}]]
    await _post(f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage", json={
        "chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True,
        "reply_markup": {"inline_keyboard": kb},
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


async def account_locale(site_id: str) -> str:
    from .incidents import owner_locale  # the site owner's account language is the single source of truth
    return await owner_locale(site_id)


async def notify(site: dict, check_name: str, kind: str, detail: str, diagnosis: str | None = None,
                 related: list[str] | None = None):
    channels = await db.select("notification_channels",
                               {"site_id": f"eq.{site['id']}", "enabled": "eq.true", "select": "*"})
    loc = await account_locale(site["id"]) if channels else "en"
    for ch in channels:
        subject, body = render(loc, kind, site["name"], check_name, detail, diagnosis, related)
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
                    "check": check_name, "detail": detail, "ai_diagnosis": diagnosis, "also_affected": related or [],
                    "dashboard_url": dashboard_url(site["id"]), "at": datetime.now(timezone.utc).isoformat()})
            elif k == "whatsapp":
                await send_whatsapp(ch["target"], body)
        except (httpx.HTTPError, ValueError) as e:
            err = str(e).replace(config.TELEGRAM_BOT_TOKEN, "***") if config.TELEGRAM_BOT_TOKEN else str(e)
            log.error("alert via %s failed: %s", ch["kind"], err[:200])
            await db.audit(site["id"], "system", "alert.failed", {"channel": ch["kind"], "error": err[:200]})


# ---------- remediation messages ----------
A = {
    "en": {"approval": "🛠 {site}: fix proposed — {action}", "queued": "🤖 {site}: auto-fix running — {action}",
           "executed": "✅ {site}: fix applied — {action}", "failed": "❌ {site}: fix failed — {action}",
           "none": "🤔 {site}: no automatic fix proposed for {action}", "manual": "You can run a fix yourself from the dashboard (Server agent → Run a fix).",
           "manual_reason": "Started manually from the dashboard", "why": "Why", "ask": "Approve to run it on your server (expires in 1 hour).", "out": "Output",
           "yes": "✅ Approve", "no": "❌ Reject"},
    "fr": {"approval": "🛠 {site} : correctif proposé — {action}", "queued": "🤖 {site} : correctif auto en cours — {action}",
           "executed": "✅ {site} : correctif appliqué — {action}", "failed": "❌ {site} : échec du correctif — {action}",
           "none": "🤔 {site} : aucun correctif automatique proposé pour {action}", "manual": "Vous pouvez lancer un correctif depuis le tableau de bord (Agent serveur → Lancer un correctif).",
           "manual_reason": "Lancé manuellement depuis le tableau de bord", "why": "Pourquoi", "ask": "Validez pour l’exécuter sur votre serveur (expire dans 1 heure).", "out": "Sortie",
           "yes": "✅ Valider", "no": "❌ Refuser"},
    "ar": {"approval": "🛠 {site}: إصلاح مقترح — {action}", "queued": "🤖 {site}: إصلاح تلقائي قيد التنفيذ — {action}",
           "executed": "✅ {site}: تم الإصلاح — {action}", "failed": "❌ {site}: فشل الإصلاح — {action}",
           "none": "🤔 {site}: لم يُقترح إصلاح تلقائي لـ {action}", "manual": "يمكنك تشغيل إصلاح بنفسك من لوحة التحكم (وكيل الخادم ← شغّل إصلاحاً).",
           "manual_reason": "شُغّل يدوياً من لوحة التحكم", "why": "السبب", "ask": "وافق لتنفيذه على خادمك (ينتهي خلال ساعة).", "out": "المخرجات",
           "yes": "✅ موافقة", "no": "❌ رفض"},
}


async def notify_action(site: dict, action: dict, kind: str):
    """kind: approval | queued | executed | failed | none"""
    channels = await db.select("notification_channels",
                               {"site_id": f"eq.{site['id']}", "enabled": "eq.true", "select": "*"})
    loc = await account_locale(site["id"]) if channels else "en"
    for ch in channels:
        a = A.get(loc, A["en"])
        subject = a[kind].format(site=site["name"], action=action["action_id"])
        lines = []
        if action.get("reason") == "manual":
            lines.append(a["manual_reason"])
        elif action.get("reason"):
            lines.append(f"{a['why']}: {action['reason']}")
        if kind == "approval":
            lines.append(a["ask"])
        if kind == "none":
            lines.append(a["manual"])
        if kind in ("executed", "failed") and action.get("output"):
            lines.append(f"{a['out']}: {action['output'][:500]}")
        body = subject + "\n\n" + "\n".join(lines)
        try:
            k = ch["kind"]
            if k == "telegram":
                btns = [[{"text": a["yes"], "callback_data": f"a:{action['id']}:y"},
                         {"text": a["no"], "callback_data": f"a:{action['id']}:n"}]] if kind == "approval" else None
                await send_telegram(ch["target"], subject, body, site["id"], loc, btns)
            elif k == "email":
                await send_email(ch["target"], subject, body + f"\n\n{T.get(loc, T['en'])['dash']}: {dashboard_url(site['id'])}")
            elif k == "discord":
                await send_discord(ch["target"], "up" if kind == "executed" else "down", subject, body, site["id"])
            elif k == "slack":
                await send_slack(ch["target"], subject, body, site["id"], loc)
            elif k == "webhook":
                await send_webhook(ch["target"], {"event": f"action.{kind}", "site": {"id": site["id"], "name": site["name"]},
                                                  "action": action["action_id"], "action_id": action["id"],
                                                  "reason": action.get("reason"), "output": action.get("output"),
                                                  "dashboard_url": dashboard_url(site["id"]),
                                                  "at": datetime.now(timezone.utc).isoformat()})
            elif k == "whatsapp":
                await send_whatsapp(ch["target"], body)
        except (httpx.HTTPError, ValueError) as e:
            err = str(e).replace(config.TELEGRAM_BOT_TOKEN, "***") if config.TELEGRAM_BOT_TOKEN else str(e)
            log.error("action notice via %s failed: %s", ch["kind"], err[:200])
