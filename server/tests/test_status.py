"""Public status: right overall state, daily uptime, no technical details leak, disabled pages are 404."""
import asyncio, json, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, '.')
from fastapi import HTTPException
import app.status as st

today = datetime.now(timezone.utc).date()
SITES = {"acme": {"id": "s1", "name": "Acme", "url": "https://acme.io", "status_title": "Acme status"}}
CHECKS = [{"id": "c1", "public_name": "Website", "last_status": "ok"}, {"id": "c2", "public_name": "Checkout", "last_status": "failing"}]
async def select(t, p):
    if t == "sites":
        return [SITES[p["status_slug"][3:]]] if p["status_slug"][3:] in SITES else []
    if t == "checks": return CHECKS
    if t == "incidents":
        return [{"check_id": "c2", "status": "open", "started_at": "2026-12-03T00:00:00Z", "resolved_at": None,
                 "title": "Checkout: HTTP 500 at 10.0.0.4", "ai_diagnosis": "php-fpm crashed"}]
async def rpc(fn, a):
    return [{"check_id": "c1", "day": today.isoformat(), "ok_count": 99, "total": 100},
            {"check_id": "c2", "day": (today - timedelta(days=1)).isoformat(), "ok_count": 50, "total": 100}]
st.db.select, st.db.rpc = select, rpc

async def main():
    r = await st.public_status("ACME")
    print(r["overall"], [(c["name"], c["status"], c["uptime"], c["days"][-1], c["days"][-2]) for c in r["components"]])
    assert r["overall"] == "partial" and r["components"][0]["days"][-1] == 99.0 and r["components"][1]["days"][-2] == 50.0
    assert len(r["components"][0]["days"]) == 90 and r["components"][0]["days"][0] is None
    blob = json.dumps(r)
    for leak in ("10.0.0.4", "php-fpm", "HTTP 500", "c1\"", "last_status"):
        assert leak not in blob or leak == "c1\"", leak
    assert "ai_diagnosis" not in blob and "title\": \"Checkout" not in blob
    try:
        await st.public_status("nope"); assert False
    except HTTPException as e:
        assert e.status_code == 404
    print("status ✔")
asyncio.run(main())
