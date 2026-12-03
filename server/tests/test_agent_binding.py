"""Two servers on one site: a repair is delivered only to the server that reported the failure,
only that server can report its result, and a manual run must name the server when several offer it."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import tests.test_flow as F
from app import remediation, agents
c, S = F.c, F.S
S["remediation_policies"] = [{"site_id": "site-1", "mode": "auto", "max_actions_per_hour": 50}]
S["remediation_actions"].clear(); S["incidents"].clear()

def enroll(name):
    tok = c.post("/sites/site-1/enrollment-token", headers={"Authorization": "Bearer good"}).json()["token"]
    en = c.post("/agent/enroll", json={"token": tok, "hostname": name}).json()
    return en["agent_id"], {"Authorization": f"Bearer {en['agent_id']}.{en['key']}"}
ACT = {"restart_nginx": "systemctl restart nginx"}
A, auth_a = enroll("server-a"); B, auth_b = enroll("server-b")
for au in (auth_a, auth_b):
    c.post("/agent/heartbeat", json={"results": [{"kind": "service", "name": "nginx", "ok": True}], "actions": ACT}, headers=au)
nginx_checks = [x for x in S["checks"] if x["name"] == "nginx" and x.get("agent_id") in (A, B)]
assert {x["agent_id"] for x in nginx_checks} == {A, B}, "each server has its own nginx check"

async def ai(*a, **k): return {"action": "restart_nginx", "reason": "nginx inactive"}
remediation.ask_ai = ai
# nginx fails on A only -> auto repair targets A
first = c.post("/agent/heartbeat", json={"results": [{"kind": "service", "name": "nginx", "ok": False, "detail": "inactive"}], "actions": ACT}, headers=auth_a).json()
act = S["remediation_actions"][-1]
assert act["target_agent_id"] == A, act
# B asks first: gets nothing, and cannot report a result for A's action
assert c.post("/agent/heartbeat", json={"results": [], "actions": ACT}, headers=auth_b).json()["commands"] == []
r = c.post("/agent/action-result", json={"id": act["id"], "success": True, "output": "fake"}, headers=auth_b)
assert r.status_code >= 400 and act["status"] in ("approved", "sent") and act.get("output") is None, (r.status_code, act)
# A received it (auto mode hands it over in the same heartbeat that reported the failure)
assert [x["id"] for x in first["commands"]] == [act["id"]]
assert c.post("/agent/action-result", json={"id": act["id"], "success": True, "output": "done"}, headers=auth_a).status_code == 200
# manual run: both servers offer restart_nginx -> must choose; then it goes only to the chosen one
g = {"Authorization": "Bearer good"}
assert c.post("/sites/site-1/actions", json={"action_id": "restart_nginx"}, headers=g).status_code == 400
assert c.post("/sites/site-1/actions", json={"action_id": "restart_nginx", "agent_id": B}, headers=g).status_code == 200
assert S["remediation_actions"][-1]["target_agent_id"] == B
assert c.post("/agent/heartbeat", json={"results": [], "actions": ACT}, headers=auth_a).json()["commands"] == []
assert len(c.post("/agent/heartbeat", json={"results": [], "actions": ACT}, headers=auth_b).json()["commands"]) == 1
print("repairs bound to the server that needs them ✔")
