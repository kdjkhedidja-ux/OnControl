#!/usr/bin/env python3
"""Sign the production installer (install.sh exactly as https://api.oncontrol.app serves it).

    python3 tools/sign_installer.py --key ~/oncontrol-installer.key

- writes server/agent_dist/install.sh.sig (base64 ECDSA P-256 / SHA-256 signature, served at /install.sh.sig)
- writes the matching public key to server/agent_dist/installer-signing.pub and into web/public/bootstrap.sh
- verifies the result with openssl before finishing

Run it after every change to server/agent_dist/install.sh or to the agent (the installer pins the agent's
SHA-256, so its bytes change). The private key is only read from the path you give; it is never written to the
repository. See docs/installer-signing.md.
"""
import argparse, base64, os, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "server/agent_dist"
BOOTSTRAP = ROOT / "web/public/bootstrap.sh"
sys.path.insert(0, str(ROOT / "server"))


def render() -> bytes:
    os.environ.setdefault("APP_URL", "https://oncontrol.app")
    from app import install
    return install.render_install(install.PROD_API, "https://oncontrol.app").encode()


def embed_key(bootstrap: str, pub_pem: str) -> str:
    block = "TRUSTED_KEY='" + pub_pem.strip() + "'"
    return re.sub(r"(# BEGIN TRUSTED KEY[^\n]*\n).*?(\n# END TRUSTED KEY)", lambda m: m.group(1) + block + m.group(2),
                  bootstrap, count=1, flags=re.S)


def sign(key: Path, script: bytes, out_sig: Path, out_pub: Path, bootstrap: Path):
    with tempfile.TemporaryDirectory() as d:
        f, sig = Path(d, "install.sh"), Path(d, "install.sh.sig")
        f.write_bytes(script)
        subprocess.run(["openssl", "dgst", "-sha256", "-sign", str(key), "-out", str(sig), str(f)], check=True)
        pub = subprocess.run(["openssl", "pkey", "-in", str(key), "-pubout"], check=True, capture_output=True, text=True).stdout
        Path(d, "pub.pem").write_text(pub)
        subprocess.run(["openssl", "dgst", "-sha256", "-verify", str(Path(d, "pub.pem")), "-signature", str(sig), str(f)],
                       check=True, capture_output=True)
        out_sig.write_text(base64.b64encode(sig.read_bytes()).decode() + "\n")
    out_pub.write_text(pub)
    bootstrap.write_text(embed_key(bootstrap.read_text(), pub))
    return pub


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True, help="path to the ECDSA P-256 private key (kept offline)")
    a = ap.parse_args()
    sign(Path(a.key).expanduser(), render(), DIST / "install.sh.sig", DIST / "installer-signing.pub", BOOTSTRAP)
    print("signed install.sh; public key embedded in web/public/bootstrap.sh")
