"""Size limits, rate limits and CORS on the public API."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.update(SUPABASE_URL="http://fake", SUPABASE_SECRET_KEY="x", ENABLE_SCHEDULER="0")
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from app import limits, main

# a tiny app behind the same middleware, with a fake clock
t = [0.0]
inner = FastAPI()
@inner.post("/{path:path}")
async def echo(path: str, request: Request):
    return {"n": len(await request.body())}
app = limits.Limits(inner, clock=lambda: t[0])
c = TestClient(app)
AG = {"Authorization": "Bearer agent1.secretkey"}

# body size: announced and streamed
assert c.post("/agent/enroll", content=b"x" * 1000).status_code == 200
assert c.post("/agent/enroll", content=b"x" * (17 * 1024)).status_code == 413
def chunks():
    for _ in range(40):
        yield b"x" * 1024
assert c.post("/agent/enroll", content=chunks()).status_code == 413, "streamed bodies without Content-Length are counted"
assert c.post("/agent/heartbeat", content=b"x" * 500_000, headers=AG).status_code == 200

# rate: heartbeat 12/min per agent, other agents unaffected, window slides
t[0] = 1000
codes = [c.post("/agent/heartbeat", json={}, headers=AG).status_code for _ in range(13)]
assert codes[:12] == [200] * 12 and codes[12] == 429, codes
assert c.post("/agent/heartbeat", json={}, headers={"Authorization": "Bearer agent2.k"}).status_code == 200
r = c.post("/agent/heartbeat", json={}, headers=AG); assert r.headers["retry-after"] == "60"
t[0] = 1061
assert c.post("/agent/heartbeat", json={}, headers=AG).status_code == 200

# journey drafts live under /sites/<id>/journeys/ and get their own strict limit (10/min)
t[0] = 2000
U = {"Authorization": "Bearer eyJ.payload.sig-user-1"}
codes = [c.post("/sites/abc/journeys/draft", json={}, headers=U).status_code for _ in range(11)]
assert codes[-1] == 429 and codes[:10] == [200] * 10, codes
assert limits.rule_for("/sites/abc/journeys/draft")[2] == 10 and limits.rule_for("/sites/abc/actions")[2] == 30

# by IP when there is no token, honouring the proxy header
t[0] = 3000
codes = [c.post("/whatever", json={}, headers={"x-forwarded-for": "9.9.9.9"}).status_code for _ in range(121)]
assert codes[-1] == 429 and c.post("/whatever", json={}, headers={"x-forwarded-for": "8.8.8.8"}).status_code == 200

# the real app: CORS only for OnControl origins; heartbeat payload sizes bounded by the model
real = TestClient(main.app)
ok = real.options("/account/delete", headers={"Origin": "https://oncontrol.app", "Access-Control-Request-Method": "POST"})
bad = real.options("/account/delete", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
assert ok.headers.get("access-control-allow-origin") == "https://oncontrol.app"
assert "access-control-allow-origin" not in bad.headers
from app.agents import HeartbeatIn
from pydantic import ValidationError
for bad_body in ({"results": [{"kind": "x", "name": "n", "ok": True}] * 201},
                 {"actions": {str(i): "true" for i in range(51)}},
                 {"results": [{"kind": "x", "name": "n", "ok": True, "detail": "d" * 4001}]}):
    try:
        HeartbeatIn(**bad_body); raise AssertionError("accepted " + str(list(bad_body)))
    except ValidationError:
        pass
print("limits, CORS and payload bounds ✔")
