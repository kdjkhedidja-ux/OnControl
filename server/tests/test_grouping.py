import os, sys, asyncio
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import tests.test_flow as F
from app import incidents, remediation
async def no_prop(*a, **k): pass
remediation.propose = no_prop
S, run = F.S, asyncio.run
site = S["sites"][0]
def chk(cid, kind, name):
    c = {"id": cid, "site_id": "site-1", "kind": kind, "name": name, "config": {}, "interval_seconds": 60, "enabled": True, "last_checked_at": None}
    S["checks"].append(c); return c
def reset():
    S["incidents"].clear(); F.SENT.clear(); F.RELATED.clear()
health, home, nginx = chk("h", "api", "Health"), chk("p", "page", "Home page"), chk("n", "service", "nginx")
S["agents"] = [{"id": "ag", "site_id": "site-1", "status": "online"}]
down = lambda c, d="down": run(incidents.record(site, c, {"ok": False, "detail": d}))
up = lambda c: run(incidents.record(site, c, {"ok": True, "detail": "ok"}))

# A) symptoms first, then root cause → ONE alert listing the symptoms
reset(); down(health, "ConnectError"); down(home, "ConnectError")
assert F.SENT == [], F.SENT
down(nginx, "inactive")
assert [x[:2] for x in F.SENT] == [("down", "nginx")] and sorted(F.RELATED[-1]) == ["Health", "Home page"]
up(health); up(home); assert len(F.SENT) == 1          # children recover silently
up(nginx); assert F.SENT[-1][:2] == ("up", "nginx")     # one recovery message
print("A ✔ symptoms→cause: 1 alert (also affected: Health, Home page), 1 recovery")

# B) root cause first, symptoms later → attached silently
reset(); down(nginx, "inactive"); down(health); down(home)
assert len(F.SENT) == 1 and all(i["parent_id"] for i in S["incidents"] if i["check_id"] in ("h", "p"))
print("B ✔ cause→symptoms: symptoms attached silently")

# C) outside failure with no root cause → alert after grace, exactly once
reset(); S["incidents"].clear(); down(health, "HTTP 500")
assert F.SENT == []
S["incidents"][-1]["notify_after"] = "2000-01-01T00:00:00+00:00"
run(incidents.flush_pending()); run(incidents.flush_pending())
assert [x[:2] for x in F.SENT] == [("down", "Health")]
up(health); assert F.SENT[-1][:2] == ("up", "Health")
print("C ✔ no root cause: alerted once after grace, recovery announced")

# D) blip: fails then recovers inside grace → nobody paged
reset(); down(health); up(health); run(incidents.flush_pending())
assert F.SENT == []
print("D ✔ blip inside grace window: silent")

# E) site without an agent → immediate alert (old behaviour)
reset(); S["agents"] = []; down(health, "HTTP 503")
assert [x[:2] for x in F.SENT] == [("down", "Health")]
print("E ✔ no agent: immediate alert")

# F) when the root cause recovers, its symptoms are re-checked right away
reset(); S["agents"] = [{"id": "ag", "site_id": "site-1", "status": "online"}]
down(nginx, "inactive"); down(home)
home["last_checked_at"] = "2026-12-02T20:26:54+00:00"
up(nginx)
assert home["last_checked_at"] is None
print("F ✔ root cause recovered → symptoms queued for immediate re-check")
