"""Serves the one-command installer and the agent script."""
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse

from . import config

router = APIRouter()
DIST = Path(__file__).resolve().parent.parent / "agent_dist"


def _base(request: Request) -> str:
    return config.PUBLIC_API_URL or str(request.base_url).rstrip("/")


@router.get("/install.sh", response_class=PlainTextResponse)
async def install_sh(request: Request):
    return (DIST / "install.sh").read_text().replace("__API__", _base(request))


@router.get("/agent.py", response_class=PlainTextResponse)
async def agent_py():
    return (DIST / "oncontrol_agent.py").read_text()


@router.get("/demo.sh", response_class=PlainTextResponse)
async def demo_sh(request: Request):
    return (DIST / "demo-server.sh").read_text().replace("__API__", _base(request))
