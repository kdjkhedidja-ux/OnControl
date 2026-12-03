"""Record check results; open/resolve incidents; group symptoms under their root cause.

Grouping rules (sites with a server agent):
  * An outside check (api/page/ssl) that fails while a server-side incident (service/tool/resource)
    is open becomes a CHILD of it: no separate alert, no separate recovery message.
  * An outside failure with no server-side incident yet waits GRACE seconds before alerting, so the
    agent's next heartbeat (every 60 s) can reveal the root cause first. If it recovers inside the
    grace window it was a blip and nobody is paged.
  * When a server-side incident opens, recent open outside incidents are adopted as its children,
    and the alert lists them as "also affected".
Sites without an agent alert immediately, as before.
"""
import json
import logging
from datetime import datetime, timedelta, timezone

import httpx

from . import alerts, config, db
from . import redact

log = logging.getLogger("oncontrol.incidents")
EXTERNAL = {"api", "page", "ssl", "browser"}
AGENT_KINDS = {"service", "tool", "resource"}
GRACE_SECONDS = 75
LANG_NAMES = {"en": "English", "fr": "French", "ar": "Arabic"}


def now():
    return datetime.now(timezone.utc)


def now_iso():
    return now().isoformat()


async def owner_locale(site_id: str) -> str:
    try:
        s = await db.select("sites", {"id": f"eq.{site_id}", "select": "owner_id"})
        p = await db.select("profiles", {"id": f"eq.{s[0]['owner_id']}", "select": "locale"}) if s else []
        return p[0]["locale"] if p and p[0].get("locale") in LANG_NAMES else "en"
    except (httpx.HTTPError, KeyError, IndexError):
        return "en"


async def diagnose(site: dict, check: dict, result: dict, related: list[str] | None = None, model: str | None = None) -> str | None:
    if not config.ANTHROPIC_API_KEY:
        return None
    lang = LANG_NAMES[await owner_locale(site["id"])]
    extra = f"\nOther checks failing at the same time: {', '.join(related)}." if related else ""
    prompt = (f"Website {site['url']} — monitoring check '{check['name']}' (type {check['kind']}) failed.\n"
              f"Result: {json.dumps(result)[:2000]}{extra}\n"
              f"In at most 2 short sentences (under 280 characters): the likely cause and the first thing to check. "
              f"Plain text, no markdown. Write in {lang}.")
    try:
        async with httpx.AsyncClient(timeout=45) as c:
            r = await c.post("https://api.anthropic.com/v1/messages",
                             headers={"x-api-key": config.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01"},
                             json=redact.payload({"model": model or config.AI_MODEL_FAST, "max_tokens": 300,
                                   "messages": [{"role": "user", "content": prompt}]}))
            r.raise_for_status()
            return "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text").strip() or None
    except (httpx.HTTPError, KeyError, IndexError) as e:
        log.warning("AI diagnosis failed: %s", type(e).__name__)
        return None


async def _open_incidents(site_id: str) -> list[dict]:
    return await db.select("incidents", {"site_id": f"eq.{site_id}", "status": "eq.open",
                                         "select": "id,parent_id,started_at,last_alert_at,checks(kind,name)"})


async def _has_online_agent(site_id: str) -> bool:
    return bool(await db.select("agents", {"site_id": f"eq.{site_id}", "status": "eq.online", "select": "id"}))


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
                                             "select": "id,parent_id,last_alert_at,title", "limit": "1"})
    if not ok and not open_inc:
        await _open(site, check, result)
    elif not ok and open_inc:  # still failing, but maybe at a different place: keep the title current
        title = f"{check['name']}: {result.get('detail', 'failed')}"[:200]
        if title.split(" · ")[0] != (open_inc[0].get("title") or "").split(" · ")[0]:
            await db.update("incidents", {"id": f"eq.{open_inc[0]['id']}"}, {"title": title})
    elif ok and open_inc:
        inc = open_inc[0]
        await db.update("incidents", {"id": f"eq.{inc['id']}"}, {"status": "resolved", "resolved_at": now_iso()})
        await db.audit(site["id"], "system", "incident.resolved", {"check": check["name"]})
        # Only announce a recovery for something we actually announced as down
        if inc.get("last_alert_at") and not inc.get("parent_id"):
            await alerts.notify(site, check["name"], "up", result.get("detail", ""))
        # Root cause fixed: re-check its symptoms on the next scheduler tick instead of waiting their interval
        children = await db.select("incidents", {"parent_id": f"eq.{inc['id']}", "status": "eq.open", "select": "check_id"})
        for ch in children:
            if ch.get("check_id"):
                await db.update("checks", {"id": f"eq.{ch['check_id']}"}, {"last_checked_at": None})


