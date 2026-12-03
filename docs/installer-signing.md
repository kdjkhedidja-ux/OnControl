# Installer signing

The agent install runs as root, so the installer must be proven authentic **before** anything runs with
privileges. A checksum downloaded from the same server as the installer proves nothing: whoever can change
the installer can change the checksum. So the chain of trust is:

1. **Trust root — the website.** The user copies the install command from oncontrol.app (Vercel), and runs
   `curl -fsSL https://oncontrol.app/bootstrap.sh | bash -s <TOKEN>` as their normal user. `bootstrap.sh`
   carries the installer's **public key** inside the file itself.
2. **The bootstrap verifies.** It downloads `install.sh` and `install.sh.sig` from the API (Railway, a separate
   system) and checks the ECDSA P-256 / SHA-256 signature with `openssl` and the embedded key. Missing
   signature, invalid signature, changed installer, missing `openssl`/`curl`/`sudo`, or an unprovisioned key
   → it stops, and nothing ran as root.
3. **Only then** `sudo bash install.sh <TOKEN>`.
4. **The installer verifies the agent** (unchanged): pinned SHA-256 + the checksum published on the website.

Compromising the API alone is no longer enough to run code as root on customer servers: an attacker would
also need the offline private key, or control of the website.

## First-time setup (owner, on your own machine — never in this repository, CI, or chat)

```bash
openssl ecparam -name prime256v1 -genkey -noout -out ~/oncontrol-installer.key
chmod 600 ~/oncontrol-installer.key
# keep a backup offline (password manager / hardware token). Never commit it (.gitignore blocks *.key).
python3 tools/sign_installer.py --key ~/oncontrol-installer.key
```

This writes `server/agent_dist/install.sh.sig`, `server/agent_dist/installer-signing.pub`, and embeds the public
key in `web/public/bootstrap.sh`. Commit those three files, deploy, then switch the install command shown on
the website/dashboard to the bootstrap command.

## Every release that changes the installer or the agent

```bash
python3 tools/agent_checksum.py
python3 tools/sign_installer.py --key ~/oncontrol-installer.key
cd server && python -m pytest tests/test_install.py tests/test_installer_signature.py
```

The tests fail if the committed signature does not match the production installer.

## Key rotation / compromise

1. Generate a new key (as above) and run `tools/sign_installer.py` with it: the signature, the `.pub` file and
   the key embedded in `bootstrap.sh` all change together.
2. Deploy the website and the API. `bootstrap.sh` is downloaded fresh on every install, so the new key applies
   to every new install at once. Installers signed with the old key stop verifying immediately.
3. If the old key may be compromised, also review recent installs and rotate the agents' enrollment keys.
