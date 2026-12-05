"""Stripe webhook: live/test secret separation, verified test events ignored, invalid input."""
import asyncio
import hashlib
import hmac
import json
import sys
import time

sys.path.insert(0, ".")

from fastapi import HTTPException

import app.billing as b
import app.config as config

config.STRIPE_WEBHOOK_SECRET = "whsec_live"
config.STRIPE_TEST_WEBHOOK_SECRET = "whsec_test"


class Req:
    def __init__(self, body: bytes):
        self.body_bytes = body

    async def body(self) -> bytes:
        return self.body_bytes


def sign(payload: bytes, secret: str) -> str:
    ts = int(time.time())
    sig = hmac.new(secret.encode(), f"{ts}.".encode() + payload, hashlib.sha256).hexdigest()
    return f"t={ts},v1={sig}"


def make_event(livemode=True, kind="customer.subscription.updated", obj=None) -> bytes:
    event = {
        "id": "evt_1",
        "type": kind,
        "livemode": livemode,
        "data": {"object": obj or {
            "id": "sub_1", "customer": "cus_1", "status": "active",
            "metadata": {"user_id": "u1"}, "items": {"data": []},
        }},
    }
    return json.dumps(event, separators=(",", ":")).encode()


calls = []


async def fake_apply(sub):
    calls.append(sub)


b.apply_subscription = fake_apply


async def post(payload: bytes, signature: str):
    return await b.webhook(Req(payload), stripe_signature=signature)


async def expect_400(payload: bytes, signature: str):
    try:
        await post(payload, signature)
    except HTTPException as e:
        assert e.status_code == 400
        return
    raise AssertionError("expected HTTP 400")


async def main():
    # Valid live event: live secret, processed.
    body = make_event(True)
    assert await post(body, sign(body, config.STRIPE_WEBHOOK_SECRET)) == {"received": True}
    assert calls, "live event must be processed"
    calls.clear()

    # Valid test event: test secret, acknowledged, never processed.
    body = make_event(False)
    assert await post(body, sign(body, config.STRIPE_TEST_WEBHOOK_SECRET)) == {"received": True, "ignored": True}
    assert not calls, "test event must not change profiles or subscriptions"

    # Test event signed with the live secret: rejected.
    body = make_event(False)
    await expect_400(body, sign(body, config.STRIPE_WEBHOOK_SECRET))
    assert not calls

    # Live event signed with the test secret: rejected.
    body = make_event(True)
    await expect_400(body, sign(body, config.STRIPE_TEST_WEBHOOK_SECRET))
    assert not calls

    # Invalid JSON payload.
    await expect_400(b"{not-json", "t=1,v1=0")

    # Missing livemode.
    body = json.dumps({"type": "customer.subscription.updated", "data": {"object": {}}}).encode()
    await expect_400(body, sign(body, config.STRIPE_TEST_WEBHOOK_SECRET))

    # Invalid livemode type (string).
    body = json.dumps({"type": "customer.subscription.updated", "livemode": "true", "data": {"object": {}}}).encode()
    await expect_400(body, sign(body, config.STRIPE_TEST_WEBHOOK_SECRET))

    # Invalid data object.
    body = json.dumps({"type": "customer.subscription.updated", "livemode": True, "data": []}).encode()
    await expect_400(body, sign(body, config.STRIPE_WEBHOOK_SECRET))

    # Bad signature.
    body = make_event(True)
    await expect_400(body, "t=1,v1=" + "0" * 64)

    print("stripe webhook ✔")


asyncio.run(main())
