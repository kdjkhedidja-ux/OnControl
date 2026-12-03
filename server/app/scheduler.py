"""Background loop: run due external checks, mark silent agents offline."""
import asyncio
import logging
from datetime import datetime, timedelta, timezone

import httpx

from . import checks, config, db, egress, incidents

log = logging.getLogger("oncontrol.scheduler")


def _due(check: dict, now: datetime) -> bool:
    last = check.get("last_checked_at")
    if not last:
        return True
    return datetime.fromisoformat(last) + timedelta(seconds=check["interval_seconds"]) <= now


async def run_due_checks():
    now = datetime.now(timezone.utc)
    rows = await db.select("checks", {
        "enabled": "eq.true", "kind": "in.(api,page,ssl)",
        "select": "id,site_id,kind,name,config,interval_seconds,last_checked_at,sites(id,name,url)",
    })
    due = [c for c in rows if _due(c, now)]
    if not due:
        return
    sem = asyncio.Semaphore(config.MAX_CONCURRENCY)
    async with egress.public_client(headers={"User-Agent": checks.UA}) as http:  # customer URLs: public addresses only
        async def one(c):
            async with sem:
                try:
                    result = await checks.RUNNERS[c["kind"]](c["config"], http)
                    await incidents.record(c["sites"], c, result)
                except Exception:
                    log.exception("check %s failed to run", c["id"])
        await asyncio.gather(*(one(c) for c in due))
    log.info("ran %d checks", len(due))


async def mark_offline_agents():
    cutoff = (datetime.now(timezone.utc) - timedelta(seconds=config.AGENT_OFFLINE_AFTER)).isoformat()
    stale = await db.select("agents", {"status": "eq.online", "last_seen_at": f"lt.{cutoff}",
                                       "select": "id,site_id,hostname,sites(id,name,url)"})
    for a in stale:
        await db.update("agents", {"id": f"eq.{a['id']}"}, {"status": "offline"})
        from . import alerts
        await db.audit(a["site_id"], "system", "agent.offline", {"agent": a["id"]})
        await alerts.notify(a["sites"], f"agent {a.get('hostname') or ''}".strip(), "down",
                            "Server agent stopped reporting")


RETENTION_DAYS = 90
_last_cleanup: datetime | None = None


async def cleanup():
    """Retention promised in the privacy policy: results and closed incidents older than 90 days go; drafts after a day."""
    global _last_cleanup
    now = datetime.now(timezone.utc)
    if _last_cleanup and now - _last_cleanup < timedelta(hours=6):
        return
    _last_cleanup = now
    old = (now - timedelta(days=RETENTION_DAYS)).isoformat()
    await db.delete("check_results", {"created_at": f"lt.{old}"})
    await db.delete("incidents", {"status": "eq.resolved", "resolved_at": f"lt.{old}"})
    await db.delete("journey_drafts", {"created_at": f"lt.{(now - timedelta(days=1)).isoformat()}"})
    log.info("retention cleanup done")


async def loop():
    while True:
        try:
            await run_due_checks()
            await mark_offline_agents()
            from . import incidents, remediation
            await incidents.flush_pending()
            await remediation.expire_stale()
            await cleanup()
        except Exception:
            log.exception("scheduler tick failed")
        await asyncio.sleep(config.SCHEDULER_TICK)
