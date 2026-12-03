"""Public live demo: GET /public/demo shows one demonstration site (DEMO_SITE_ID) as it really runs.

Only enabled where DEMO_SITE_ID is set (the staging server). Read-only, cached for a few seconds, and limited
to that one site: its checks, agent, incidents, AI repairs and the alerts that were sent. The demo store and
its server exist only for this purpose and contain no customer data.
"""
import os
import time
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request, Response

from . import db

router = APIRouter()
TTL = 4
_cache: dict = {}
EVENTS = ("incident.opened", "incident.resolved", "incident.pending", "alert.sent", "remediation.proposed",
          "remediation.no_action", "action.executed", "agent.online", "agent.offline", "agent.enrolled")


def site_id() -> str | None:
    return os.environ.get("DEMO_SITE_ID") or None


def _when(rows, key):
    return sorted(rows, key=lambda r: r.get(key) or "", reverse=True)


@router.get("/public/demo")
async def public_demo():
    sid = site_id()
    if not sid:
        raise HTTPException(404, "no live demo here")
    if _cache.get("at") and time.monotonic() - _cache["at"] < TTL:
        return _cache["data"]
    site = (await db.select("sites", {"id": f"eq.{sid}", "select": "id,name,url"}) or [None])[0]
    if not site:
        raise HTTPException(404, "demo site missing")
    checks = await db.select("checks", {"site_id": f"eq.{sid}", "enabled": "eq.true",
                                        "select": "id,kind,name,last_status,last_checked_at", "order": "kind,name"})
    results = await db.select("check_results", {"site_id": f"eq.{sid}", "select": "check_id,ok,detail,latency_ms,created_at",
                                                "order": "created_at.desc", "limit": "400"})
    agents = await db.select("agents", {"site_id": f"eq.{sid}", "select": "hostname,status,version,last_seen_at",
                                        "order": "last_seen_at.desc.nullslast", "limit": "1"})
    incidents = await db.select("incidents", {"site_id": f"eq.{sid}", "select": "id,check_id,status,title,ai_diagnosis,started_at,resolved_at",
                                              "order": "started_at.desc", "limit": "8"})
    actions = await db.select("remediation_actions", {"site_id": f"eq.{sid}",
                                                      "select": "id,incident_id,action_id,status,reason,output,requested_at,executed_at",
                                                      "order": "requested_at.desc", "limit": "8"})
    events = await db.select("audit_log", {"site_id": f"eq.{sid}", "event": f"in.({','.join(EVENTS)})",
                                           "select": "event,actor,details,created_at", "order": "created_at.desc", "limit": "40"})
    hist: dict[str, list] = {}
    for r in results:
        hist.setdefault(r["check_id"], []).append(r)
    out_checks = []
    for c in checks:
        h = hist.get(c["id"], [])
        out_checks.append({**{k: c.get(k) for k in ("kind", "name", "last_status", "last_checked_at")}, "detail": h[0]["detail"] if h else None, "latency_ms": h[0]["latency_ms"] if h else None,
                           "history": [x["ok"] for x in reversed(h[:30])]})
    names = {c["id"]: c["name"] for c in checks}
    # explicit fields only: nothing about the owner or other sites can leak through a join
    incidents = [{**{k: i.get(k) for k in ("id", "status", "title", "ai_diagnosis", "started_at", "resolved_at")},
                  "check": names.get(i.get("check_id"), "")} for i in incidents]
    actions = [{**{k: a.get(k) for k in ("incident_id", "action_id", "status", "reason", "requested_at", "executed_at")},
                "output": (a.get("output") or "")[:400] or None} for a in actions]
    events = [{k: e.get(k) for k in ("event", "actor", "details", "created_at")} for e in events]
    agent = {k: agents[0].get(k) for k in ("hostname", "status", "version", "last_seen_at")} if agents else None
    data = {"site": {"name": site["name"], "url": site["url"]}, "agent": agent,
            "checks": out_checks, "incidents": incidents, "actions": actions, "events": events,
            "now": datetime.now(timezone.utc).isoformat()}
    _cache.update(at=time.monotonic(), data=data)
    return data


@router.post("/demo/inbox", status_code=204)
async def demo_inbox(request: Request):
    """Webhook target of the demo site's alert channel: alerts really go out, and land here (nothing is kept)."""
    if not site_id():
        raise HTTPException(404)
    await request.body()
    return Response(status_code=204)
