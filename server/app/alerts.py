"""Alert delivery (Resend email, WhatsApp Cloud API) in the recipient's language."""
import logging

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


def render(locale: str, kind: str, site: str, check: str, detail: str, diagnosis: str | None):
    t = T.get(locale, T["en"])
    subject = t[kind].format(site=site, check=check)
    body = f"{subject}\n\n{t['detail']}: {detail}"
    if diagnosis:
        body += f"\n\n🤖 {t['diag']}:\n{diagnosis}"
    return subject, body


async def send_email(to: str, subject: str, body: str):
    if not config.RESEND_API_KEY:
        log.info("[email disabled] %s -> %s", subject, to)
        return
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.post("https://api.resend.com/emails",
                         headers={"Authorization": f"Bearer {config.RESEND_API_KEY}"},
                         json={"from": config.ALERT_FROM, "to": [to], "subject": subject, "text": body})
        r.raise_for_status()


async def send_whatsapp(to: str, body: str):
    # NB: outside the 24h customer-service window Meta requires an approved template message.
    if not (config.WA_TOKEN and config.WA_PHONE_ID):
        log.info("[whatsapp disabled] -> %s", to)
        return
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.post(f"https://graph.facebook.com/v21.0/{config.WA_PHONE_ID}/messages",
                         headers={"Authorization": f"Bearer {config.WA_TOKEN}"},
                         json={"messaging_product": "whatsapp", "to": to.lstrip("+"), "type": "text",
                               "text": {"body": body[:4000]}})
        r.raise_for_status()


async def notify(site: dict, check_name: str, kind: str, detail: str, diagnosis: str | None = None):
    channels = await db.select("notification_channels",
                               {"site_id": f"eq.{site['id']}", "enabled": "eq.true", "select": "*"})
    for ch in channels:
        subject, body = render(ch.get("locale", "en"), kind, site["name"], check_name, detail, diagnosis)
        try:
            if ch["kind"] == "email":
                await send_email(ch["target"], subject, body)
            else:
                await send_whatsapp(ch["target"], body)
        except httpx.HTTPError as e:
            log.error("alert via %s failed: %s", ch["kind"], e)
            await db.audit(site["id"], "system", "alert.failed", {"channel": ch["kind"], "error": str(e)[:200]})
