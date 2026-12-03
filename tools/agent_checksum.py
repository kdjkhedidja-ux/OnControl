#!/usr/bin/env python3
"""Publish the agent's SHA-256 on the website: run after every change to server/agent_dist/oncontrol_agent.py.
The installer refuses to install unless the API's agent matches this published checksum."""
import hashlib, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
raw = (ROOT / "server/agent_dist/oncontrol_agent.py").read_bytes()
version = re.search(rb'^VERSION = "([\d.]+)"', raw, re.M).group(1).decode()
sha = hashlib.sha256(raw).hexdigest()
out = ROOT / "web/public/agent-sha256.txt"
lines = [l for l in (out.read_text().splitlines() if out.exists() else []) if l.strip() and not l.startswith("#") and l.split()[1] != version]
out.write_text("# OnControl agent releases: <sha256>  <version>\n" + "\n".join(lines + [f"{sha}  {version}"]) + "\n")
print(version, sha)
