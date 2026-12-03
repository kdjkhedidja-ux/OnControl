"""Egress filter: a monitored page cannot reach internal addresses by sub-resource, redirect, fetch or WebSocket."""
import asyncio, os, sys, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import egress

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
    def log_message(self, *a): pass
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
        await b.close()
    secret = [p for h, p in HITS if "secret" in p or p == "/direct"]
    print("hits:", HITS, "| blocked:", proxy.blocked)
    assert not secret, secret
    assert ("shop.test:8831", "/") in HITS and proxy.blocked >= 5
asyncio.run(main()); print("egress filter ✔")
