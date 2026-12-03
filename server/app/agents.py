"""Agent enrollment, heartbeat and remediation hand-off."""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from . import config, db, incidents
from . import redact

router = APIRouter()
APPROVAL_TTL_MIN = 15   # an approval not picked up by the agent within this time is void
AGENT_KINDS = {"service", "tool", "resource"}


def sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def now_iso():
    return datetime.now(timezone.utc).isoformat()


async def require_user(authorization: str | None) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "missing token")
    user = await db.auth_user(authorization[7:])
    if not user:
        raise HTTPException(401, "invalid token")
    return user


async def require_agent(authorization: str | None) -> dict:
    # Authorization: Bearer <agent_id>.<key>
    if not authorization or not authorization.startswith("Bearer ") or "." not in authorization:
        raise HTTPException(401, "missing agent credentials")
    agent_id, key = authorization[7:].split(".", 1)
    rows = await db.select("agent_secrets", {"agent_id": f"eq.{agent_id}", "select": "key_hash,agents(*)"})
    if not rows or not hmac.compare_digest(rows[0]["key_hash"], sha(key)):
        raise HTTPException(401, "invalid agent credentials")
    agent = rows[0]["agents"]
    if agent["status"] == "revoked":
        raise HTTPException(403, "agent revoked")
    return agent


# ---------- customer: create a one-time install token ----------
@router.post("/sites/{site_id}/enrollment-token")
async def create_token(site_id: str, authorization: str | None = Header(None)):
    user = await require_user(authorization)
    site = await db.select("sites", {"id": f"eq.{site_id}", "owner_id": f"eq.{user['id']}", "select": "id"})
    if not site:
        raise HTTPException(404, "site not found")
    token = "oce_" + secrets.token_urlsafe(24)
    await db.insert("agent_enrollments", {"site_id": site_id, "token_hash": sha(token)}, returning=False)
    await db.audit(site_id, f"user:{user['id']}", "agent.token_created")
    # run as the normal user: bootstrap.sh (website) verifies the installer's signature, then asks for sudo
    return {"token": token, "expires_in": 3600,
            "install": f"curl -fsSL {config.APP_URL}/bootstrap.sh | bash -s {token}"}


# ---------- agent: enroll ----------
class EnrollIn(BaseModel):
    token: str
    hostname: str | None = None
    version: str | None = None


@router.post("/agent/enroll")
async def enroll(body: EnrollIn):
    # One atomic UPDATE ... WHERE used_at IS NULL: of two simultaneous requests with the same token,
    # the database lets exactly one change the row; the other gets nothing back and is refused.
    rows = await db.update("agent_enrollments", {"token_hash": f"eq.{sha(body.token)}", "used_at": "is.null",
                                                 "expires_at": f"gt.{now_iso()}"}, {"used_at": now_iso()})
    if not rows:
        raise HTTPException(401, "token invalid, used or expired")
    enr = rows[0]
    agent = (await db.insert("agents", {"site_id": enr["site_id"], "hostname": body.hostname,
                                        "version": body.version, "status": "online",
                                        "last_seen_at": now_iso()}))[0]
    key = secrets.token_urlsafe(32)
    await db.insert("agent_secrets", {"agent_id": agent["id"], "key_hash": sha(key)}, returning=False)
    await db.audit(enr["site_id"], f"agent:{agent['id']}", "agent.enrolled", {"hostname": body.hostname})
    return {"agent_id": agent["id"], "key": key, "heartbeat_seconds": 60}


# ---------- agent: heartbeat ----------
class Result(BaseModel):
    kind: str
    name: str = Field(max_length=120)
    ok: bool
    detail: str | None = Field(None, max_length=4000)
    data: dict | None = None


class HeartbeatIn(BaseModel):
    results: list[Result] = Field([], max_length=200)
    version: str | None = Field(None, max_length=32)
    actions: dict[str, str] | None = Field(None, max_length=50)  # the agent's LOCAL allowlist (id -> command)


