"""Self-healing journeys on a page where 'Menu' was renamed 'Navigation'."""
import asyncio, sys, threading
import os as _os; _os.environ.update(ONCONTROL_ENV="development", ONCONTROL_ALLOW_NO_SANDBOX="1")  # test Chromium runs as root: documented development mode
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, '.')
from playwright.async_api import async_playwright
import app.browser_worker as bw
import app.healer as healer
import app.config as config

config.ANTHROPIC_API_KEY = "test"
bw.host_problem = lambda h: None
bw._literal_private = lambda h: False
PAGE = """data:text/html,<nav><button onclick="document.body.insertAdjacentHTML('beforeend','<p>Settings panel</p>')">Navigation</button></nav>"""
STEPS = [{"action": "click", "target": "Menu"}, {"action": "expect_text", "text": "Settings panel"}]

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(PAGE.split(",", 1)[1].encode())
    def log_message(self, *a): pass
srv = HTTPServer(("127.0.0.1", 8841), H); threading.Thread(target=srv.serve_forever, daemon=True).start()

answers = []
async def fake_ask(prompt):
    assert 'button "Navigation"' in prompt and "<-- FAILED" in prompt
    return answers.pop(0)
healer._ask = fake_ask

async def run(b, cfg):
    pg_cfg = {"url": "http://127.0.0.1:8841/", "steps": STEPS, **cfg}
    # serve the page through routing so goto works
    ctx_res = await bw.run_check(b, pg_cfg)
    return ctx_res

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        allow = lambda i, st: True
        failed = []

        # 1. renamed button: AI proposes 'Navigation', it works, rest passes → ok + proposal
        answers.append({"step": {"action": "click", "target": "Navigation"}, "reason": "button renamed"})
        r = await run(b, {"_can_heal": allow, "_heal_failed": failed.append})
        print("1.", r["ok"], "|", r["detail"][:160]); assert r["ok"] and r["data"]["heal"]["new"]["target"] == "Navigation"

        # 2. AI says the element is gone → journey fails, cooldown recorded
        answers.append({"none": "no equivalent"})
        r = await run(b, {"_can_heal": allow, "_heal_failed": failed.append})
        print("2.", r["ok"], "|", r["detail"][:80]); assert not r["ok"] and failed == [0]

        # 3. AI proposes an element that doesn't lead to the expected result → not kept
        answers.append({"step": {"action": "click", "target": "Navigation"}, "reason": "x"})
        r = await run(b, {"steps": STEPS[:1] + [{"action": "expect_text", "text": "Checkout"}], "_can_heal": allow, "_heal_failed": failed.append})
        print("3.", r["ok"], "|", r["detail"][:80]); assert not r["ok"] and "heal" not in (r.get("data") or {})

        # 4. pending repair patches the run without asking the AI
        r = await run(b, {"_patches": {0: {"action": "click", "target": "Navigation"}}, "_can_heal": allow})
        print("4.", r["ok"], "|", r["detail"][:160]); assert r["ok"] and not answers

        # 5. rejected repair → no healing attempt, plain failure
        r = await run(b, {"_can_heal": lambda i, st: False})
        print("5.", r["ok"], "|", r["detail"][:60]); assert not r["ok"]
        await b.close()
    print("healer ✔")
asyncio.run(main())
