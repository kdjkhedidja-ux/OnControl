"""Subscriptions with Stripe: Checkout to subscribe, Customer Portal to change or cancel, a signed webhook to
apply the plan. The plan lives in profiles.plan; the database enforces its limits (see migration 'plans')."""
import hashlib
import hmac
import json
import logging
import time
from datetime import datetime, timezone
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel

from . import config, db
from .agents import require_user

log = logging.getLogger("oncontrol.billing")
router = APIRouter()
PAID = ("starter", "pro", "business")
ACTIVE = {"active", "trialing", "past_due"}   # past_due keeps the plan while Stripe retries the card


INTERVALS = {"month": "", "year": "_YEARLY"}


def price_ids(interval: str = "month") -> dict[str, str]:
    suffix = INTERVALS.get(interval, "")
    return {p: v for p in PAID if (v := getattr(config, f"STRIPE_PRICE_{p.upper()}{suffix}", ""))}


def plan_of_price(price_id: str | None) -> str | None:
    return next((p for iv in INTERVALS for p, pid in price_ids(iv).items() if pid == price_id), None)


def _flat(data: dict, prefix: str = "") -> list[tuple[str, str]]:
    """Stripe's form encoding: a[b][0][c]=v."""
    out = []
    for k, v in data.items():
        key = f"{prefix}[{k}]" if prefix else k
        if isinstance(v, dict):
            out += _flat(v, key)
        elif isinstance(v, list):
            for i, item in enumerate(v):
                out += _flat(item, f"{key}[{i}]") if isinstance(item, dict) else [(f"{key}[{i}]", str(item))]
        elif v is not None:
            out.append((key, str(v).lower() if isinstance(v, bool) else str(v)))
    return out


class StripeError(HTTPException):
    """Carries Stripe's own explanation to the owner's screen (no secrets: Stripe never echoes keys in errors)."""
    def __init__(self, code: str | None, param: str | None, message: str | None = None):
        super().__init__(502, {"error": "payment provider error", "code": code, "param": param,
                               "reason": (message or "")[:300]})
        self.code, self.param = code, param


async def stripe(method: str, path: str, data: dict | None = None) -> dict:
    if not config.STRIPE_SECRET_KEY:
        raise HTTPException(503, "billing not configured")
    pairs = _flat(data or {})
    try:
        async with httpx.AsyncClient(timeout=30) as c:
            if method == "GET":
                r = await c.get(f"https://api.stripe.com/v1/{path}", params=pairs, auth=(config.STRIPE_SECRET_KEY, ""))
            else:  # Stripe wants form encoding; send it as bytes (httpx refuses a list of pairs as `data` in async mode)
                r = await c.request(method, f"https://api.stripe.com/v1/{path}", content=urlencode(pairs).encode(),
                                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                                    auth=(config.STRIPE_SECRET_KEY, ""))
        body = r.json()
    except (httpx.HTTPError, ValueError) as e:
        log.warning("stripe %s %s failed: %s", method, path, type(e).__name__)
        raise HTTPException(502, "payment provider error")
    if r.status_code >= 300:
        err = body.get("error", {})
        log.warning("stripe %s %s -> %s %s %s: %s", method, path, r.status_code, err.get("code"), err.get("param"),
                    (err.get("message") or "")[:200])
        raise StripeError(err.get("code"), err.get("param"), err.get("message"))
    return body


async def _profile(uid: str) -> dict:
    rows = await db.select("profiles", {"id": f"eq.{uid}", "select": "id,plan,plan_status,stripe_customer_id,stripe_subscription_id"})
    if not rows:
        raise HTTPException(404, "profile not found")
    return rows[0]


async def _customer(user: dict, prof: dict) -> str:
    if prof.get("stripe_customer_id"):
        return prof["stripe_customer_id"]
    cust = await stripe("POST", "customers", {"email": user.get("email"), "metadata": {"user_id": user["id"]}})
    await db.update("profiles", {"id": f"eq.{user['id']}"}, {"stripe_customer_id": cust["id"]})
    return cust["id"]


class CheckoutIn(BaseModel):
    plan: str
    interval: str = "month"


@router.post("/billing/checkout")
async def checkout(body: CheckoutIn, authorization: str | None = Header(None)):
    user = await require_user(authorization)
    price = price_ids(body.interval if body.interval in INTERVALS else "month").get(body.plan)
    if not price:
        raise HTTPException(400, "unknown plan")
    prof = await _profile(user["id"])
    try:
        return await _checkout(user, prof, body.plan, price)
    except StripeError as e:
        if e.code == "resource_missing" and e.param == "customer" and prof.get("stripe_customer_id"):
            # Stored customer belongs to another Stripe account or was deleted: start over with a fresh one
            await db.update("profiles", {"id": f"eq.{user['id']}"}, {"stripe_customer_id": None})
            return await _checkout(user, {**prof, "stripe_customer_id": None}, body.plan, price)
        raise


