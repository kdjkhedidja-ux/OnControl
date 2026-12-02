import os, sys, asyncio, threading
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
real_public = bw.host_is_public
bw.host_is_public = lambda h: True           # allow the local test server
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
        bw.host_is_public = real_public
        r = await bw.run_check(b, {"url": "http://127.0.0.1:8820/ok"}); print("internal  →", r["ok"], "|", r["detail"]); assert r["detail"].startswith("Blocked")
        r = await bw.run_check(b, {"url": "http://api.railway.internal/"}); print("railway   →", r["ok"], "|", r["detail"]); assert r["detail"].startswith("Blocked")
        await b.close()
asyncio.run(main()); print("browser checks ✔")
