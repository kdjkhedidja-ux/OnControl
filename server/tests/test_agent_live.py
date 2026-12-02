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
src = open("agent_dist/oncontrol_agent.py").read().replace('CONF_DIR = "/etc/oncontrol"', f'CONF_DIR = "{d}"')
src = src.replace("time.sleep(60)", "raise SystemExit(0)")  # one heartbeat only
open(f"{d}/agent.py", "w").write(src)
print(subprocess.run([sys.executable, f"{d}/agent.py", "enroll", "http://127.0.0.1:8811", tok], capture_output=True, text=True).stdout.strip())
assert json.load(open(f"{d}/actions.json"))["restart_nginx"]

# queue one allowed + one NOT allowed action, then run one heartbeat
F.S["remediation_actions"] += [
  {"id": "ok1", "site_id": "site-1", "action_id": "clean_old_logs", "status": "approved"},
  {"id": "evil", "site_id": "site-1", "action_id": "rm_everything", "status": "approved"}]
json.dump({"clean_old_logs": "echo cleaned"}, open(f"{d}/actions.json", "w"))
subprocess.run([sys.executable, f"{d}/agent.py"], capture_output=True, text=True, timeout=60)
st = {a["id"]: (a["status"], a.get("output")) for a in F.S["remediation_actions"]}
print("allowed action:", st["ok1"]); print("unlisted action:", st["evil"])
assert st["ok1"] == ("executed", "cleaned") and st["evil"][0] == "failed"
ag = F.S["agents"][-1]; print("agent:", ag["hostname"], ag["status"], "| checks auto-created:", sorted({c["name"] for c in F.S["checks"] if c["kind"] in ("service","tool","resource")})[:6])
