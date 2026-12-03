#!/usr/bin/env bash
# OnControl agent installer:  curl -sSL __API__/install.sh | sudo bash -s <TOKEN>
set -euo pipefail
API="__API__"
SITE="__SITE__"
VERSION="__VERSION__"
SHA256="__SHA256__"
TOKEN="${1:-}"
[ -z "$TOKEN" ] && { echo "Usage: curl -sSL $API/install.sh | sudo bash -s <TOKEN>"; exit 1; }
[ "$(id -u)" -ne 0 ] && { echo "Please run as root (sudo)."; exit 1; }
command -v python3 >/dev/null || { echo "python3 is required."; exit 1; }
command -v systemctl >/dev/null || { echo "systemd is required."; exit 1; }
command -v sha256sum >/dev/null || { echo "sha256sum is required."; exit 1; }

echo "→ Installing OnControl agent v$VERSION"
TMP="$(mktemp)"; trap 'rm -f "$TMP"' EXIT
curl -fsSL "$API/agent/$VERSION.py" -o "$TMP"
# 1) the file must match the checksum pinned in this installer
echo "$SHA256  $TMP" | sha256sum -c --quiet - || { echo "✗ Agent checksum mismatch — install stopped."; exit 1; }
# 2) and the checksum must match the one published on the website (a separate system from the API)
PUBLISHED="$(curl -fsSL "$SITE/agent-sha256.txt" | awk -v v="$VERSION" '$2 == v { print $1 }')"
[ "$PUBLISHED" = "$SHA256" ] || { echo "✗ Checksum not confirmed by $SITE/agent-sha256.txt — install stopped."; exit 1; }
echo "  verified sha256 $SHA256"
install -d -m 755 /opt/oncontrol
install -m 755 "$TMP" /opt/oncontrol/oncontrol_agent.py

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
