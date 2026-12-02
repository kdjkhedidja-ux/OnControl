"""Checks: APIs, systemd services, CLI tools, resources, SSL."""
import os
import shutil
import socket
import ssl
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

import requests


@dataclass
class Result:
    kind: str
    name: str
    ok: bool
    detail: str = ""
    data: dict = field(default_factory=dict)

    @property
    def key(self):
        return f"{self.kind}:{self.name}"


def check_api(c: dict) -> Result:
    name = c.get("name", c["url"])
    try:
        t0 = time.monotonic()
        r = requests.request(
            c.get("method", "GET"), c["url"],
            headers=c.get("headers"), json=c.get("json"),
            timeout=c.get("timeout", 10),
        )
        ms = int((time.monotonic() - t0) * 1000)
        data = {"status": r.status_code, "latency_ms": ms, "body": r.text[:500]}
        exp = c.get("expected_status", 200)
        if r.status_code != exp:
            return Result("api", name, False, f"HTTP {r.status_code} (expected {exp})", data)
        if c.get("max_latency_ms") and ms > c["max_latency_ms"]:
            return Result("api", name, False, f"Slow: {ms}ms > {c['max_latency_ms']}ms", data)
        if c.get("contains") and c["contains"] not in r.text:
            return Result("api", name, False, f"Response missing '{c['contains']}'", data)
        if c.get("expect_json_key"):
            try:
                if c["expect_json_key"] not in r.json():
                    return Result("api", name, False, f"JSON missing key '{c['expect_json_key']}'", data)
            except ValueError:
                return Result("api", name, False, "Invalid JSON", data)
        return Result("api", name, True, f"{r.status_code} in {ms}ms", data)
    except requests.RequestException as e:
        return Result("api", name, False, f"{type(e).__name__}: {e}")


def _run(cmd: str, timeout=20):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr).strip()


def check_service(svc: str) -> Result:
    if not shutil.which("systemctl"):
        return Result("service", svc, False, "systemctl not available")
    code, out = _run(f"systemctl is-active {svc}")
    if code == 0:
        return Result("service", svc, True, out)
    _, logs = _run(f"journalctl -u {svc} -n 30 --no-pager")
    return Result("service", svc, False, f"state: {out}", {"logs": logs[-3000:]})


def check_command(c: dict) -> Result:
    try:
        code, out = _run(c["command"])
    except subprocess.TimeoutExpired:
        return Result("tool", c["name"], False, "timeout")
    first = out.splitlines()[0] if out else ""
    return Result("tool", c["name"], code == 0, first if code == 0 else f"exit {code}: {out[:300]}")


def check_resources(c: dict) -> list[Result]:
    res = []
    for path in c.get("disk_paths", ["/"]):
        u = shutil.disk_usage(path)
        pct = round(u.used / u.total * 100, 1)
        res.append(Result("resource", f"disk {path}", pct <= c.get("max_disk_percent", 90), f"{pct}% used"))
    try:
        load1 = os.getloadavg()[0] / (os.cpu_count() or 1)
        res.append(Result("resource", "cpu load", load1 <= c.get("max_load_per_cpu", 2.0), f"load/cpu {load1:.2f}"))
    except OSError:
        pass
    try:
        with open("/proc/meminfo") as f:
            mem = {l.split(":")[0]: int(l.split()[1]) for l in f}
        free_mb = mem.get("MemAvailable", 0) // 1024
        res.append(Result("resource", "memory", free_mb >= c.get("min_free_mem_mb", 200), f"{free_mb}MB available"))
    except OSError:
        pass
    return res


def check_ssl(c: dict) -> Result:
    host = c["host"]
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, c.get("port", 443)), timeout=10) as s:
            with ctx.wrap_socket(s, server_hostname=host) as ss:
                cert = ss.getpeercert()
        exp = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        days = (exp - datetime.now(timezone.utc)).days
        return Result("ssl", host, days >= c.get("min_days_left", 14), f"{days} days left")
    except Exception as e:
        return Result("ssl", host, False, f"{type(e).__name__}: {e}")


def run_all(cfg: dict) -> list[Result]:
    out = [check_api(c) for c in cfg.get("api_checks", [])]
    out += [check_service(s) for s in cfg.get("service_checks", [])]
    out += [check_command(c) for c in cfg.get("command_checks", [])]
    if cfg.get("resource_checks"):
        out += check_resources(cfg["resource_checks"])
    out += [check_ssl(c) for c in cfg.get("ssl_checks", [])]
    return out
