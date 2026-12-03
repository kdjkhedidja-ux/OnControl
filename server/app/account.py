"""Account self-service: permanent deletion of the signed-in user and everything they own."""
import logging

import httpx
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from . import config, db
from .agents import require_user

log = logging.getLogger("oncontrol.account")
router = APIRouter()


class DeleteIn(BaseModel):
    confirm_email: str


def _admin_headers() -> dict:
    return {"apikey": config.SUPABASE_SECRET_KEY, "Authorization": f"Bearer {config.SUPABASE_SECRET_KEY}"}


@router.post("/account/delete")
async def delete_account(body: DeleteIn, authorization: str | None = Header(None)):
    user = await require_user(authorization)
    if body.confirm_email.strip().lower() != (user.get("email") or "").lower():
        raise HTTPException(400, "email does not match")
    uid = user["id"]
    sites = await db.select("sites", {"owner_id": f"eq.{uid}", "select": "id"})
    site_ids = [s["id"] for s in sites]
    # 1. Failure screenshots (storage is not covered by database cascades)
    if site_ids:
        checks = await db.select("checks", {"site_id": f"in.({','.join(site_ids)})", "select": "id,site_id"})
        paths = [f"{c['site_id']}/{c['id']}/last.jpg" for c in checks]
        if paths:
            async with httpx.AsyncClient(timeout=20) as c:
                await c.request("DELETE", f"{config.SUPABASE_URL}/storage/v1/object/screenshots",
                                headers=_admin_headers(), json={"prefixes": paths})
    # 2. Sites: cascades to checks, results, incidents, agents, channels, policies, actions, drafts, audit
    for sid in site_ids:
        await db.delete("sites", {"id": f"eq.{sid}"})
    # 3. The user itself (cascades to the profile)
    async with httpx.AsyncClient(timeout=20) as c:
        r = await c.delete(f"{config.SUPABASE_URL}/auth/v1/admin/users/{uid}", headers=_admin_headers())
    if r.status_code >= 300:
        log.error("auth user delete failed: %s", r.status_code)
        raise HTTPException(502, "could not delete the account; contact support@oncontrol.app")
    log.info("account deleted (%d sites)", len(site_ids))
    return {"deleted": True, "sites": len(site_ids)}
