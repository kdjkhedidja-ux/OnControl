"""The installer pins the agent version + checksum, and the website publishes the same checksum."""
import asyncio, hashlib, os, re, subprocess, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.update(SUPABASE_URL="http://fake", SUPABASE_SECRET_KEY="x", ENABLE_SCHEDULER="0")
from fastapi.testclient import TestClient
from app import main, install

c = TestClient(main.app)
version, sha, raw = install.agent_release()
published = open(os.path.join(os.path.dirname(__file__), "../../web/public/agent-sha256.txt")).read()
assert f"{sha}  {version}" in published, "run tools/agent_checksum.py: the website checksum is out of date"
sh = c.get("/install.sh").text
assert f'VERSION="{version}"' in sh and f'SHA256="{sha}"' in sh and "sha256sum -c" in sh and "agent-sha256.txt" in sh
assert c.get(f"/agent/{version}.py").content == raw and c.get("/agent/0.0.1.py").status_code == 404

# run the download+verify part of install.sh against fake API/website servers: good file passes, tampered file stops
def serve(port, files):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            b = files.get(self.path); self.send_response(200 if b is not None else 404); self.end_headers(); self.wfile.write(b or b"")
        def log_message(self, *a): pass
    srv = HTTPServer(("127.0.0.1", port), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv
api_files = {f"/agent/{version}.py": raw}
serve(8851, api_files); serve(8852, {"/agent-sha256.txt": published.encode()})
part = sh.replace("http://testserver", "http://127.0.0.1:8851").replace(install.config.APP_URL, "http://127.0.0.1:8852")
verify = part[part.index('TMP="$(mktemp)"'):part.index('echo "  verified')] + 'echo OK\n'
def run():
    return subprocess.run(["bash", "-c", "set -euo pipefail\n" + "\n".join(l for l in part.splitlines() if l.startswith(("API=", "SITE=", "VERSION=", "SHA256="))) + "\n" + verify],
                          capture_output=True, text=True)
r = run(); assert r.returncode == 0 and "OK" in r.stdout, r.stdout + r.stderr
api_files[f"/agent/{version}.py"] = raw + b"\nimport os; os.system('evil')\n"
r = run(); assert r.returncode != 0 and "mismatch" in r.stdout, r.stdout + r.stderr
print("installer pins and verifies the agent ✔")

# the production install.sh checksum published on the website matches what the API serves in production
prod = install.render_install(install.PROD_API, "https://oncontrol.app").encode()
pub = open(os.path.join(os.path.dirname(__file__), "../../web/public/install-sha256.txt")).read()
assert f"{hashlib.sha256(prod).hexdigest()}  install.sh" in pub, "run tools/agent_checksum.py: install-sha256.txt is out of date"
install.config.PUBLIC_API_URL = install.PROD_API
saved = install.config.APP_URL; install.config.APP_URL = "https://oncontrol.app"
assert c.get("/install.sh").content == prod
install.config.APP_URL = saved
print("install.sh checksum published ✔")
