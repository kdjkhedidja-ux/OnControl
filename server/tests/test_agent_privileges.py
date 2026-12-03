"""Agent as the unprivileged 'oncontrol' user: it can run allowlisted actions as root through the runner,
nothing else, and cannot change the allowlist. Needs root + sudo (skipped otherwise)."""
import json, os, pwd, subprocess, sys, tempfile, threading, time
if os.geteuid() != 0 or not os.path.exists("/usr/bin/sudo"):
    print("NOT RUN: needs root and sudo"); sys.exit(77)
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import tests.test_flow as F
import uvicorn
from app import main, agents
srv = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=8812, log_level="warning"))
threading.Thread(target=srv.run, daemon=True).start(); time.sleep(1.5)

def sh(cmd, **k): return subprocess.run(cmd, shell=True, capture_output=True, text=True, **k)
tok = F.c.post("/sites/site-1/enrollment-token", headers={"Authorization": "Bearer good"}).json()["token"]
install = open("agent_dist/install.sh").read()
# run the privilege part of the real installer (everything after enrolment, minus systemd)
agent_src = open("agent_dist/oncontrol_agent.py").read().replace("time.sleep(60)", "raise SystemExit(0)")
os.makedirs("/opt/oncontrol", exist_ok=True); open("/opt/oncontrol/oncontrol_agent.py", "w").write(agent_src)
sh("rm -f /etc/oncontrol/actions.json /var/lib/oncontrol/done.json")
r = sh(f"python3 /opt/oncontrol/oncontrol_agent.py enroll http://127.0.0.1:8812 {tok}"); assert r.returncode == 0, r.stderr
part = install[install.index('echo "→ Creating the unprivileged'):install.index('cat >/etc/systemd')]
r = sh("set -e\n" + part + '\necho "RUN_AS=$RUN_AS"'); assert "RUN_AS=oncontrol" in r.stdout, r.stdout + r.stderr
marker = tempfile.mktemp(prefix="oc-ran-")
json.dump({"whoami_to_file": f"id -u > {marker}"}, open("/etc/oncontrol/actions.json", "w")); os.chmod("/etc/oncontrol/actions.json", 0o644)

as_agent = lambda c: sh(f"sudo -u oncontrol -- bash -c {json.dumps(c)}")
assert as_agent("echo x >> /etc/oncontrol/actions.json").returncode != 0, "agent must not edit the allowlist"
assert as_agent("sudo -n /bin/id").returncode != 0, "agent must not run arbitrary commands as root"
assert as_agent("sudo -n /usr/local/lib/oncontrol/run-action not_listed").returncode != 0
assert as_agent("sudo -n /usr/local/lib/oncontrol/run-action 'x; id'").returncode != 0

F.S["remediation_actions"] += [{"id": "p1", "site_id": "site-1", "target_agent_id": F.S["agents"][-1]["id"], "action_id": "whoami_to_file", "status": "approved", "decided_at": agents.now_iso()}]
r = as_agent("python3 /opt/oncontrol/oncontrol_agent.py"); print(r.stderr[-300:])
st = next(a for a in F.S["remediation_actions"] if a["id"] == "p1")
assert st["status"] == "executed", st
assert open(marker).read().strip() == "0", "the allowlisted action itself runs as root"
# a group-writable allowlist is refused by the runner
os.chmod("/etc/oncontrol/actions.json", 0o664)
assert as_agent("sudo -n /usr/local/lib/oncontrol/run-action whoami_to_file").returncode != 0
os.chmod("/etc/oncontrol/actions.json", 0o644)
# without sudo the installer stops before enrolling or installing anything (no root fallback)
head = install[:install.index('echo "→ Installing OnControl agent')]
nobin = tempfile.mkdtemp()
for tool in ["python3", "systemctl", "sha256sum", "id"]:
    p = subprocess.run(["bash", "-c", f"command -v {tool}"], capture_output=True, text=True).stdout.strip()
    if p: os.symlink(p, f"{nobin}/{tool}")
r = subprocess.run(["/bin/bash", "-s", "tok123"], input=head + "\necho REACHED", capture_output=True, text=True, env={"PATH": nobin})
assert r.returncode == 1 and "sudo is required" in r.stdout and "REACHED" not in r.stdout, (r.stdout, r.stderr)
print("agent runs unprivileged; only allowlisted actions reach root; no sudo -> no install ✔")
