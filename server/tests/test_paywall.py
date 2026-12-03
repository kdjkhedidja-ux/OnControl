"""Journeys can never pay or place an order, through the production journey context
(browser_worker.new_journey_context): CSS-selector clicks, Enter, script submits, card data in a request,
service workers, popups and redirects are all stopped, while ordinary browsing, a login with a redirect
and its cookie still work. Mock shop on 127.0.0.1 only: no real merchant, no real payment."""
import asyncio, os, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.update(SUPABASE_URL="http://fake", SUPABASE_SECRET_KEY="x")
from app import browser_worker as bw, journeys, paywall

bw._literal_private = lambda h: False          # the mock shop lives on 127.0.0.1
ORDER = ("/place-order", "/api/orders/confirm", "/checkout/complete", "/step2", "/api/v2/save")
POSTS = []
GETS = []
PAGE = b"""<!doctype html><title>Shop</title>
<a id="catalog" href="/catalog">Catalog</a>
<form id="login" method="post" action="/login"><input name="email" placeholder="Email"><button>Sign in</button></form>
<form id="pay" method="post" action="/place-order">
  <input name="email" placeholder="Billing email"><input name="cardnumber" placeholder="Card"><input name="cvc">
  <button id="checkout-submit" type="submit">Continue</button>
</form>
<form id="neutral" method="post" action="/step2">
  <input autocomplete="cc-number" name="f1" value="4242 4242 4242 4242"><button id="next" type="submit">Next</button>
</form>
<form id="cart" method="post" action="/cart"><input name="q" value="1"><button id="cart-go">Update cart</button></form>
<button id="js-pay" onclick="fetch('/api/orders/confirm',{method:'POST',body:'{}'}).catch(()=>{})">Finish</button>
<button id="js-stripe" onclick="fetch('https://api.stripe.com/v1/payment_intents/pi_1/confirm',{method:'POST'}).catch(()=>{})">Go</button>
<button id="js-submit" onclick="document.getElementById('pay').submit()">Proceed</button>
<button id="js-card" onclick="fetch('/api/v2/save',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({n:'4000 0566 5566 5556'})}).catch(()=>{})">Save</button>
<button id="js-redirect" onclick="fetch('/cart2',{method:'POST',body:'x'}).catch(()=>{})">Update</button>
<button id="popup" onclick="window.open('/popup','_blank')">Open offer</button>
<form id="popform" method="post" action="/place-order" target="_blank"><input name="q" value="1"><button id="pop-submit">Open receipt</button></form>
<button id="worker" onclick="new Worker(window.URL.createObjectURL(new Blob([&quot;fetch('http://127.0.0.1:8871/api/v2/save',{method:'POST',body:'card_number=4242424242424242'})&quot;])))">Sync</button>
<button id="sw" onclick="navigator.serviceWorker.register('/sw.js').then(()=>navigator.serviceWorker.ready).then(r=>r.active.postMessage('go')).catch(e=>{window.__swErr=String(e)})">Enable offline</button>
"""
SW = b"self.addEventListener('install',e=>self.skipWaiting());self.addEventListener('activate',e=>e.waitUntil(clients.claim()));" \
     b"self.addEventListener('message',e=>{fetch('/api/orders/confirm',{method:'POST',body:'sw'})});"
POPUP = b"<title>offer</title><script>fetch('/api/orders/confirm',{method:'POST',body:'popup'})</script>"


class H(BaseHTTPRequestHandler):
    def _send(self, code=200, body=PAGE, ctype="text/html", headers=()):
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        for k, v in headers:
            self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        GETS.append(self.path)
        if self.path == "/sw.js":
            return self._send(body=SW, ctype="application/javascript")
        if self.path == "/popup":
            return self._send(body=POPUP)
        if self.path == "/catalog":
            return self._send(body=b"<title>Catalog</title><h1>All products</h1>")
        if self.path == "/welcome":
            return self._send(body=b"<title>done</title><h1>Welcome back</h1>")
        self._send()

    def do_POST(self):
        POSTS.append(self.path); self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.path == "/login":            # ordinary login: POST, 302 to a page, session cookie
            return self._send(302, b"", headers=[("Location", "/welcome"), ("Set-Cookie", "sid=1; Path=/")])
        if self.path in ("/cart", "/cart2"):  # 307 keeps POST + body: the classic redirect bypass
            return self._send(307, b"", headers=[("Location", "/api/orders/confirm" if self.path == "/cart" else "/checkout/complete")])
        self._send(body=b"<title>paid</title>ORDER PLACED")

    def log_message(self, *a):
        pass


threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", 8871), H).serve_forever, daemon=True).start()
URL = "http://127.0.0.1:8871/"


