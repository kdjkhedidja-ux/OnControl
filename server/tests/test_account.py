"""Account deletion: wrong email refused; right email cancels Stripe, removes screenshots, sites, then the auth user."""
import asyncio, sys
sys.path.insert(0, '.')
from fastapi import HTTPException
import app.account as acc
import app.billing as billing

calls = []
async def fake_user(a): return {"id": "u1", "email": "Me@X.io"}
PROFILE = {"stripe_subscription_id": "sub_1", "plan_status": "active"}
STRIPE_FAIL = [None]
async def fake_select(t, p):
    if t == "profiles": return [dict(PROFILE)]
    return [{"id": "s1"}, {"id": "s2"}] if t == "sites" else [{"id": "c1", "site_id": "s1"}]
async def fake_delete(t, m): calls.append(("db", t, m["id"]))
class R:
    status_code = 200
class C:
    async def __aenter__(self): return self
    async def __aexit__(self, *a): pass
    async def request(self, method, url, **k): calls.append(("storage", k["json"]["prefixes"])); return R()
    async def delete(self, url, **k): calls.append(("auth", url.rsplit("/", 1)[1])); return R()
async def fake_stripe(method, path, data=None):
    calls.append(("stripe", method, path))
    if STRIPE_FAIL[0]: raise billing.StripeError(STRIPE_FAIL[0], None, "x")
    return {}
billing.stripe = fake_stripe
acc.require_user, acc.db.select, acc.db.delete = fake_user, fake_select, fake_delete
acc.httpx.AsyncClient = lambda **k: C()

async def main():
    try:
        await acc.delete_account(acc.DeleteIn(confirm_email="other@x.io"), "Bearer t"); assert False
    except HTTPException as e:
        assert e.status_code == 400 and not calls
    r = await acc.delete_account(acc.DeleteIn(confirm_email=" me@x.io "), "Bearer t")
    print(calls)
    assert calls == [("stripe", "DELETE", "subscriptions/sub_1"), ("storage", ["s1/c1/last.jpg"]), ("db", "sites", "eq.s1"), ("db", "sites", "eq.s2"), ("auth", "u1")] and r["sites"] == 2
    # Stripe refuses: nothing at all is deleted
    calls.clear(); STRIPE_FAIL[0] = "api_error"
    try:
        await acc.delete_account(acc.DeleteIn(confirm_email="me@x.io"), "Bearer t"); assert False
    except HTTPException as e:
        assert e.status_code == 502 and calls == [("stripe", "DELETE", "subscriptions/sub_1")]
    # Subscription already gone on Stripe's side: deletion goes on
    calls.clear(); STRIPE_FAIL[0] = "resource_missing"
    await acc.delete_account(acc.DeleteIn(confirm_email="me@x.io"), "Bearer t")
    assert calls[-1] == ("auth", "u1")
    # Already cancelled or never subscribed: Stripe is not called
    calls.clear(); STRIPE_FAIL[0] = None; PROFILE["plan_status"] = "canceled"
    await acc.delete_account(acc.DeleteIn(confirm_email="me@x.io"), "Bearer t")
    assert not any(c[0] == "stripe" for c in calls)
    print("account delete ✔")
asyncio.run(main())
