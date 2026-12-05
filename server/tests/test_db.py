"""Supabase PostgREST RPC: void/204 responses must not be parsed as JSON."""
import asyncio
import sys

sys.path.insert(0, ".")

import httpx

from app import db


class FakeClient:
    def __init__(self, response):
        self.response = response

    async def post(self, *args, **kwargs):
        return self.response


async def call(response):
    db.client = lambda: FakeClient(response)
    return await db.rpc("test_fn", {"p_x": 1})


req = httpx.Request("POST", "http://test/rpc/test_fn")
assert asyncio.run(call(httpx.Response(204, request=req))) == []
assert asyncio.run(call(httpx.Response(200, content=b"", request=req))) == []
assert asyncio.run(call(httpx.Response(200, json=[{"ok": True}], request=req))) == [{"ok": True}]
assert asyncio.run(call(httpx.Response(200, json={"ok": True}, request=req))) == {"ok": True}
print("db rpc ✔")
