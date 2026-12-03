"""Explorer plumbing on a JS-only app: landing → Sign in → form → dashboard. AI is scripted."""
import asyncio, json, sys, threading
import os as _os; _os.environ.update(ONCONTROL_ENV="development", ONCONTROL_ALLOW_NO_SANDBOX="1")  # test Chromium runs as root: documented development mode
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, '.')
from playwright.async_api import async_playwright
import app.explorer as ex
import app.browser_worker as bw

APP = """<html><body><div id=root></div><script>
const R = document.getElementById('root');
function landing(){ R.innerHTML = '<a href="#">Pricing</a><button id=si>Sign in</button>'; si.onclick = signin; }
function signin(){ R.innerHTML = '<h1>Welcome back</h1><label>Email<input name=e></label><label>Password<input type=password></label><button id=go>Sign in</button>';
  go.onclick = () => { R.innerHTML = '<nav><button>Menu</button></nav><h1>Calendar</h1>'; location.hash = '#/calendar'; }; }
landing();
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(APP.encode())
    def log_message(self, *a): pass

srv = HTTPServer(("127.0.0.1", 8831), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
bw.host_problem = ex.host_problem = lambda h: None
bw._literal_private = ex._literal_private = lambda h: False

SCRIPT = [
    {"step": {"action": "fill", "target": "Email", "value": "t@x.io"}},      # not there yet → fails
    {"step": {"action": "click", "target": "Sign in"}},
    {"step": {"action": "fill", "target": "Email", "value": "t@x.io"}},
    {"step": {"action": "fill", "target": "Password", "value": "pw"}},
    {"step": {"action": "click", "target": "Sign in"}},
    {"done": True},                                                          # no proof yet → asked again
    {"step": {"action": "expect_url", "contains": "calendar"}},
    {"done": True},
]
seen = []
async def fake_ask(history, model=None):
    seen.append(history[-1]["content"])
    return SCRIPT.pop(0)
ex._ask = fake_ask

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        prog = []
        async def progress(t, s): prog.append(t)
        steps = await ex.explore(b, "http://127.0.0.1:8831/", "sign in and reach the calendar", progress)
        await b.close()
    print([s["action"] for s in steps]); print(prog)
    assert [s["action"] for s in steps] == ["click", "fill", "fill", "click", "expect_url"]
    assert "FAILED" in seen[1] and 'button "Sign in"' in seen[0]
    replay = None
    async with async_playwright() as p:
        b = await p.chromium.launch(); replay = await bw.run_check(b, {"url": "http://127.0.0.1:8831/", "steps": steps}); await b.close()
    print("replay:", replay["ok"], replay["detail"]); assert replay["ok"]
    print("explorer ✔")
asyncio.run(main())