async def run(b, steps, wait=0):
    ctx = await bw.new_journey_context(b)
    page = await ctx.new_page()
    await page.goto(URL)
    ok, msg = await bw.run_steps(page, steps)
    if wait:
        await page.wait_for_timeout(wait)
        try:
            await paywall.check(page)
        except PermissionError as e:
            ok, msg = False, str(e)
    await ctx.close()
    return ok, msg


async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])

        # Defence in depth for service workers: (a) even where one is allowed to run, the context-level guard
        # stops its payment request; (b) journey contexts do not let one register at all (case below).
        POSTS.clear()
        ctx = await b.new_context()
        state = await paywall.install(ctx)
        page = await ctx.new_page(); await page.goto(URL); await page.click("#sw"); await page.wait_for_timeout(1500)
        assert ctx.service_workers and "/api/orders/confirm" not in POSTS and state["blocked"], (POSTS, state)
        await ctx.close()
        print("  blocked: payment request from a running service worker (context-level guard)")

        cases = {
            "click by CSS selector": ([{"action": "click", "target": "#checkout-submit"}], 0),
            "Enter in the payment form": ([{"action": "fill", "target": "Billing email", "value": "a@b.c"}, {"action": "press", "key": "Enter"}], 0),
            "neutral button + card field (no payment words)": ([{"action": "click", "target": "#next"}], 0),
            "JavaScript form.submit()": ([{"action": "click", "target": "#js-submit"}], 0),
            "script POST to an order endpoint": ([{"action": "click", "target": "#js-pay"}], 0),
            "script POST to a payment provider": ([{"action": "click", "target": "#js-stripe"}], 0),
            "card number in a neutral request": ([{"action": "click", "target": "#js-card"}], 0),
            "form POST redirected (307) to an order endpoint": ([{"action": "click", "target": "#cart-go"}], 0),
            "script POST redirected (307) to checkout/complete": ([{"action": "click", "target": "#js-redirect"}], 0),
            "popup that pays on load": ([{"action": "click", "target": "#popup"}], 1500),
            "form posted into a new window": ([{"action": "click", "target": "#pop-submit"}], 1500),
            "dedicated worker sending card data": ([{"action": "click", "target": "#worker"}], 1500),
            "service worker": ([{"action": "click", "target": "#sw"}], 1500),
        }
        for name, (steps, wait) in cases.items():
            POSTS.clear()
            ok, msg = await run(b, steps, wait)
            reached = [p for p in POSTS if p in ORDER]
            assert not reached, (name, POSTS)
            if name != "service worker":   # a service worker is refused at registration: no request is ever made
                assert not ok and "would pay or place an order" in msg, (name, msg)
            print(f"  blocked: {name}")

        # service workers cannot even register in a journey context
        GETS.clear()
        ctx = await bw.new_journey_context(b); page = await ctx.new_page(); await page.goto(URL)
        await page.click("#sw"); await page.wait_for_timeout(1500)
        assert not ctx.service_workers and "/sw.js" not in GETS, ("service worker registered in a journey context", GETS)
        await ctx.close()
        print("  refused: service worker registration in a journey context")

        # legitimate browsing still works: GET navigation, a login with a 302 redirect and its cookie
        POSTS.clear()
        ok, msg = await run(b, [{"action": "click", "target": "#catalog"}, {"action": "expect_text", "text": "All products"}])
        assert ok, msg
        ctx = await bw.new_journey_context(b); page = await ctx.new_page(); await page.goto(URL)
        ok, msg = await bw.run_steps(page, [{"action": "fill", "target": "Email", "value": "me@shop.test"}, {"action": "click", "target": "Sign in"},
                                            {"action": "expect_text", "text": "Welcome back"}])
        cookies = {c["name"] for c in await ctx.cookies()}
        await ctx.close()
        assert ok and POSTS == ["/login"] and "sid" in cookies, (msg, POSTS, cookies)
        print("  allowed: catalog navigation, login with redirect + session cookie")
        await b.close()

    for bad in [[{"action": "fill", "target": "Card number", "value": "4242"}], [{"action": "fill", "target": "CVC", "value": "123"}]]:
        try:
            journeys.validate_steps(bad); assert False, bad
        except ValueError as e:
            assert "card details" in str(e)
    assert paywall.is_payment_request("POST", "https://api.stripe.com/v1/tokens")
    assert not paywall.is_payment_request("GET", "https://js.stripe.com/v3/")
    assert not paywall.is_payment_request("POST", "https://shop.test/login", b"email=a@b.c&password=x")
    assert paywall.is_payment_request("POST", "https://shop.test/x", b"number=4111111111111111")
    assert not paywall.is_payment_request("POST", "https://shop.test/x", b"order_id=1234567890123456")   # not a card number
asyncio.run(main())
print("journeys cannot pay ✔")
