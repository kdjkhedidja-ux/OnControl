#!/usr/bin/env bash
# OnControl agent bootstrap — run as your normal user (NOT with sudo):
#
#   curl -fsSL https://oncontrol.app/bootstrap.sh | bash -s <TOKEN>
#
# This file is served by the website, separately from the API. It downloads the installer from the API,
# checks its signature with the public key written below, and only after the signature is valid runs the
# installer with sudo. A missing or wrong signature, a changed installer, or a missing tool stops everything
# before anything runs as root. (The installer then checks the agent's own SHA-256 as before.)
set -euo pipefail
API="https://api.oncontrol.app"
TOKEN="${1:-}"
# BEGIN TRUSTED KEY (written by tools/sign_installer.py — the private key never leaves the owner's machine)
TRUSTED_KEY='-----BEGIN PUBLIC KEY-----
MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAEN2GZ6Gb2CcWDuPUrOVzxELRbAp6f
SL7UHksm5DaONErk9z6idaNFkgBdEHkuHfx+vo0KlHL9fPXn4N/NeZrl+A==
-----END PUBLIC KEY-----'
# END TRUSTED KEY

fail() { echo "✗ $*" >&2; echo "  Nothing was installed." >&2; exit 1; }
[ -n "$TOKEN" ] || fail "Usage: curl -fsSL https://oncontrol.app/bootstrap.sh | bash -s <TOKEN>"
case "$TRUSTED_KEY" in *"-----BEGIN PUBLIC KEY-----"*) ;; *) fail "the installer signing key is not provisioned on this website";; esac
for tool in curl openssl mktemp sudo; do
  command -v "$tool" >/dev/null 2>&1 || fail "$tool is required to verify the installer"
done

DIR="$(mktemp -d)"; trap 'rm -rf "$DIR"' EXIT; chmod 700 "$DIR"
printf '%s\n' "$TRUSTED_KEY" > "$DIR/key.pem"
curl -fsSL "$API/install.sh" -o "$DIR/install.sh" || fail "could not download the installer"
curl -fsSL "$API/install.sh.sig" -o "$DIR/install.sh.sig.b64" || fail "the installer signature is missing"
openssl base64 -d -A -in "$DIR/install.sh.sig.b64" -out "$DIR/install.sh.sig" 2>/dev/null || fail "the installer signature is unreadable"
[ -s "$DIR/install.sh.sig" ] || fail "the installer signature is empty"
openssl dgst -sha256 -verify "$DIR/key.pem" -signature "$DIR/install.sh.sig" "$DIR/install.sh" >/dev/null 2>&1 \
  || fail "the installer signature is INVALID — it was not signed by OnControl or it was changed"
echo "✓ installer signature verified"

# Only now, with a verified installer, is anything run with privileges.
sudo bash "$DIR/install.sh" "$TOKEN"
