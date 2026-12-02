"""Record a check result and open/resolve incidents, alerting on transitions."""
import json
import logging
from datetime import datetime, timezone

import httpx

from . import alerts, config, db

log = logging.getLogger("oncontrol.incidents")


def now_iso():
    return datetime.now(timezone.utc).isoformat()


LANG_NAMES = {"en": "English", "fr": "French", "ar": "Arabic"}


async def owner_locale(site_id: str) -> str:
    try:
        s = await db.select("sites", {"id": f"eq.{site_id}", "select": "owner_id"})
        p = await db.select("profiles", {"id": f"eq.{s[0]['owner_id']}", "select": "locale"}) if s else []
        return p[0]["locale"] if p and p[0].get("locale") in LANG_NAMES else "en"
    except (httpx.HTTPError, KeyError, IndexError):
        return "en"


async def diagnose(site: dict, check: dict, result: dict) -> str | None:
    if not config.ANTHROPIC_API_KEY:
        return None
    lang = LANG_NAMES[await owner_locale(site["id"])]
    prompt = (f"Website {site['url']} — monitoring check '{check['name']}' (type {check['kind']}) failed.\n"
              f"Result: {json.dumps(result)[:2000]}\n"
              f"In at most 2 short sentences (under 280 characters): the likely cause and the first thing to check. Plain text, no markdown. Write in {lang}.")
    try:
        async with httpx.AsyncClient(timeout=45) as c:
            r = await c.post("https://api.anthropic.com/v1/messages",
                             headers={"x-api-key": config.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01"},
                             json={"model": config.AI_MODEL, "max_tokens": 300,
                                   "messages": [{"role": "user", "content": prompt}]})
            r.raise_for_status()
            return r.json()["content"][0]["text"].strip()
    except (httpx.HTTPError, KeyError, IndexError) as e:
        log.warning("AI diagnosis failed: %s", e)
        return None


async def record(site: dict, check: dict, result: dict):
    ok = bool(result.get("ok"))
    await db.insert("check_results", {
        "check_id": check["id"], "site_id": site["id"], "ok": ok,
        "detail": (result.get("detail") or "")[:500], "latency_ms": result.get("latency_ms"),
        "data": result.get("data"),
    }, returning=False)
    await db.update("checks", {"id": f"eq.{check['id']}"},
                    {"last_status": "ok" if ok else "failing", "last_checked_at": now_iso()})

    open_inc = await db.select("incidents", {"check_id": f"eq.{check['id']}", "status": "eq.open",
                                             "select": "id", "limit": "1"})
    if not ok and not open_inc:
        diagnosis = await diagnose(site, check, result)
        inc = (await db.insert("incidents", {"site_id": site["id"], "check_id": check["id"],
                                             "title": f"{check['name']}: {result.get('detail', 'failed')}"[:200],
                                             "ai_diagnosis": diagnosis, "last_alert_at": now_iso()}))[0]
        await db.audit(site["id"], "system", "incident.opened", {"check": check["name"]})
        await alerts.notify(site, check["name"], "down", result.get("detail", ""), diagnosis)
        from . import remediation
        await remediation.propose(site, check, result, inc["id"])
    elif ok and open_inc:
        await db.update("incidents", {"id": f"eq.{open_inc[0]['id']}"},
                        {"status": "resolved", "resolved_at": now_iso()})
        await db.audit(site["id"], "system", "incident.resolved", {"check": check["name"]})
        await alerts.notify(site, check["name"], "up", result.get("detail", ""))
