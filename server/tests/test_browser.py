import os, sys, asyncio, threading
import os as _os; _os.environ.update(ONCONTROL_ENV="development", ONCONTROL_ALLOW_NO_SANDBOX="1")  # test Chromium runs as root: documented development mode
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.update(SUPABASE_URL="http://fake", SUPABASE_SECRET_KEY="x")
from app import browser_worker as bw
PAGES = {
 "/ok": b"<title>Shop</title><h1>Welcome</h1><p>All good</p>",
 "/jserr": b"<title>Bad</title><h1>Hi</h1><script>undefinedFunction()</script>",
 "/broken": b"<title>Img</title><h1>Hi</h1><img src='/missing.png'>",
}
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        b = PAGES.get(self.path)
        self.send_response(200 if b else 404); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(b or b"nf")
    def log_message(self, *a): pass
threading.Thread(target=HTTPServer(("127.0.0.1", 8820), H).serve_forever, daemon=True).start()
real_public = bw.host_problem
bw.host_problem = lambda h: None           # allow the local test server
bw._literal_private = lambda h: False
async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        base = "http://127.0.0.1:8820"
        r = await bw.run_check(b, {"url": base + "/ok", "contains": "All good"}); print("ok page   →", r["ok"], "|", r["detail"]); assert r["ok"]
        r = await bw.run_check(b, {"url": base + "/jserr"}); print("js error  →", r["ok"], "|", r["detail"]); assert not r["ok"] and "JS error" in r["detail"]
        r = await bw.run_check(b, {"url": base + "/broken"}); print("broken img→", r["ok"], "|", r["detail"]); assert not r["ok"] and "broken resource" in r["detail"]
        r = await bw.run_check(b, {"url": base + "/ok", "contains": "Checkout"}); print("text miss →", r["ok"], "|", r["detail"]); assert not r["ok"]
        bw.host_problem = real_public
        r = await bw.run_check(b, {"url": "http://127.0.0.1:8820/ok"}); print("internal  →", r["ok"], "|", r["detail"]); assert r["detail"].startswith("Blocked")
        r = await bw.run_check(b, {"url": "http://api.railway.internal/"}); print("railway   →", r["ok"], "|", r["detail"]); assert r["detail"].startswith("Blocked")
        await b.close()
asyncio.run(main()); print("browser checks ✔")

# ---------- journeys ----------
PAGES["/shop"] = b"""<title>Shop</title><h1>Shop</h1><a href='/cart'>Add to cart</a>"""
PAGES["/cart"] = b"""<title>Cart</title><h1>Your cart</h1><label for=e>Email</label><input id=e><button onclick="location.href='/done'">Checkout</button>"""
PAGES["/done"] = b"""<title>Done</title><h1>Order confirmed</h1>"""
from app.journeys import validate_steps
good = [{"action": "click", "target": "Add to cart"}, {"action": "fill", "target": "Email", "value": "a@b.c"},
        {"action": "click", "target": "Checkout"}, {"action": "expect_text", "text": "Order confirmed"},
        {"action": "expect_url", "contains": "/done"}]
bad = good[:2] + [{"action": "click", "target": "Apply coupon"}]
try:
    validate_steps([{"action": "eval", "js": "alert(1)"}]); raise SystemExit("eval accepted!")
except ValueError: pass
async def journeys():
    from playwright.async_api import async_playwright
    bw.host_problem = lambda h: None
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        r = await bw.run_check(b, {"url": "http://127.0.0.1:8820/shop", "steps": good}); print("journey ok  →", r["ok"], "|", r["detail"]); assert r["ok"]
        r = await bw.run_check(b, {"url": "http://127.0.0.1:8820/shop", "steps": bad}); print("journey bad →", r["ok"], "|", r["detail"]); assert not r["ok"] and r["detail"].startswith("Step 3")
        await b.close()
asyncio.run(journeys()); print("journeys ✔ (and arbitrary JS action rejected)")
