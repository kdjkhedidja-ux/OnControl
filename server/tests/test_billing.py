"""Billing: Stripe form encoding, webhook signature, subscription → plan (and downgrade → free)."""
import asyncio, hashlib, hmac, json, sys, time
sys.path.insert(0, '.')
import app.billing as b
import app.config as config

assert b._flat({"mode": "subscription", "line_items": [{"price": "p1", "quantity": 1}], "subscription_data": {"metadata": {"user_id": "u"}}, "x": True}) == [
    ("mode", "subscription"), ("line_items[0][price]", "p1"), ("line_items[0][quantity]", "1"),
    ("subscription_data[metadata][user_id]", "u"), ("x", "true")]

secret = "whsec_test"
body = b'{"type":"customer.subscription.updated"}'
ts = int(time.time())
sig = hmac.new(secret.encode(), f"{ts}.".encode() + body, hashlib.sha256).hexdigest()
assert b.verify_signature(body, f"t={ts},v1={sig}", secret)
assert not b.verify_signature(body, f"t={ts},v1={'0' * 64}", secret)
assert not b.verify_signature(body, f"t={ts - 1000},v1={sig}", secret)        # replayed / too old
assert not b.verify_signature(body + b" ", f"t={ts},v1={sig}", secret)        # tampered

config.STRIPE_PRICE_STARTER, config.STRIPE_PRICE_PRO, config.STRIPE_PRICE_BUSINESS = "price_s", "price_p", "price_b"
config.STRIPE_PRICE_PRO_YEARLY = "price_py"
assert b.plan_of_price("price_py") == "pro" and b.price_ids("year") == {"pro": "price_py"} and b.price_ids("month")["starter"] == "price_s"
calls = []
async def update(t, m, v): calls.append(("update", t, v))
async def rpc(fn, a): calls.append(("rpc", fn, a))
async def audit(*a): pass
async def select(t, p): return [{"id": "u1"}]
b.db.update, b.db.rpc, b.db.audit, b.db.select = update, rpc, audit, select

def sub(price, status):
    return {"id": "sub_1", "customer": "cus_1", "status": status, "metadata": {"user_id": "u1"},
            "items": {"data": [{"price": {"id": price}, "current_period_end": 1798000000}]}}

async def main():
    await b.apply_subscription(sub("price_p", "active"))
    assert calls[0][2]["plan"] == "pro" and calls[0][2]["stripe_subscription_id"] == "sub_1" and calls[1] == ("rpc", "apply_plan_limits", {"p_user": "u1"})
    assert calls[0][2]["plan_cancels_at_period_end"] is False
    calls.clear(); s2 = sub("price_p", "active"); s2["cancel_at_period_end"] = True; await b.apply_subscription(s2)
    assert calls[0][2]["plan"] == "pro" and calls[0][2]["plan_cancels_at_period_end"] is True   # still Pro until the end
    calls.clear(); await b.apply_subscription(sub("price_b", "past_due"))
    assert calls[0][2]["plan"] == "business"                  # card being retried: keep the plan
    calls.clear(); await b.apply_subscription(sub("price_b", "canceled"))
    assert calls[0][2]["plan"] == "free" and calls[0][2]["stripe_subscription_id"] is None
    calls.clear(); s = sub("price_s", "active"); s["metadata"] = {}
    await b.apply_subscription(s)                             # found through the customer id
    assert calls[0][2]["plan"] == "starter"
    print("billing ✔")
asyncio.run(main())

# The real HTTP call, through httpx's transport (this is where the production bug was)
import httpx
from urllib.parse import parse_qsl
seen = []
def handler(req):
    seen.append((req.method, req.url.path, dict(parse_qsl(req.content.decode())) if req.content else dict(req.url.params), req.headers.get("authorization")))
    return httpx.Response(200, json={"id": "cus_1", "url": "https://checkout.stripe.test/x"})
orig = httpx.AsyncClient
b.httpx.AsyncClient = lambda **k: orig(transport=httpx.MockTransport(handler), **k)
config.STRIPE_SECRET_KEY = "sk_test_x"
async def http():
    await b.stripe("POST", "checkout/sessions", {"mode": "subscription", "line_items": [{"price": "price_p", "quantity": 1}], "subscription_data": {"metadata": {"user_id": "u1"}}})
    await b.stripe("GET", "subscriptions/sub_1")
    m, path, form, auth = seen[0]
    assert m == "POST" and path == "/v1/checkout/sessions" and form["line_items[0][price]"] == "price_p" and form["subscription_data[metadata][user_id]"] == "u1" and auth.startswith("Basic ")
    assert seen[1][0] == "GET" and seen[1][1] == "/v1/subscriptions/sub_1"
    print("stripe http ✔")
asyncio.run(http())
