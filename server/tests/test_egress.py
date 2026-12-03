"""Egress filter: a monitored page cannot reach internal addresses by sub-resource, redirect, fetch or WebSocket."""
import asyncio, os, sys, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.update(SUPABASE_URL="http://fake", SUPABASE_SECRET_KEY="x")
from app import egress
from app import browser_worker as bw

HITS = []
PAGE = b"""<title>Shop</title><h1>Shop</h1>
<img src="http://127.0.0.1:8831/secret-img">
<script>
fetch('http://169.254.169.254/latest/meta-data/').catch(()=>{});
fetch('http://localhost:8831/secret-fetch').catch(()=>{});
fetch('http://[::1]:8831/secret-v6').catch(()=>{});
try { new WebSocket('ws://127.0.0.1:8831/secret-ws'); } catch (e) {}
</script>"""
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append((self.headers.get("Host"), self.path))
        if self.path == "/go":
            self.send_response(302); self.send_header("Location", "http://127.0.0.1:8831/secret-redirect"); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(PAGE)
    def do_POST(self):
        HITS.append((self.headers.get("Host"), "POST " + self.path)); self.rfile.read(int(self.headers.get("Content-Length") or 0))
        loc = {"/post-private": "http://127.0.0.1:8831/secret-post", "/post-rebind": "http://rebind.test:8831/secret-rebind"}.get(self.path)
        if loc:
            self.send_response(307); self.send_header("Location", loc); self.send_header("Content-Length", "0"); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Length", "2"); self.end_headers(); self.wfile.write(b"ok")
    def log_message(self, *a): pass
from http.server import ThreadingHTTPServer as HTTPServer  # the guard's own fetches need a server that is not single-threaded
threading.Thread(target=HTTPServer(("127.0.0.1", 8831), H).serve_forever, daemon=True).start()

# unit checks of the address rules
for ip in ["10.0.0.1", "127.0.0.1", "169.254.169.254", "100.64.1.1", "fd12::1", "::1", "::ffff:10.0.0.1", "0.0.0.0", "224.0.0.1"]:
    assert egress.ip_blocked(ip), ip
for ip in ["1.1.1.1", "2606:4700:4700::1111", "8.8.8.8"]:
    assert not egress.ip_blocked(ip), ip
for h in ["localhost", "api.railway.internal", "printer.local", "x.localhost"]:
    assert egress.name_blocked(h), h

async def fake_resolver(host, port):
    # "shop.test" stands in for a customer's public site (served locally); everything else uses the real rules
    if host == "shop.test":
        return "127.0.0.1", ""
    if host == "rebind.test":          # a public-looking name that resolves to a private address
        return None, "private address"
    return await egress.resolve_public(host, port)

async def main():
    from playwright.async_api import async_playwright
    proxy = egress.EgressProxy(resolver=fake_resolver)
    port = await proxy.start()
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path="/usr/bin/google-chrome", proxy={"server": f"http://127.0.0.1:{port}"},
                                     args=["--no-sandbox"] + egress.CHROMIUM_ARGS)
        page = await b.new_page()
        await page.goto("http://shop.test:8831/", wait_until="load"); await page.wait_for_timeout(1500)
        assert await page.title() == "Shop"
        try:  # a public page that redirects to an internal address
            await page.goto("http://shop.test:8831/go", wait_until="load")
        except Exception as e:
            assert "ERR_" in str(e)
        try:
            await page.goto("http://127.0.0.1:8831/direct", wait_until="load")
        except Exception:
            pass
        # Journey context: writes are sent by the payment guard itself (redirects off). Those requests must
        # still go through the egress filter, and a 307 to an internal address must not be followed.
        ctx = await bw.new_journey_context(b); page = await ctx.new_page()
        await page.goto("http://shop.test:8831/", wait_until="load")
        for path in ("/post-ok", "/post-private", "/post-rebind"):
            await page.evaluate("p => fetch(p, {method: 'POST', body: 'x'}).catch(() => {})", path)
        await page.wait_for_timeout(1500)
        await ctx.close()
        assert ("shop.test:8831", "POST /post-ok") in HITS, "the guard's own request did not go through the egress proxy"
        await b.close()
    secret = [p for h, p in HITS if "secret" in p or p == "/direct"]
    print("hits:", HITS, "| blocked:", proxy.blocked)
    assert not secret, secret
    assert ("shop.test:8831", "/") in HITS and proxy.blocked >= 5
asyncio.run(main()); print("egress filter ✔")
