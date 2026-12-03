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


async def _cancel_subscription(uid: str) -> None:
    """Cancel the Stripe subscription immediately. If Stripe can't confirm it, the deletion stops here."""
    from . import billing
    rows = await db.select("profiles", {"id": f"eq.{uid}", "select": "stripe_subscription_id,plan_status"})
    sub = rows[0].get("stripe_subscription_id") if rows else None
    if not sub or rows[0].get("plan_status") == "canceled":
        return
    try:
        await billing.stripe("DELETE", f"subscriptions/{sub}")
    except billing.StripeError as e:
        if (e.detail or {}).get("code") != "resource_missing":  # already gone is fine
            raise HTTPException(502, "could not cancel the subscription; nothing was deleted. Contact support@oncontrol.app")
    log.info("subscription cancelled before account deletion")


@router.post("/account/delete")
async def delete_account(body: DeleteIn, authorization: str | None = Header(None)):
    user = await require_user(authorization)
    if body.confirm_email.strip().lower() != (user.get("email") or "").lower():
        raise HTTPException(400, "email does not match")
    uid = user["id"]
    # 0. Stop billing first: a deleted account must never be charged again.
    await _cancel_subscription(uid)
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
