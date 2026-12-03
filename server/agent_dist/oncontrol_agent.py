#!/usr/bin/env python3
"""OnControl server agent — standard library only.

Connects OUT to the OnControl API (no inbound ports), reports local health every minute,
and executes ONLY remediation actions listed in the local allowlist /etc/oncontrol/actions.json.

Privileges: the agent runs as the unprivileged user "oncontrol". The only thing it may run as root is
/usr/local/lib/oncontrol/run-action <id> (one sudoers rule), a small root-owned program that looks the id
up in the root-owned allowlist and runs that exact command. A compromised agent can therefore do nothing
beyond what the owner already listed, and cannot change the list.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

VERSION = "0.4.0"
CONF_DIR = "/etc/oncontrol"
STATE = f"{CONF_DIR}/agent.json"
ACTIONS = f"{CONF_DIR}/actions.json"
STATE_DIR = "/var/lib/oncontrol"   # writable by the agent user
DONE = f"{STATE_DIR}/done.json"     # ids of commands already run: a command never runs twice
RUNNER = "/usr/local/lib/oncontrol/run-action"
RUNNER_SRC = r'''#!/usr/bin/env python3
"""OnControl action runner (root). Runs ONE action id from the root-owned allowlist; nothing else."""
import json, os, re, stat, subprocess, sys
ALLOW = "/etc/oncontrol/actions.json"
if len(sys.argv) != 2 or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", sys.argv[1]):
    sys.exit("usage: run-action <action_id>")
st = os.stat(ALLOW)
if st.st_uid != 0 or st.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
    sys.exit("refusing: the allowlist must be owned by root and not writable by others")
with open(ALLOW) as f:
    actions = json.load(f)
cmd = actions.get(sys.argv[1])
if not isinstance(cmd, str):
    sys.exit("not in local allowlist")
sys.exit(subprocess.run(cmd, shell=True, timeout=115).returncode)
'''
KNOWN_SERVICES = ["nginx", "apache2", "httpd", "mysql", "mariadb", "postgresql", "redis-server", "redis",
                  "docker", "php-fpm", "php7.4-fpm", "php8.0-fpm", "php8.1-fpm", "php8.2-fpm", "php8.3-fpm",
                  "php8.4-fpm", "mongod", "memcached", "supervisor", "pm2-root"]
KNOWN_TOOLS = {"PHP": "php -v", "Node.js": "node -v", "Python": "python3 --version", "Composer": "composer --version",
               "MySQL client": "mysql --version", "Git": "git --version", "Certbot": "certbot --version"}
DEFAULT_ACTIONS = {  # created on first install; the owner can edit or empty this file at any time
    "restart_nginx": "systemctl restart nginx",
    "reload_nginx": "nginx -t && systemctl reload nginx",
    "restart_apache": "systemctl restart apache2",
    "restart_mysql": "systemctl restart mysql",
    "restart_php_fpm": "systemctl restart 'php*-fpm'",
    "restart_redis": "systemctl restart redis-server",
    "renew_ssl": "certbot renew --quiet",
    "clean_old_logs": "find /var/log -name '*.gz' -mtime +14 -delete",
}


def post(api, path, body, auth=None):
    req = urllib.request.Request(f"{api}{path}", data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": f"oncontrol-agent/{VERSION}",
                                          **({"Authorization": f"Bearer {auth}"} if auth else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or b"{}")


def sh(cmd, timeout=20):
    try:
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr).strip()
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def run_action(action, cmd):
    if os.geteuid() == 0:  # legacy root install
        return sh(cmd, timeout=120)
    try:
        p = subprocess.run(["sudo", "-n", RUNNER, action], capture_output=True, text=True, timeout=120)
        return p.returncode, (p.stdout + p.stderr).strip()
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def installed_services():
    if not shutil.which("systemctl"):
        return []
    _, out = sh("systemctl list-unit-files --type=service --no-legend --no-pager")
    units = {line.split()[0].removesuffix(".service") for line in out.splitlines() if line.strip()}
    return [s for s in KNOWN_SERVICES if s in units]


def collect():
    res = []
    for svc in installed_services():
        code, out = sh(f"systemctl is-active {svc}")
        r = {"kind": "service", "name": svc, "ok": code == 0, "detail": out[:200]}
        if code != 0:
            _, logs = sh(f"journalctl -u {svc} -n 25 --no-pager")
            r["data"] = {"logs": logs[-2500:]}
        res.append(r)
    for name, cmd in KNOWN_TOOLS.items():
        if shutil.which(cmd.split()[0]):
            code, out = sh(cmd)
            res.append({"kind": "tool", "name": name, "ok": code == 0, "detail": (out.splitlines() or [""])[0][:200]})
    u = shutil.disk_usage("/")
    pct = round(u.used / u.total * 100, 1)
    res.append({"kind": "resource", "name": "disk /", "ok": pct <= 90, "detail": f"{pct}% used"})
    try:
        load = os.getloadavg()[0] / (os.cpu_count() or 1)
        res.append({"kind": "resource", "name": "cpu load", "ok": load <= 2.0, "detail": f"load/cpu {load:.2f}"})
        with open("/proc/meminfo") as f:
            mem = {l.split(":")[0]: int(l.split()[1]) for l in f}
        free = mem.get("MemAvailable", 0) // 1024
        res.append({"kind": "resource", "name": "memory", "ok": free >= 200, "detail": f"{free} MB available"})
    except OSError:
        pass
    return res


def install_runner():
    os.makedirs(os.path.dirname(RUNNER), mode=0o755, exist_ok=True)
    with open(RUNNER, "w") as f:
        f.write(RUNNER_SRC)
    os.chown(RUNNER, 0, 0)
    os.chmod(RUNNER, 0o755)


def enroll(api, token):
    os.makedirs(CONF_DIR, mode=0o755, exist_ok=True)
    out = post(api, "/agent/enroll", {"token": token, "hostname": socket.gethostname(), "version": VERSION})
    with open(STATE, "w") as f:
        json.dump({"api": api, "agent_id": out["agent_id"], "key": out["key"]}, f)
    os.chmod(STATE, 0o600)
    if not os.path.exists(ACTIONS):
        with open(ACTIONS, "w") as f:
            json.dump(DEFAULT_ACTIONS, f, indent=2)
    os.chmod(ACTIONS, 0o644)   # readable by the agent, writable only by root
    print(f"Enrolled as agent {out['agent_id']}")


def _load_done():
    try:
        with open(DONE) as f:
            return list(json.load(f))
    except (OSError, ValueError):
        return []


def _mark_done(done, cid):
    os.makedirs(STATE_DIR, exist_ok=True)
    done.append(cid)
    del done[:-500]
    tmp = DONE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(done, f)
    os.replace(tmp, DONE)


def _expired(cmd):
    exp = cmd.get("expires_at")
    if not exp:
        return False
    try:
        from datetime import datetime, timezone
        return datetime.fromisoformat(exp.replace("Z", "+00:00")) < datetime.now(timezone.utc)
    except ValueError:
        return True


def run():
    with open(STATE) as f:
        st = json.load(f)
    auth = f"{st['agent_id']}.{st['key']}"
    done = _load_done()
    while True:
        try:
            allowed = json.load(open(ACTIONS)) if os.path.exists(ACTIONS) else {}
            reply = post(st["api"], "/agent/heartbeat",
                         {"results": collect(), "version": VERSION, "actions": allowed}, auth)
            for cmd in reply.get("commands", []):
                action = cmd.get("action_id")
                if cmd.get("id") in done:  # already run once: never again, whatever the server says
                    continue
                _mark_done(done, cmd["id"])  # recorded BEFORE running, so a crash cannot lead to a second run
                if action not in allowed:  # the local allowlist is the final authority
                    post(st["api"], "/agent/action-result",
                         {"id": cmd["id"], "success": False, "output": "not in local allowlist"}, auth)
                    continue
                if _expired(cmd):
                    post(st["api"], "/agent/action-result",
                         {"id": cmd["id"], "success": False, "output": "approval expired"}, auth)
                    continue
                code, out = run_action(action, allowed[action])
                post(st["api"], "/agent/action-result", {"id": cmd["id"], "success": code == 0, "output": out[-1500:]}, auth)
        except Exception as e:  # keep running through network blips
            print(f"heartbeat failed: {e}", file=sys.stderr)
        time.sleep(60)


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "enroll":
        enroll(sys.argv[2].rstrip("/"), sys.argv[3])
    elif len(sys.argv) >= 2 and sys.argv[1] == "install-runner":
        install_runner()
    elif len(sys.argv) >= 2 and sys.argv[1] == "once":
        print(json.dumps(collect(), indent=2))
    else:
        run()
