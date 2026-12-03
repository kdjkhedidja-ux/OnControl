"""Test-account values given in their own fields: the AI only ever sees {{login}}/{{password}}, the browser
types the real values (the site only lets the right password in), the recorded steps keep the placeholders,
and every message to the AI is masked (the description is no longer exempt)."""
import asyncio, json, sys, threading
import os as _os; _os.environ.update(ONCONTROL_ENV="development", ONCONTROL_ALLOW_NO_SANDBOX="1")  # test Chromium runs as root: documented development mode
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, '.')
from playwright.async_api import async_playwright
import app.explorer as ex
import app.browser_worker as bw
from app import redact

APP = """<html><body><div id=root></div><script>
const R = document.getElementById('root');
R.innerHTML = '<label>Email<input name=e></label><label>Password<input id=pw type=password></label><button id=go>Sign in</button>';
go.onclick = () => { R.innerHTML = (document.querySelector('[name=e]').value === 'qa@shop.test' && pw.value === 'S3cret!Real')
  ? '<h1>Calendar</h1>' : '<h1>Wrong password</h1>'; };
</script></body></html>"""
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(APP.encode())
    def log_message(self, *a): pass
threading.Thread(target=HTTPServer(("127.0.0.1", 8832), H).serve_forever, daemon=True).start()
bw.host_problem = ex.host_problem = lambda h: None
bw._literal_private = ex._literal_private = lambda h: False

SECRETS = {"login": "qa@shop.test", "password": "S3cret!Real"}
SCRIPT = [
    {"step": {"action": "fill", "target": "Email", "value": "{{login}}"}},
    {"step": {"action": "fill", "target": "Password", "value": "{{password}}"}},
    {"step": {"action": "click", "target": "Sign in"}},
    {"step": {"action": "expect_text", "text": "Calendar"}},
    {"done": True},
]
sent = []
async def fake_ask(history, model=None):
    # exactly what would go to the AI provider: the same masking as the real request
    sent.append(json.dumps(redact.payload({"messages": history})["messages"]))
    return SCRIPT.pop(0)
ex._ask = fake_ask

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        steps = await ex.explore(b, "http://127.0.0.1:8832/", "log in with the test account; password: Leaked99 if asked", None, None, SECRETS)
        await b.close()
    blob = "\n".join(sent)
    assert "S3cret!Real" not in blob and "qa@shop.test" not in blob, "real test-account values reached the AI"
    assert "{{password}}" in blob and "Leaked99" not in blob, "description must be masked too"
    assert [s.get("value") for s in steps if s["action"] == "fill"] == ["{{login}}", "{{password}}"]
    assert steps[-1] == {"action": "expect_text", "text": "Calendar"}   # the browser typed the real password
    print("test account never reaches the AI ✔")
asyncio.run(main())