@router.post("/agent/heartbeat")
async def heartbeat(body: HeartbeatIn, authorization: str | None = Header(None)):
    agent = await require_agent(authorization)
    site = (await db.select("sites", {"id": f"eq.{agent['site_id']}", "select": "id,name,url"}))[0]
    was_offline = agent["status"] == "offline"
    upd = {"status": "online", "last_seen_at": now_iso(), "version": body.version or agent.get("version")}
    if body.actions is not None:
        upd["actions"] = {k[:64]: v[:300] for k, v in list(body.actions.items())[:50]}
    await db.update("agents", {"id": f"eq.{agent['id']}"}, upd)
    if was_offline:
        await db.audit(site["id"], f"agent:{agent['id']}", "agent.online")

    # agent checks belong to the server that reports them (two servers can both run "nginx")
    existing = {(c["kind"], c["name"]): c for c in await db.select(
        "checks", {"site_id": f"eq.{site['id']}", "agent_id": f"eq.{agent['id']}", "kind": "in.(service,tool,resource)", "select": "*"})}
    for r in body.results[:200]:
        if r.kind not in AGENT_KINDS:
            continue
        check = existing.get((r.kind, r.name))
        if not check:
            check = (await db.insert("checks", {"site_id": site["id"], "agent_id": agent["id"], "kind": r.kind,
                                                "name": r.name, "interval_seconds": 60}))[0]
            existing[(r.kind, r.name)] = check
        if check["enabled"]:
            # server logs can hold passwords or tokens: mask them before they are stored or shown to the AI
            res = r.model_dump()
            res["detail"] = redact.text(res.get("detail") or "")
            if isinstance(res.get("data"), dict) and isinstance(res["data"].get("logs"), str):
                res["data"] = {**res["data"], "logs": redact.text(res["data"]["logs"])}
            await incidents.record(site, check, res)

    # Approved remediation actions -> hand to agent (it only runs ones in its local allowlist)
    # Each approved action is handed over exactly once: the update only succeeds for rows still 'approved',
    # so two heartbeats can never both receive it. Approvals older than APPROVAL_TTL are not delivered.
    fresh = (datetime.now(timezone.utc) - timedelta(minutes=APPROVAL_TTL_MIN)).isoformat()
    match = {"site_id": f"eq.{site['id']}", "target_agent_id": f"eq.{agent['id']}", "status": "eq.approved", "decided_at": f"gt.{fresh}"}
    try:
        sent = await db.update("remediation_actions", match, {"status": "sent", "sent_at": now_iso()})
    except httpx.HTTPStatusError:  # database not migrated yet ('sent' unknown): old behaviour, the agent still runs once
        sent = await db.select("remediation_actions", {**match, "select": "id,action_id,decided_at"})
    commands = [{"id": a["id"], "action_id": a["action_id"],
                 "expires_at": (datetime.fromisoformat(a.get("decided_at") or now_iso()) + timedelta(minutes=APPROVAL_TTL_MIN)).isoformat()}
                for a in sent]
    return {"ok": True, "commands": commands}


class ActionResultIn(BaseModel):
    id: str
    success: bool
    output: str | None = None


@router.post("/agent/action-result")
async def action_result(body: ActionResultIn, authorization: str | None = Header(None)):
    agent = await require_agent(authorization)
    rows = await db.update("remediation_actions",
                           {"id": f"eq.{body.id}", "site_id": f"eq.{agent['site_id']}", "target_agent_id": f"eq.{agent['id']}", "status": "in.(sent,approved)"},
                           {"status": "executed" if body.success else "failed",
                            "executed_at": now_iso(), "output": (body.output or "")[:2000]})
    if not rows:
        raise HTTPException(404, "action not found")
    await db.audit(agent["site_id"], f"agent:{agent['id']}", "action.executed",
                   {"action": rows[0]["action_id"], "success": body.success})
    site = (await db.select("sites", {"id": f"eq.{agent['site_id']}", "select": "id,name,url"}))[0]
    from . import alerts
    await alerts.notify_action(site, rows[0], "executed" if body.success else "failed")
    return {"ok": True}


# ---------- customer: approve / reject from the dashboard ----------
class DecisionIn(BaseModel):
    approve: bool


@router.post("/actions/{action_id}/decision")
async def decision(action_id: str, body: DecisionIn, authorization: str | None = Header(None)):
    user = await require_user(authorization)
    rows = await db.select("remediation_actions", {"id": f"eq.{action_id}", "select": "id,site_id,sites(owner_id)"})
    if not rows or (rows[0].get("sites") or {}).get("owner_id") != user["id"]:
        raise HTTPException(404, "action not found")
    from . import remediation
    row = await remediation.decide(action_id, body.approve, "dashboard", user["id"])
    if not row:
        raise HTTPException(409, "action is no longer pending")
    return {"ok": True, "status": row["status"]}


# ---------- customer: run an allowlisted fix manually from the dashboard ----------
class RunIn(BaseModel):
    action_id: str = Field(max_length=64)
    agent_id: str | None = Field(default=None, max_length=64)


@router.post("/sites/{site_id}/actions")
async def run_action(site_id: str, body: RunIn, authorization: str | None = Header(None)):
    user = await require_user(authorization)
    site = await db.select("sites", {"id": f"eq.{site_id}", "owner_id": f"eq.{user['id']}", "select": "id"})
    if not site:
        raise HTTPException(404, "site not found")
    agents = await db.select("agents", {"site_id": f"eq.{site_id}", "status": "eq.online", "select": "id,actions"})
    candidates = [a for a in agents if body.action_id in (a.get("actions") or {})
                  and (body.agent_id is None or a["id"] == body.agent_id)]
    if not candidates:
        raise HTTPException(400, "action not available on that server")
    if len(candidates) > 1:  # several servers offer it: the owner must say which one
        raise HTTPException(400, "choose the server")
    target = candidates[0]["id"]
    from datetime import timedelta
    since = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    recent = await db.select("remediation_actions", {"site_id": f"eq.{site_id}", "requested_at": f"gt.{since}", "select": "id"})
    if len(recent) >= 20:
        raise HTTPException(429, "too many actions this hour")
    row = (await db.insert("remediation_actions", {
        "site_id": site_id, "target_agent_id": target, "action_id": body.action_id, "status": "approved", "reason": "manual",
        "decided_by": user["id"], "decided_at": now_iso(), "decided_via": "dashboard"}))[0]
    await db.audit(site_id, f"user:{user['id']}", "action.manual", {"action": body.action_id})
    return {"ok": True, "id": row["id"]}
