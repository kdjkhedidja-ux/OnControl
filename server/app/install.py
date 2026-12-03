"""Serves the one-command installer and the agent script.

The installer pins an exact agent version and its SHA-256, and also checks that checksum against the one
published on the website (served by Vercel, a separate system from this API). A tampered agent file on
either side makes the install stop before anything runs as root.
"""
import hashlib
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import PlainTextResponse

from . import config

router = APIRouter()
DIST = Path(__file__).resolve().parent.parent / "agent_dist"


def _base(request: Request) -> str:
    return config.PUBLIC_API_URL or str(request.base_url).rstrip("/")


def agent_release() -> tuple[str, str, bytes]:
    """(version, sha256, file bytes) of the agent we ship."""
    raw = (DIST / "oncontrol_agent.py").read_bytes()
    version = re.search(rb'^VERSION = "([\d.]+)"', raw, re.M).group(1).decode()
    return version, hashlib.sha256(raw).hexdigest(), raw


PROD_API = "https://api.oncontrol.app"


def render_install(api: str, site: str) -> str:
    """install.sh exactly as served. The production copy's SHA-256 is published on the website
    (install-sha256.txt) so anyone can download, check, then run it instead of piping to bash."""
    version, sha, _ = agent_release()
    return ((DIST / "install.sh").read_text().replace("__API__", api)
            .replace("__VERSION__", version).replace("__SHA256__", sha).replace("__SITE__", site))


@router.get("/install.sh", response_class=PlainTextResponse)
async def install_sh(request: Request):
    return render_install(_base(request), config.APP_URL)


@router.get("/install.sh.sig", response_class=PlainTextResponse)
async def install_sig():
    """Signature of the production install.sh, checked by the website's bootstrap.sh with a public key the
    bootstrap carries itself (never fetched from this API)."""
    sig = DIST / "install.sh.sig"
    if not sig.exists():
        raise HTTPException(404, "installer signature not published")
    return sig.read_text()


@router.get("/agent/{version}.py", response_class=PlainTextResponse)
async def agent_versioned(version: str):
    current, _, raw = agent_release()
    if version != current:
        raise HTTPException(404, "unknown agent version")
    return raw.decode()


@router.get("/agent.py", response_class=PlainTextResponse)
async def agent_py():  # kept for installers printed before versioned downloads existed
    return agent_release()[2].decode()


@router.get("/demo.sh", response_class=PlainTextResponse)
async def demo_sh(request: Request):
    return (DIST / "demo-server.sh").read_text().replace("__API__", _base(request))
