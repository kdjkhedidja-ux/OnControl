"""External checks run by the platform (no agent needed): api, page, ssl."""
import asyncio
import re
import socket
import ssl
import time
from datetime import datetime, timezone

import httpx

UA = "OnControlBot/0.1 (+https://oncontrol.app)"


async def check_api(cfg: dict, http: httpx.AsyncClient) -> dict:
    t0 = time.monotonic()
    try:
        r = await http.request(cfg.get("method", "GET"), cfg["url"], headers=cfg.get("headers"),
                               json=cfg.get("json"), timeout=cfg.get("timeout", 15))
    except httpx.HTTPError as e:
        return {"ok": False, "detail": f"{type(e).__name__}: {e}"[:300]}
    ms = int((time.monotonic() - t0) * 1000)
    data = {"status": r.status_code, "body": r.text[:500]}
    exp = cfg.get("expected_status", 200)
    if r.status_code != exp:
        return {"ok": False, "detail": f"HTTP {r.status_code} (expected {exp})", "latency_ms": ms, "data": data}
    if cfg.get("max_latency_ms") and ms > cfg["max_latency_ms"]:
        return {"ok": False, "detail": f"Slow: {ms} ms > {cfg['max_latency_ms']} ms", "latency_ms": ms, "data": data}
    if cfg.get("contains") and cfg["contains"] not in r.text:
        return {"ok": False, "detail": f"Response missing '{cfg['contains']}'", "latency_ms": ms, "data": data}
    if cfg.get("expect_json_key"):
        try:
            if cfg["expect_json_key"] not in r.json():
                return {"ok": False, "detail": f"JSON missing key '{cfg['expect_json_key']}'", "latency_ms": ms, "data": data}
        except ValueError:
            return {"ok": False, "detail": "Invalid JSON", "latency_ms": ms, "data": data}
    return {"ok": True, "detail": f"{r.status_code} in {ms} ms", "latency_ms": ms}


async def check_page(cfg: dict, http: httpx.AsyncClient) -> dict:
    """Lightweight page check (HTML loads, has a <title>, not an error page).
    Full headless-browser checks (Web Vitals, journeys) run in a separate worker later."""
    t0 = time.monotonic()
    try:
        r = await http.get(cfg["url"], timeout=cfg.get("timeout", 20), follow_redirects=True)
    except httpx.HTTPError as e:
        return {"ok": False, "detail": f"{type(e).__name__}: {e}"[:300]}
    ms = int((time.monotonic() - t0) * 1000)
    if r.status_code >= 400:
        return {"ok": False, "detail": f"HTTP {r.status_code}", "latency_ms": ms}
    title = re.search(r"<title[^>]*>(.*?)</title>", r.text, re.I | re.S)
    if cfg.get("contains") and cfg["contains"] not in r.text:
        return {"ok": False, "detail": f"Page missing '{cfg['contains']}'", "latency_ms": ms}
    if cfg.get("max_latency_ms") and ms > cfg["max_latency_ms"]:
        return {"ok": False, "detail": f"Slow: {ms} ms", "latency_ms": ms}
    return {"ok": True, "detail": f"{r.status_code} in {ms} ms", "latency_ms": ms,
            "data": {"title": title.group(1).strip()[:120] if title else None, "bytes": len(r.content)}}


def _ssl_days(host: str, port: int, ip: str) -> int:
    ctx = ssl.create_default_context()
    with socket.create_connection((ip, port), timeout=10) as s:  # the address that was checked
        with ctx.wrap_socket(s, server_hostname=host) as ss:
            cert = ss.getpeercert()
    exp = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
    return (exp - datetime.now(timezone.utc)).days


async def check_ssl(cfg: dict, http=None) -> dict:
    host, port = cfg["host"], cfg.get("port", 443)
    from .egress import resolve_public
    ip, why = await resolve_public(host, port)
    if not ip:
        return {"ok": False, "detail": f"Blocked: {why} ({host})"}
    try:
        days = await asyncio.to_thread(_ssl_days, host, port, ip)
    except Exception as e:
        return {"ok": False, "detail": f"{type(e).__name__}: {e}"[:300]}
    min_days = cfg.get("min_days_left", 14)
    return {"ok": days >= min_days, "detail": f"{days} days left", "data": {"days_left": days}}


RUNNERS = {"api": check_api, "page": check_page, "ssl": check_ssl}
