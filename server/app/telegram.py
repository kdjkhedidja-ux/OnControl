"""Telegram bot: one-tap linking via t.me/<bot>?start=<code>, plus /stop."""
import hashlib
import hmac
import logging
import secrets
from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, Header, HTTPException, Request

from . import config, db
from .agents import require_user

log = logging.getLogger("oncontrol.telegram")
router = APIRouter()

MSG = {
    "en": {"linked": "✅ Connected. You'll get OnControl alerts for <b>{site}</b> here.\nSend /stop to unsubscribe.",
           "bad": "This link is invalid or expired. Create a new one from your OnControl dashboard.",
           "hello": "Hi! Open your OnControl dashboard and tap “Connect Telegram” to receive alerts here.",
           "stopped": "🔕 Alerts stopped for this chat. Reconnect anytime from the dashboard."},
    "fr": {"linked": "✅ Connecté. Vous recevrez ici les alertes OnControl pour <b>{site}</b>.\nEnvoyez /stop pour vous désabonner.",
           "bad": "Ce lien est invalide ou expiré. Créez-en un nouveau depuis votre tableau de bord OnControl.",
           "hello": "Bonjour ! Ouvrez votre tableau de bord OnControl et touchez « Connecter Telegram » pour recevoir les alertes ici.",
           "stopped": "🔕 Alertes arrêtées pour ce chat. Reconnectez-vous à tout moment depuis le tableau de bord."},
    "ar": {"linked": "✅ تم الربط. ستصلك هنا تنبيهات OnControl لموقع <b>{site}</b>.\nأرسل /stop لإيقافها.",
           "bad": "هذا الرابط غير صالح أو منتهي. أنشئ رابطاً جديداً من لوحة تحكم OnControl.",
           "hello": "مرحباً! افتح لوحة تحكم OnControl واضغط «اربط Telegram» لتصلك التنبيهات هنا.",
           "stopped": "🔕 أُوقفت التنبيهات لهذه المحادثة. يمكنك إعادة الربط من لوحة التحكم في أي وقت."},
}


def webhook_secret() -> str:
    return hashlib.sha256(f"oncontrol-tg:{config.TELEGRAM_BOT_TOKEN}".encode()).hexdigest()[:48]


