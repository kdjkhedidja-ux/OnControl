"""Server-side fetches (API/page checks, journey outline, webhooks) only reach public addresses:
direct internal URLs, redirects to internal URLs and internal webhook targets are all refused, while a
normal HTTPS site still works with its certificate verified for its own name."""
import asyncio, os, ssl, subprocess, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.update(SUPABASE_URL="http://fake", SUPABASE_SECRET_KEY="x")
import httpx
from app import egress, checks, journeys

HITS = []
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append(self.path)
        if self.path == "/redir":
            self.send_response(302); self.send_header("Location", "http://127.0.0.1:8861/secret"); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
        self.wfile.write(b"<title>ok</title><button>Sign in</button>")
    do_POST = do_GET
    def log_message(self, *a): pass
threading.Thread(target=HTTPServer(("127.0.0.1", 8861), H).serve_forever, daemon=True).start()

# HTTPS server with a certificate for "shop.test" only
d = tempfile.mkdtemp()
subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1", "-subj", "/CN=shop.test",
                "-addext", "subjectAltName=DNS:shop.test", "-keyout", f"{d}/k.pem", "-out", f"{d}/c.pem"], capture_output=True, check=True)
tls = HTTPServer(("127.0.0.1", 8862), H)
sctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); sctx.load_cert_chain(f"{d}/c.pem", f"{d}/k.pem")
tls.socket = sctx.wrap_socket(tls.socket, server_side=True)
threading.Thread(target=tls.serve_forever, daemon=True).start()

async def fake(host, port):  # "shop.test" plays a customer's public site; everything else uses the real rules
    return ("127.0.0.1", "") if host == "shop.test" else await egress.resolve_public(host, port)

async def blocked(coro):
    try:
        await coro
    except httpx.HTTPError as e:
        assert "Blocked" in str(e) or "blocked" in str(e), e
        return True
    return False

async def main():
    async with egress.public_client(resolver=fake, follow_redirects=True) as c:
        assert (await c.get("http://shop.test:8861/ok")).status_code == 200          # a public site works
        HITS.clear()
        assert await blocked(c.get("http://shop.test:8861/redir"))                   # redirect to an internal address
        assert HITS == ["/redir"], HITS                                               # ...the internal target was never hit
        for u in ["http://127.0.0.1:8861/secret", "http://localhost:8861/", "http://169.254.169.254/latest/meta-data/",
                  "http://[::1]:8861/", "http://api.railway.internal:8080/", "http://10.0.0.5/", "http://100.64.0.1/"]:
            assert await blocked(c.get(u)), u
    # HTTPS: the connection goes to the checked IP, but TLS still verifies the certificate for the real name
    cctx = ssl.create_default_context(cafile=f"{d}/c.pem")
    async with egress.public_client(resolver=fake, verify=cctx) as c:
        assert (await c.get("https://shop.test:8862/ok")).status_code == 200
    # the real API check and page check, pointed at internal addresses: refused, nothing read back
    async with egress.public_client() as http:
        r = await checks.check_api({"url": "http://127.0.0.1:8861/secret"}, http)
        assert not r["ok"] and "Blocked" in r["detail"] and "data" not in r, r
        r = await checks.check_page({"url": "http://127.0.0.1:8861/secret"}, http)
        assert not r["ok"] and "Blocked" in r["detail"], r
    r = await checks.check_ssl({"host": "127.0.0.1", "port": 8862})
    assert not r["ok"] and "Blocked" in r["detail"], r
    assert await journeys.page_outline("http://127.0.0.1:8861/") == ""
    from app import alerts
    assert await blocked(alerts._post("http://127.0.0.1:8861/hook", json={}))
asyncio.run(main())
print("server-side fetches reach public addresses only ✔")
