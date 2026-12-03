#!/usr/bin/env bash
# OnControl agent installer. Recommended: let the website's bootstrap verify this file's signature first:
#   curl -fsSL __SITE__/bootstrap.sh | bash -s <TOKEN>
# (bootstrap.sh runs as your user, checks the signature, then runs this installer with sudo.)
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
# The agent never runs as root: without sudo it cannot be installed safely, so stop before touching anything.
if ! command -v sudo >/dev/null || ! command -v visudo >/dev/null; then
  echo "✗ sudo is required: the agent runs as an unprivileged user and may only run your listed actions through sudo."
  echo "  Install it (apt install sudo / dnf install sudo) and run this command again. Nothing was installed."
  exit 1
fi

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
systemctl stop oncontrol-agent 2>/dev/null || true
python3 /opt/oncontrol/oncontrol_agent.py enroll "$API" "$TOKEN"

echo "→ Creating the unprivileged 'oncontrol' user"
id oncontrol >/dev/null 2>&1 || useradd --system --no-create-home --home-dir /var/lib/oncontrol --shell /usr/sbin/nologin oncontrol
getent group systemd-journal >/dev/null && usermod -aG systemd-journal oncontrol   # read service logs, nothing more
install -d -o oncontrol -g oncontrol -m 750 /var/lib/oncontrol
chown root:root /etc/oncontrol /etc/oncontrol/actions.json && chmod 755 /etc/oncontrol && chmod 644 /etc/oncontrol/actions.json
chown oncontrol:oncontrol /etc/oncontrol/agent.json && chmod 600 /etc/oncontrol/agent.json
python3 /opt/oncontrol/oncontrol_agent.py install-runner
printf 'oncontrol ALL=(root) NOPASSWD: /usr/local/lib/oncontrol/run-action *\nDefaults:oncontrol !requiretty\n' > /etc/sudoers.d/oncontrol.tmp
visudo -cf /etc/sudoers.d/oncontrol.tmp >/dev/null || { rm -f /etc/sudoers.d/oncontrol.tmp; echo "✗ could not validate the sudo rule"; exit 1; }
install -m 440 /etc/sudoers.d/oncontrol.tmp /etc/sudoers.d/oncontrol
rm -f /etc/sudoers.d/oncontrol.tmp
chown root:root /opt/oncontrol /opt/oncontrol/oncontrol_agent.py
RUN_AS=oncontrol

cat >/etc/systemd/system/oncontrol-agent.service <<'UNIT'
[Unit]
Description=OnControl monitoring agent
After=network-online.target
Wants=network-online.target

[Service]
ExecStart=/usr/bin/python3 /opt/oncontrol/oncontrol_agent.py
User=__RUN_AS__
Restart=always
RestartSec=15
PrivateTmp=yes

[Install]
WantedBy=multi-user.target
UNIT

sed -i "s/__RUN_AS__/$RUN_AS/" /etc/systemd/system/oncontrol-agent.service
systemctl daemon-reload
systemctl enable --now oncontrol-agent
echo "✓ OnControl agent is running as '$RUN_AS'. Allowed repair actions (edit as root): /etc/oncontrol/actions.json"
echo "  Uninstall: systemctl disable --now oncontrol-agent && rm -rf /opt/oncontrol /etc/oncontrol /var/lib/oncontrol /usr/local/lib/oncontrol /etc/sudoers.d/oncontrol /etc/systemd/system/oncontrol-agent.service && userdel oncontrol"
