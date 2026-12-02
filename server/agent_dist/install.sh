#!/usr/bin/env bash
# OnControl agent installer:  curl -sSL __API__/install.sh | sudo bash -s <TOKEN>
set -euo pipefail
API="__API__"
TOKEN="${1:-}"
[ -z "$TOKEN" ] && { echo "Usage: curl -sSL $API/install.sh | sudo bash -s <TOKEN>"; exit 1; }
[ "$(id -u)" -ne 0 ] && { echo "Please run as root (sudo)."; exit 1; }
command -v python3 >/dev/null || { echo "python3 is required."; exit 1; }
command -v systemctl >/dev/null || { echo "systemd is required."; exit 1; }

echo "→ Installing OnControl agent"
install -d -m 755 /opt/oncontrol
curl -fsSL "$API/agent.py" -o /opt/oncontrol/oncontrol_agent.py
chmod 755 /opt/oncontrol/oncontrol_agent.py

echo "→ Connecting to OnControl"
python3 /opt/oncontrol/oncontrol_agent.py enroll "$API" "$TOKEN"

cat >/etc/systemd/system/oncontrol-agent.service <<'UNIT'
[Unit]
Description=OnControl monitoring agent
After=network-online.target
Wants=network-online.target

[Service]
ExecStart=/usr/bin/python3 /opt/oncontrol/oncontrol_agent.py
Restart=always
RestartSec=15

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl enable --now oncontrol-agent
echo "✓ OnControl agent is running. Allowed repair actions: /etc/oncontrol/actions.json"
echo "  Uninstall: systemctl disable --now oncontrol-agent && rm -rf /opt/oncontrol /etc/oncontrol /etc/systemd/system/oncontrol-agent.service"
