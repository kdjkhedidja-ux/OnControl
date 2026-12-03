"""Journeys can never pay or place an order: CSS-selector clicks, Enter, form submit and script-driven
payment requests are all stopped, while an ordinary login form still works."""
import asyncio, os, sys, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.update(SUPABASE_URL="http://fake", SUPABASE_SECRET_KEY="x")
from app import browser_worker as bw, journeys, paywall

POSTS = []
PAGE = b"""<!doctype html><title>Shop</title>
<form id="login" method="post" action="/login"><input name="email" placeholder="Email"><button>Sign in</button></form>
<form id="pay" method="post" action="/place-order">
  <input name="email" placeholder="Billing email"><input name="cardnumber" placeholder="Card"><input name="cvc">
  <button id="checkout-submit" type="submit">Continue</button>
</form>
<button id="js-pay" onclick="fetch('/api/orders/confirm',{method:'POST',body:'{}'}).catch(()=>{})">Finish</button>
<button id="js-stripe" onclick="fetch('https://api.stripe.com/v1/payment_intents/pi_1/confirm',{method:'POST'}).catch(()=>{})">Go</button>
"""
class H(BaseHTTPRequestHandler):
    def _ok(self, body=PAGE):
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(body)
    def do_GET(self): self._ok()
    def do_POST(self):
        POSTS.append(self.path); self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self._ok(b"<title>done</title><h1>Welcome back</h1>" if self.path == "/login" else b"<title>paid</title>ORDER PLACED")
    def log_message(self, *a): pass
threading.Thread(target=HTTPServer(("127.0.0.1", 8871), H).serve_forever, daemon=True).start()
URL = "http://127.0.0.1:8871/"

async def run(b, steps):
    ctx = await b.new_context(); page = await ctx.new_page()
    await paywall.install(page)
    await page.goto(URL)
    ok, msg = await bw.run_steps(page, steps)
    await ctx.close()
    return ok, msg

async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        cases = {
            "click by CSS selector": [{"action": "click", "target": "#checkout-submit"}],
            "Enter in the payment form": [{"action": "fill", "target": "Billing email", "value": "a@b.c"}, {"action": "press", "key": "Enter"}],
            "script POST to an order endpoint": [{"action": "click", "target": "#js-pay"}],
            "script POST to a payment provider": [{"action": "click", "target": "#js-stripe"}],
        }
        for name, steps in cases.items():
            POSTS.clear()
            ok, msg = await run(b, steps)
            assert not ok and "would pay or place an order" in msg, (name, msg)
            assert not any(p in ("/place-order", "/api/orders/confirm") for p in POSTS), (name, POSTS)
            print(f"  blocked: {name}")
        POSTS.clear()
        ok, msg = await run(b, [{"action": "fill", "target": "Email", "value": "me@shop.test"}, {"action": "click", "target": "Sign in"},
                                {"action": "expect_text", "text": "Welcome back"}])
        assert ok and POSTS == ["/login"], (msg, POSTS)
        print("  allowed: ordinary login form")
        await b.close()
    for bad in [[{"action": "fill", "target": "Card number", "value": "4242"}], [{"action": "fill", "target": "CVC", "value": "123"}]]:
        try:
            journeys.validate_steps(bad); assert False, bad
        except ValueError as e:
            assert "card details" in str(e)
    assert paywall.is_payment_request("POST", "https://api.stripe.com/v1/tokens")
    assert not paywall.is_payment_request("GET", "https://js.stripe.com/v3/")
    assert not paywall.is_payment_request("POST", "https://shop.test/login")
asyncio.run(main())
print("journeys cannot pay ✔")