async def tg(method: str, payload: dict):
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.post(f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/{method}", json=payload)
        return r.json()


async def setup_webhook():
    if not (config.TELEGRAM_BOT_TOKEN and config.PUBLIC_API_URL):
        return
    try:
        res = await tg("setWebhook", {"url": f"{config.PUBLIC_API_URL}/telegram/webhook", "secret_token": webhook_secret(),
                                      "allowed_updates": ["message", "callback_query"], "drop_pending_updates": True})
        log.info("telegram setWebhook: %s", res.get("description"))
    except httpx.HTTPError as e:
        log.error("telegram setWebhook failed: %s", type(e).__name__)  # never log the URL (contains the token)



DECIDED = {
    "en": {"y": "✅ Approved — the agent will run it within a minute.", "n": "❌ Rejected — nothing will run.",
           "gone": "This request is no longer pending (already decided or expired).", "deny": "Not allowed."},
    "fr": {"y": "✅ Validé — l’agent l’exécutera d’ici une minute.", "n": "❌ Refusé — rien ne sera exécuté.",
           "gone": "Cette demande n’est plus en attente (déjà traitée ou expirée).", "deny": "Non autorisé."},
    "ar": {"y": "✅ تمت الموافقة — سينفّذه الوكيل خلال دقيقة.", "n": "❌ تم الرفض — لن يُنفَّذ أي شيء.",
           "gone": "هذا الطلب لم يعد بانتظار القرار (اتُّخذ قرار سابق أو انتهت مدته).", "deny": "غير مسموح."},
}


async def handle_callback(cq: dict):
    from . import remediation
    data = cq.get("data") or ""
    chat_id = str(((cq.get("message") or {}).get("chat") or {}).get("id", ""))
    lang = ((cq.get("from") or {}).get("language_code") or "en")[:2]
    lang = lang if lang in DECIDED else "en"
    parts = data.split(":")
    if len(parts) != 3 or parts[0] != "a" or parts[2] not in ("y", "n"):
        return await tg("answerCallbackQuery", {"callback_query_id": cq["id"]})
    action_id, choice = parts[1], parts[2]
    rows = await db.select("remediation_actions", {"id": f"eq.{action_id}", "select": "id,site_id"})
    # Only a chat that is linked (and enabled) for THIS site may decide
    linked = rows and await db.select("notification_channels", {
        "site_id": f"eq.{rows[0]['site_id']}", "kind": "eq.telegram", "target": f"eq.{chat_id}",
        "enabled": "eq.true", "select": "id,locale"})
    if not linked:
        return await tg("answerCallbackQuery", {"callback_query_id": cq["id"], "text": DECIDED[lang]["deny"], "show_alert": True})
    loc = linked[0].get("locale") if linked[0].get("locale") in DECIDED else lang
    row = await remediation.decide(action_id, choice == "y", f"telegram:{chat_id}")
    msg = DECIDED[loc][choice] if row else DECIDED[loc]["gone"]
    await tg("answerCallbackQuery", {"callback_query_id": cq["id"], "text": msg})
    m = cq.get("message") or {}
    # Replace the buttons with the decision so it can't be pressed twice
    await tg("editMessageReplyMarkup", {"chat_id": chat_id, "message_id": m.get("message_id"), "reply_markup": {"inline_keyboard": []}})
    await tg("sendMessage", {"chat_id": chat_id, "text": msg, "reply_to_message_id": m.get("message_id")})


@router.post("/sites/{site_id}/telegram-link")
async def create_link(site_id: str, authorization: str | None = Header(None)):
    if not config.TELEGRAM_BOT_TOKEN:
        raise HTTPException(503, "telegram not configured")
    user = await require_user(authorization)
    site = await db.select("sites", {"id": f"eq.{site_id}", "owner_id": f"eq.{user['id']}", "select": "id"})
    if not site:
        raise HTTPException(404, "site not found")
    prof = await db.select("profiles", {"id": f"eq.{user['id']}", "select": "locale"})
    code = secrets.token_urlsafe(18).replace("-", "").replace("_", "")[:24]
    await db.insert("telegram_link_codes", {"code": code, "site_id": site_id,
                                            "locale": (prof[0]["locale"] if prof else "en")}, returning=False)
    return {"url": f"https://t.me/{config.TELEGRAM_BOT_USERNAME}?start={code}", "expires_in": 1800}


@router.post("/telegram/webhook")
async def webhook(request: Request, x_telegram_bot_api_secret_token: str | None = Header(None)):
    if not config.TELEGRAM_BOT_TOKEN or not hmac.compare_digest(x_telegram_bot_api_secret_token or "", webhook_secret()):
        raise HTTPException(403, "forbidden")
    upd = await request.json()
    if upd.get("callback_query"):
        await handle_callback(upd["callback_query"])
        return {"ok": True}
    msg = upd.get("message") or {}
    chat_id = str((msg.get("chat") or {}).get("id", ""))
    text = (msg.get("text") or "").strip()
    lang = ((msg.get("from") or {}).get("language_code") or "en")[:2]
    lang = lang if lang in MSG else "en"
    if not chat_id:
        return {"ok": True}

    if text.startswith("/start"):
        code = text.split(maxsplit=1)[1].strip() if " " in text else ""
        if not code:
            await tg("sendMessage", {"chat_id": chat_id, "text": MSG[lang]["hello"]})
            return {"ok": True}
        now = datetime.now(timezone.utc).isoformat()
        rows = await db.select("telegram_link_codes", {"code": f"eq.{code}", "used_at": "is.null", "expires_at": f"gt.{now}",
                                                       "select": "code,site_id,locale,sites(name)"})
        if not rows:
            used = await db.select("telegram_link_codes", {"code": f"eq.{code}", "select": "site_id,locale,sites(name)"})
            already = used and await db.select("notification_channels", {
                "site_id": f"eq.{used[0]['site_id']}", "kind": "eq.telegram", "target": f"eq.{chat_id}",
                "enabled": "eq.true", "select": "id"})
            if already:
                loc = used[0]["locale"] if used[0]["locale"] in MSG else lang
                await tg("sendMessage", {"chat_id": chat_id, "parse_mode": "HTML",
                                         "text": MSG[loc]["linked"].format(site=(used[0].get("sites") or {}).get("name", ""))})
            else:
                await tg("sendMessage", {"chat_id": chat_id, "text": MSG[lang]["bad"]})
            return {"ok": True}
        row = rows[0]
        loc = row["locale"] if row["locale"] in MSG else "en"
        await db.update("telegram_link_codes", {"code": f"eq.{code}"}, {"used_at": now})
        exists = await db.select("notification_channels", {"site_id": f"eq.{row['site_id']}", "kind": "eq.telegram",
                                                            "target": f"eq.{chat_id}", "select": "id"})
        if exists:
            await db.update("notification_channels", {"id": f"eq.{exists[0]['id']}"}, {"enabled": True, "locale": loc})
        else:
            await db.insert("notification_channels", {"site_id": row["site_id"], "kind": "telegram", "target": chat_id,
                                                      "locale": loc, "verified": True}, returning=False)
        await db.audit(row["site_id"], f"telegram:{chat_id}", "channel.telegram_linked")
        await tg("sendMessage", {"chat_id": chat_id, "parse_mode": "HTML",
                                 "text": MSG[loc]["linked"].format(site=(row.get("sites") or {}).get("name", ""))})
    elif text.startswith("/stop"):
        await db.update("notification_channels", {"kind": "eq.telegram", "target": f"eq.{chat_id}"}, {"enabled": False})
        await tg("sendMessage", {"chat_id": chat_id, "text": MSG[lang]["stopped"]})
    else:
        await tg("sendMessage", {"chat_id": chat_id, "text": MSG[lang]["hello"]})
    return {"ok": True}