async def _checkout(user: dict, prof: dict, plan: str, price: str) -> dict:
    customer = await _customer(user, prof)
    if prof.get("stripe_subscription_id") and prof.get("plan_status") in ACTIVE:
        # Already subscribed: plan changes, proration and cancellation happen in Stripe's portal
        portal = await stripe("POST", "billing_portal/sessions", {"customer": customer, "return_url": f"{config.APP_URL}/dashboard/billing"})
        return {"url": portal["url"]}
    session = await stripe("POST", "checkout/sessions", {
        "mode": "subscription", "customer": customer, "client_reference_id": user["id"],
        "line_items": [{"price": price, "quantity": 1}], "allow_promotion_codes": True,
        "subscription_data": {"metadata": {"user_id": user["id"], "plan": plan}},
        "success_url": f"{config.APP_URL}/dashboard/billing?status=success",
        "cancel_url": f"{config.APP_URL}/dashboard/billing?status=cancelled",
    })
    return {"url": session["url"]}


@router.post("/billing/portal")
async def portal(authorization: str | None = Header(None)):
    user = await require_user(authorization)
    prof = await _profile(user["id"])
    if not prof.get("stripe_customer_id"):
        raise HTTPException(400, "no subscription yet")
    s = await stripe("POST", "billing_portal/sessions", {"customer": prof["stripe_customer_id"], "return_url": f"{config.APP_URL}/dashboard/billing"})
    return {"url": s["url"]}


def verify_signature(payload: bytes, header: str | None, secret: str, tolerance: int = 300) -> bool:
    if not header or not secret:
        return False
    parts = dict(p.split("=", 1) for p in header.split(",") if "=" in p)
    sigs = [p.split("=", 1)[1] for p in header.split(",") if p.startswith("v1=")]
    try:
        ts = int(parts.get("t", "0"))
    except ValueError:
        return False
    if abs(time.time() - ts) > tolerance:
        return False
    expected = hmac.new(secret.encode(), f"{ts}.".encode() + payload, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(expected, s) for s in sigs)


def _period_end(sub: dict) -> str | None:
    end = sub.get("current_period_end") or next((i.get("current_period_end") for i in sub.get("items", {}).get("data", [])
                                                 if i.get("current_period_end")), None)
    return datetime.fromtimestamp(end, timezone.utc).isoformat() if end else None


async def apply_subscription(sub: dict):
    """Set the owner's plan from a Stripe subscription object, then pause what a lower plan no longer allows."""
    uid = (sub.get("metadata") or {}).get("user_id")
    if not uid:
        rows = await db.select("profiles", {"stripe_customer_id": f"eq.{sub.get('customer')}", "select": "id"})
        uid = rows[0]["id"] if rows else None
    if not uid:
        log.warning("subscription %s has no matching user", sub.get("id"))
        return
    items = sub.get("items", {}).get("data", [])
    plan = plan_of_price(items[0]["price"]["id"]) if items else None
    status = sub.get("status")
    new_plan = plan if (plan and status in ACTIVE) else "free"
    await db.update("profiles", {"id": f"eq.{uid}"}, {
        "plan": new_plan, "plan_status": status, "plan_renews_at": _period_end(sub) if new_plan != "free" else None,
        "plan_interval": (items[0]["price"].get("recurring") or {}).get("interval") if items and new_plan != "free" else None,
        "plan_cancels_at_period_end": bool(sub.get("cancel_at_period_end") or sub.get("cancel_at")) and new_plan != "free",
        "stripe_customer_id": sub.get("customer"),
        "stripe_subscription_id": sub.get("id") if new_plan != "free" else None,
    })
    await db.rpc("apply_plan_limits", {"p_user": uid})
    await db.audit(None, "stripe", "plan.changed", {"user": uid, "plan": new_plan, "status": status})
    log.info("plan for %s -> %s (%s)", uid, new_plan, status)


@router.post("/stripe/webhook")
async def webhook(request: Request, stripe_signature: str | None = Header(None)):
    payload = await request.body()
    try:
        event = json.loads(payload)
    except (UnicodeDecodeError, ValueError):
        raise HTTPException(400, "invalid payload")
    if not isinstance(event, dict):
        raise HTTPException(400, "invalid payload")

    livemode = event.get("livemode")
    if not isinstance(livemode, bool):
        raise HTTPException(400, "invalid event")

    data = event.get("data")
    obj = data.get("object") if isinstance(data, dict) else None
    if not isinstance(obj, dict) or not isinstance(event.get("type"), str):
        raise HTTPException(400, "invalid event")

    # Choose the secret from the event mode only after parsing; the payload is still
    # untrusted until its Stripe signature is verified below.
    secret = config.STRIPE_WEBHOOK_SECRET if livemode else config.STRIPE_TEST_WEBHOOK_SECRET
    if not verify_signature(payload, stripe_signature, secret):
        raise HTTPException(400, "bad signature")

    # Verified test events are acknowledged and deliberately ignored: they must never
    # change a real profile or subscription in production.
    if not livemode:
        log.info("ignored verified Stripe test webhook")
        return {"received": True, "ignored": True}

    kind = event["type"]
    if kind in ("customer.subscription.created", "customer.subscription.updated", "customer.subscription.deleted"):
        await apply_subscription(obj)
    elif kind == "checkout.session.completed" and obj.get("subscription"):
        await apply_subscription(await stripe("GET", f"subscriptions/{obj['subscription']}"))
    return {"received": True}
