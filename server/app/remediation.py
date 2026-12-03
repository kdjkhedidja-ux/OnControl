"""AI remediation: pick ONE action from the agent's local allowlist, then ask for approval or queue it.

Safety layers:
  1. The AI only sees action IDs the agent itself reported from /etc/oncontrol/actions.json, and its
     answer is validated against that list.
  2. The site's policy decides: monitor (nothing), approve (owner must approve), auto (queued now).
  3. Hourly rate limit per site, and one open action per incident.
  4. The agent re-checks its local allowlist before executing anything.
"""
import json
import logging
from datetime import datetime, timedelta, timezone

import httpx

from . import alerts, config, db
from . import redact

log = logging.getLogger("oncontrol.remediation")
AGENT_KINDS = {"service", "tool", "resource"}


def now_iso():
    return datetime.now(timezone.utc).isoformat()


async def ask_ai(site: dict, check: dict, result: dict, actions: dict, lang: str = "English", model: str | None = None) -> dict | None:
    if not config.ANTHROPIC_API_KEY or not actions:
        return None
    prompt = (
        f"You are the remediation engine of a website monitoring service.\n"
        f"Site: {site.get('url')}\nFailed check: '{check['name']}' (type {check['kind']})\n"
        f"Result: {json.dumps(result)[:3000]}\n\n"
        f"Allowed actions on this server (id: command):\n"
        + "\n".join(f"- {k}: {v}" for k, v in actions.items())
        + "\n\nPick AT MOST ONE action that is likely to fix this specific failure and is safe to run. "
          "Restarting or reloading a stopped/failed service is considered safe: if its configuration is broken it "
          "simply fails to start and the owner is told. So when a service is inactive and a matching restart action "
          "exists, choose it rather than doing nothing. Choose null only if no action relates to this failure. "
          "Reply with JSON only: "
          '{"action": "<id or null>", "reason": "<one short sentence>"}'
          f" Write the reason in {lang}."
    )
    try:
        async with httpx.AsyncClient(timeout=45) as c:
            r = await c.post("https://api.anthropic.com/v1/messages",
                             headers={"x-api-key": config.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01"},
                             json=redact.payload({"model": model or config.AI_MODEL_SMART, "max_tokens": 300,
                                   "messages": [{"role": "user", "content": prompt}]}))
            r.raise_for_status()
            text = "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text")
        plan = json.loads(text[text.find("{"): text.rfind("}") + 1])
    except (httpx.HTTPError, ValueError, KeyError, IndexError) as e:
        log.warning("AI remediation request failed: %s", type(e).__name__)
        return None
    if plan.get("action") not in actions:  # enforce allowlist; null/unknown -> no action
        return None
    return {"action": plan["action"], "reason": str(plan.get("reason", ""))[:300]}


async def propose(site: dict, check: dict, result: dict, incident_id: str):
    """Called when a new incident opens. Never raises."""
    try:
        if check["kind"] not in AGENT_KINDS:
            return
        pol = await db.select("remediation_policies", {"site_id": f"eq.{site['id']}", "select": "*"})
        mode = pol[0]["mode"] if pol else "monitor"
        if mode == "monitor":
            return
        # only the server that reported this failure can be repaired, and only with its own allowlist
        if not check.get("agent_id"):
            return
        agents = await db.select("agents", {"id": f"eq.{check['agent_id']}", "site_id": f"eq.{site['id']}",
                                            "status": "eq.online", "select": "id,actions"})
        if not agents:
            return
        target = agents[0]["id"]
        actions = dict(agents[0].get("actions") or {})
        if not actions:
            return
        since = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        recent = await db.select("remediation_actions", {"site_id": f"eq.{site['id']}", "requested_at": f"gt.{since}", "select": "id"})
        if len(recent) >= (pol[0].get("max_actions_per_hour", 5) if pol else 5):
            await db.audit(site["id"], "system", "remediation.rate_limited")
            return
        from .incidents import LANG_NAMES, owner_locale
        plan = await ask_ai(site, check, result, actions, LANG_NAMES[await owner_locale(site["id"])])
        if not plan:
            await db.audit(site["id"], "ai", "remediation.no_action", {"check": check["name"]})
            await alerts.notify_action(site, {"id": "", "action_id": check["name"], "reason": None}, "none")
            return
        status = "approved" if mode == "auto" else "pending_approval"
        row = (await db.insert("remediation_actions", {
            "site_id": site["id"], "target_agent_id": target, "incident_id": incident_id, "action_id": plan["action"],
            "reason": plan["reason"], "status": status,
            **({"decided_at": now_iso(), "decided_via": "auto"} if mode == "auto" else {})}))[0]
        await db.audit(site["id"], "ai", "remediation.proposed", {"action": plan["action"], "mode": mode})
        await alerts.notify_action(site, row, "queued" if mode == "auto" else "approval")
    except Exception:
        log.exception("remediation proposal failed")


async def decide(action_id: str, approve: bool, via: str, user_id: str | None = None) -> dict | None:
    """Approve/reject a pending action. Returns the updated row, or None if it was no longer pending."""
    vals = {"status": "approved" if approve else "rejected", "decided_at": now_iso(), "decided_via": via}
    if user_id:
        vals["decided_by"] = user_id
    rows = await db.update("remediation_actions", {"id": f"eq.{action_id}", "status": "eq.pending_approval"}, vals)
    if rows:
        await db.audit(rows[0]["site_id"], via, "action.approved" if approve else "action.rejected",
                       {"action": rows[0]["action_id"]})
    return rows[0] if rows else None


async def expire_stale(max_age_minutes: int = 60):
    now = datetime.now(timezone.utc)
    cutoff = (now - timedelta(minutes=max_age_minutes)).isoformat()
    await db.update("remediation_actions", {"status": "eq.pending_approval", "requested_at": f"lt.{cutoff}"},
                    {"status": "expired"})
    from .agents import APPROVAL_TTL_MIN
    # approved but never collected by an agent (offline): the approval lapses instead of firing hours later
    await db.update("remediation_actions", {"status": "eq.approved",
                                            "decided_at": f"lt.{(now - timedelta(minutes=APPROVAL_TTL_MIN)).isoformat()}"},
                    {"status": "expired"})
    # handed to the agent but no result came back
    try:
        await db.update("remediation_actions", {"status": "eq.sent", "sent_at": f"lt.{(now - timedelta(minutes=10)).isoformat()}"},
                        {"status": "failed", "output": "no result from the agent within 10 minutes"})
    except httpx.HTTPStatusError:  # before the run-once migration there is no sent_at column
        pass