async def _open(site: dict, check: dict, result: dict):
    title = f"{check['name']}: {result.get('detail', 'failed')}"[:200]
    kind = check["kind"]

    if kind in EXTERNAL:
        root = next((i for i in await _open_incidents(site["id"])
                     if (i.get("checks") or {}).get("kind") in AGENT_KINDS and not i.get("parent_id")), None)
        if root:  # symptom of a known server-side problem: attach silently
            await db.insert("incidents", {"site_id": site["id"], "check_id": check["id"], "title": title,
                                          "parent_id": root["id"]}, returning=False)
            await db.audit(site["id"], "system", "incident.grouped", {"check": check["name"], "parent": root["id"]})
            return
        if await _has_online_agent(site["id"]):  # give the agent a heartbeat to reveal the root cause
            await db.insert("incidents", {"site_id": site["id"], "check_id": check["id"], "title": title,
                                          "notify_after": (now() + timedelta(seconds=GRACE_SECONDS)).isoformat()},
                            returning=False)
            await db.audit(site["id"], "system", "incident.pending", {"check": check["name"]})
            return

    # Root-cause incident (server-side), or an outside failure on a site without an agent
    adopted = []
    if kind in AGENT_KINDS:
        cutoff = now() - timedelta(minutes=10)
        for i in await _open_incidents(site["id"]):
            c = i.get("checks") or {}
            if c.get("kind") in EXTERNAL and not i.get("parent_id") and datetime.fromisoformat(i["started_at"]) >= cutoff:
                adopted.append((i["id"], c.get("name", "?")))
    related = [n for _, n in adopted]
    diagnosis = await diagnose(site, check, result, related)
    inc = (await db.insert("incidents", {"site_id": site["id"], "check_id": check["id"], "title": title,
                                         "ai_diagnosis": diagnosis, "last_alert_at": now_iso()}))[0]
    for child_id, _ in adopted:
        await db.update("incidents", {"id": f"eq.{child_id}"}, {"parent_id": inc["id"]})
    await db.audit(site["id"], "system", "incident.opened", {"check": check["name"], "related": related})
    await alerts.notify(site, check["name"], "down", result.get("detail", ""), diagnosis, related=related)
    from . import remediation
    await remediation.propose(site, check, result, inc["id"])


async def flush_pending():
    """Alert outside-check incidents whose grace period passed without a root cause appearing."""
    rows = await db.select("incidents", {"status": "eq.open", "last_alert_at": "is.null", "parent_id": "is.null",
                                         "notify_after": f"lt.{now_iso()}",
                                         "select": "id,site_id,check_id,title,checks(id,kind,name),sites(id,name,url)"})
    for i in rows:
        site, check = i.get("sites"), i.get("checks")
        if not site or not check:
            continue
        last = await db.select("check_results", {"check_id": f"eq.{check['id']}", "select": "detail,data",
                                                 "order": "created_at.desc", "limit": "1"})
        result = {"ok": False, "detail": last[0]["detail"] if last else "", "data": last[0].get("data") if last else None}
        diagnosis = await diagnose(site, check, result)
        claimed = await db.update("incidents", {"id": f"eq.{i['id']}", "last_alert_at": "is.null"},
                                  {"last_alert_at": now_iso(), "ai_diagnosis": diagnosis})
        if claimed:  # guard against double-sending
            await alerts.notify(site, check["name"], "down", result["detail"], diagnosis)
