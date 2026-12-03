"""Request size and rate limits for the public API.

- Size: a request body larger than its route's limit is refused with 413 before it is parsed,
  whether it announces a Content-Length or streams chunks.
- Rate: a sliding one-minute window per (route group, caller). The caller is the agent id for agent
  routes, the signed-in user for dashboard routes, otherwise the client IP. In memory, per API
  process, which is enough to stop floods and runaway agents; it resets on deploy.
"""
import re
import time
from collections import defaultdict, deque

from starlette.responses import JSONResponse

MB = 1024 * 1024
# (path pattern, max body bytes, max requests per minute) — first match wins
RULES = [
    ("/agent/heartbeat", 1 * MB, 12),      # one per minute is normal; restarts/retries need headroom
    ("/agent/enroll", 16 * 1024, 10),
    ("/agent/action-result", 64 * 1024, 30),
    ("/stripe/webhook", 512 * 1024, 300),
    ("/telegram/", 64 * 1024, 300),
    (r"/sites/[^/]+/journeys/", 32 * 1024, 10),   # each draft starts a browser run
    ("/account/", 16 * 1024, 10),
    ("/billing/", 16 * 1024, 20),
    ("/public/status/", 4 * 1024, 120),
    ("/public/demo", 4 * 1024, 60),         # the live demo page polls every few seconds
    ("/demo/inbox", 64 * 1024, 120),
    ("/sites/", 32 * 1024, 30),
    ("/actions/", 16 * 1024, 30),
    ("", 64 * 1024, 120),                  # everything else
]


_COMPILED = [(re.compile("^" + p), p, s, r) for p, s, r in RULES]


def rule_for(path: str):
    for rx, prefix, size, rate in _COMPILED:
        if rx.match(path):
            return prefix, size, rate
    return RULES[-1]


def caller(scope) -> str:
    headers = dict(scope.get("headers") or [])
    auth = headers.get(b"authorization", b"").decode("latin-1")
    if auth.startswith("Bearer ") and len(auth) > 12:
        token = auth[7:]
        # agents: "<agent_id>.<key>" -> the agent id; users: a JWT -> a stable slice of it
        return "a:" + token.split(".", 1)[0][:64] if token.count(".") == 1 else "u:" + token[-32:]
    fwd = headers.get(b"x-forwarded-for", b"").decode("latin-1").split(",")[0].strip()
    client = scope.get("client") or ("?", 0)
    return "ip:" + (fwd or client[0])


class Limits:
    def __init__(self, app, clock=time.monotonic):
        self.app = app
        self.clock = clock
        self.hits: dict[tuple, deque] = defaultdict(deque)

    def _allow(self, key, rate) -> bool:
        now = self.clock()
        q = self.hits[key]
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= rate:
            return False
        q.append(now)
        if len(self.hits) > 50_000:      # keep memory bounded
            self.hits.clear()
        return True

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] == "OPTIONS":
            return await self.app(scope, receive, send)
        prefix, max_size, rate = rule_for(scope["path"])
        if not self._allow((prefix, caller(scope)), rate):
            return await JSONResponse({"detail": "too many requests"}, status_code=429,
                                      headers={"Retry-After": "60"})(scope, receive, send)
        length = dict(scope.get("headers") or []).get(b"content-length")
        if length and length.isdigit() and int(length) > max_size:
            return await JSONResponse({"detail": "request too large"}, status_code=413)(scope, receive, send)
        seen = 0
        too_large = False

        async def limited():
            nonlocal seen, too_large
            msg = await receive()
            if msg["type"] == "http.request":
                seen += len(msg.get("body", b""))
                if seen > max_size:
                    too_large = True
                    raise TooLarge()
            return msg

        async def guarded_send(msg):
            if not too_large:          # once over the limit, the app's own error reply is dropped for our 413
                await send(msg)
        try:
            await self.app(scope, limited, guarded_send)
        except Exception:
            if not too_large:
                raise
        if too_large:
            await JSONResponse({"detail": "request too large"}, status_code=413)(scope, receive, send)


class TooLarge(Exception):
    pass
