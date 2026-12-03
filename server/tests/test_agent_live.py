import os, sys, threading, time, json, subprocess, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import tests.test_flow as F            # sets up fakes + seeds site-1
import uvicorn
from app import main, agents
srv = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=8811, log_level="warning"))
threading.Thread(target=srv.run, daemon=True).start(); time.sleep(1.5)

import urllib.request
sh = urllib.request.urlopen("http://127.0.0.1:8811/install.sh").read().decode()
assert "API=\"http://127.0.0.1:8811\"" in sh; print("install.sh served with API url ✔")

tok = F.c.post("/sites/site-1/enrollment-token", headers={"Authorization": "Bearer good"}).json()["token"]
d = tempfile.mkdtemp()
src = open("agent_dist/oncontrol_agent.py").read().replace('CONF_DIR = "/etc/oncontrol"', f'CONF_DIR = "{d}"').replace('STATE_DIR = "/var/lib/oncontrol"', f'STATE_DIR = "{d}"')\
    .replace("    if os.geteuid() == 0:  # legacy root install", "    if True:  # test copy: run directly (the sudo runner path is covered by test_agent_privileges)")
src = src.replace("time.sleep(60)", "raise SystemExit(0)")  # one heartbeat only
open(f"{d}/agent.py", "w").write(src)
print(subprocess.run([sys.executable, f"{d}/agent.py", "enroll", "http://127.0.0.1:8811", tok], capture_output=True, text=True).stdout.strip())
assert json.load(open(f"{d}/actions.json"))["restart_nginx"]

# queue one allowed + one NOT allowed action, then run one heartbeat
AID = F.S["agents"][-1]["id"]
F.S["remediation_actions"] += [
  {"id": "ok1", "site_id": "site-1", "target_agent_id": AID, "action_id": "clean_old_logs", "status": "approved", "decided_at": agents.now_iso()},
  {"id": "evil", "site_id": "site-1", "target_agent_id": AID, "action_id": "rm_everything", "status": "approved", "decided_at": agents.now_iso()},
  {"id": "old", "site_id": "site-1", "target_agent_id": AID, "action_id": "clean_old_logs", "status": "approved", "decided_at": "2026-01-01T00:00:00+00:00"}]
json.dump({"clean_old_logs": "echo cleaned"}, open(f"{d}/actions.json", "w"))
subprocess.run([sys.executable, f"{d}/agent.py"], capture_output=True, text=True, timeout=60)
st = {a["id"]: (a["status"], a.get("output")) for a in F.S["remediation_actions"]}
print("allowed action:", st["ok1"]); print("unlisted action:", st["evil"])
assert st["ok1"] == ("executed", "cleaned") and st["evil"][0] == "failed"
assert st["old"][0] == "approved", "a stale approval must not be delivered"
# replay: the server (or an attacker replaying a response) hands the same command again -> the agent refuses
for a in F.S["remediation_actions"]:
    if a["id"] == "ok1": a["status"] = "approved"; a["decided_at"] = agents.now_iso(); a["output"] = None
json.dump({"clean_old_logs": "echo again >> " + d + "/ran.txt"}, open(f"{d}/actions.json", "w"))
subprocess.run([sys.executable, f"{d}/agent.py"], capture_output=True, text=True, timeout=60)
assert not os.path.exists(f"{d}/ran.txt"), "a command id must never run twice"
print("stale approval not delivered, replayed command refused ✔")
ag = F.S["agents"][-1]; print("agent:", ag["hostname"], ag["status"], "| checks auto-created:", sorted({c["name"] for c in F.S["checks"] if c["kind"] in ("service","tool","resource")})[:6])
