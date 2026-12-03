#!/usr/bin/env python3
"""Publish SHA-256 checksums on the website: run after every change to server/agent_dist/.

- web/public/agent-sha256.txt   the agent; the installer refuses an agent that does not match it.
- web/public/install-sha256.txt the production install.sh, for people who download, verify, then run it.
"""
import hashlib, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))
os.environ.setdefault("APP_URL", "https://oncontrol.app")
from app import install  # noqa: E402

version, sha, _ = install.agent_release()
out = ROOT / "web/public/agent-sha256.txt"
lines = [l for l in (out.read_text().splitlines() if out.exists() else []) if l.strip() and not l.startswith("#") and l.split()[1] != version]
out.write_text("# OnControl agent releases: <sha256>  <version>\n" + "\n".join(lines + [f"{sha}  {version}"]) + "\n")
print("agent", version, sha)

script = install.render_install(install.PROD_API, "https://oncontrol.app").encode()
isha = hashlib.sha256(script).hexdigest()
(ROOT / "web/public/install-sha256.txt").write_text(
    f"# SHA-256 of {install.PROD_API}/install.sh (agent {version})\n{isha}  install.sh\n")
print("install.sh", isha)
print("now re-sign the installer: python3 tools/sign_installer.py --key <offline key>  (docs/installer-signing.md)")
