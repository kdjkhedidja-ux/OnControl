"""A one-time enrollment token really works once, even with simultaneous requests: the token is
consumed by a single conditional UPDATE, so only one request can win it."""
import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import tests.test_flow as F
from app import agents, db

tok = F.c.post("/sites/site-1/enrollment-token", headers={"Authorization": "Bearer good"}).json()["token"]
calls = []
real_update = db.update
async def tracking_update(table, params, values, **kw):
    calls.append((table, dict(params)))
    await asyncio.sleep(0.05)          # widen the race window: both requests are in flight together
    return await real_update(table, params, values, **kw)
db.update = tracking_update

async def race():
    return await asyncio.gather(*[agents.enroll(agents.EnrollIn(token=tok, hostname=f"h{i}")) for i in range(5)],
                                return_exceptions=True)
before = len(F.S["agents"])
res = asyncio.run(race())
db.update = real_update
ok = [r for r in res if isinstance(r, dict)]
assert len(ok) == 1 and len(F.S["agents"]) == before + 1, res
assert all(getattr(r, "status_code", None) == 401 for r in res if not isinstance(r, dict))
# the token is consumed by a conditional update (used_at IS NULL), not a read-then-write
assert all(t == "agent_enrollments" and p.get("used_at") == "is.null" for t, p in calls if t == "agent_enrollments")
print("enrollment token is single-use under concurrency ✔")
