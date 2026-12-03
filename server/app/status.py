"""Public status pages: GET /public/status/<slug>.

Only what a site's visitors need: friendly service names, whether each works, 90-day availability and a plain
incident history. Never error messages, URLs of checks, server details or AI diagnoses.
"""
import time
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException

from . import db

router = APIRouter()
DAYS = 90
_cache: dict[str, tuple[float, dict]] = {}
TTL = 30


def _component_state(last_status: str | None) -> str:
    return {"ok": "operational", "failing": "disruption"}.get(last_status or "", "unknown")


@router.get("/public/status/{slug}")
async def public_status(slug: str):
    slug = slug.lower()
    hit = _cache.get(slug)
    if hit and time.monotonic() - hit[0] < TTL:
        return hit[1]
    sites = await db.select("sites", {"status_slug": f"eq.{slug}", "status_enabled": "is.true",
                                      "select": "id,name,url,status_title"})
    if not sites:
        raise HTTPException(404, "status page not found")
    site = sites[0]
    checks = await db.select("checks", {"site_id": f"eq.{site['id']}", "public_name": "not.is.null", "enabled": "is.true",
                                        "select": "id,public_name,last_status,created_at", "order": "public_name"})
    daily = await db.rpc("status_daily", {"p_site": site["id"], "p_days": DAYS})
    by_check: dict[str, dict[str, tuple[int, int]]] = {}
    for row in daily:
        by_check.setdefault(row["check_id"], {})[row["day"]] = (row["ok_count"], row["total"])

    today = datetime.now(timezone.utc).date()
    days = [today - timedelta(days=k) for k in range(DAYS - 1, -1, -1)]
    components = []
    for c in checks:
        per = by_check.get(c["id"], {})
        bars, ok_sum, tot_sum = [], 0, 0
        for d in days:
            ok, tot = per.get(d.isoformat(), (0, 0))
            ok_sum, tot_sum = ok_sum + ok, tot_sum + tot
            bars.append(None if tot == 0 else round(100 * ok / tot, 2))
        components.append({"name": c["public_name"], "status": _component_state(c["last_status"]),
                           "uptime": None if tot_sum == 0 else round(100 * ok_sum / tot_sum, 2), "days": bars})

    names = {c["id"]: c["public_name"] for c in checks}
    incidents = []
    if names:
        since = (datetime.now(timezone.utc) - timedelta(days=14)).isoformat()
        rows = await db.select("incidents", {"site_id": f"eq.{site['id']}", "check_id": f"in.({','.join(names)})",
                                             "started_at": f"gte.{since}", "order": "started_at.desc", "limit": "30",
                                             "select": "check_id,status,started_at,resolved_at"})
        incidents = [{"component": names[r["check_id"]], "status": "resolved" if r["status"] == "resolved" else "ongoing",
                      "started_at": r["started_at"], "resolved_at": r.get("resolved_at")} for r in rows]

    states = [c["status"] for c in components if c["status"] != "unknown"]
    failing = states.count("disruption")
    overall = "unknown" if not states else "operational" if failing == 0 else "major" if failing == len(states) else "partial"
    out = {"title": site.get("status_title") or site["name"], "url": site["url"], "overall": overall,
           "components": components, "incidents": incidents, "days": [d.isoformat() for d in days],
           "updated_at": datetime.now(timezone.utc).isoformat()}
    _cache[slug] = (time.monotonic(), out)
    return out
