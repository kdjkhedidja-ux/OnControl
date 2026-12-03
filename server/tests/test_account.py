"""Account deletion: wrong email refused; right email removes screenshots, sites, then the auth user."""
import asyncio, sys
sys.path.insert(0, '.')
from fastapi import HTTPException
import app.account as acc

calls = []
async def fake_user(a): return {"id": "u1", "email": "Me@X.io"}
async def fake_select(t, p):
    return [{"id": "s1"}, {"id": "s2"}] if t == "sites" else [{"id": "c1", "site_id": "s1"}]
async def fake_delete(t, m): calls.append(("db", t, m["id"]))
class R:
    status_code = 200
class C:
    async def __aenter__(self): return self
    async def __aexit__(self, *a): pass
    async def request(self, method, url, **k): calls.append(("storage", k["json"]["prefixes"])); return R()
    async def delete(self, url, **k): calls.append(("auth", url.rsplit("/", 1)[1])); return R()
acc.require_user, acc.db.select, acc.db.delete = fake_user, fake_select, fake_delete
acc.httpx.AsyncClient = lambda **k: C()

async def main():
    try:
        await acc.delete_account(acc.DeleteIn(confirm_email="other@x.io"), "Bearer t"); assert False
    except HTTPException as e:
        assert e.status_code == 400 and not calls
    r = await acc.delete_account(acc.DeleteIn(confirm_email=" me@x.io "), "Bearer t")
    print(calls)
    assert calls == [("storage", ["s1/c1/last.jpg"]), ("db", "sites", "eq.s1"), ("db", "sites", "eq.s2"), ("auth", "u1")] and r["sites"] == 2
    print("account delete ✔")
asyncio.run(main())
