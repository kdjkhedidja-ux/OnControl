"""A real Chromium starts WITH its sandbox through browser_worker.launch_browser, as an unprivileged user, in
production mode. Exits 77 (reported as NOT RUN / skipped) when this machine cannot provide the sandbox
(no user namespaces or setuid helper) or has no non-root user to switch to."""
import asyncio, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
CHROME = os.environ.get("CHROMIUM_PATH") or shutil.which("google-chrome") or shutil.which("chromium")

if os.getuid() == 0:   # Chromium's sandbox needs a non-root user: re-run this file as 'nobody'
    if not shutil.which("runuser"):
        print("NOT RUN: no runuser to drop root"); sys.exit(77)
    env = {"PATH": os.environ.get("PATH", ""), "HOME": "/tmp", "CHROMIUM_PATH": CHROME or "", "PYTHONPATH": os.path.dirname(HERE)}
    r = subprocess.run(["runuser", "-u", "nobody", "--", sys.executable, os.path.abspath(__file__)], env=env, cwd="/tmp")
    sys.exit(r.returncode)

os.environ.update(SUPABASE_URL="http://fake", SUPABASE_SECRET_KEY="x", ONCONTROL_ENV="production", REQUIRE_SANDBOX="1")
os.environ.pop("ONCONTROL_ALLOW_NO_SANDBOX", None)
if not CHROME:
    print("NOT RUN: no Chromium on this machine"); sys.exit(77)
os.environ["CHROMIUM_PATH"] = CHROME
from app import browser_worker as bw

async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        try:
            b = await bw.launch_browser(pw)
        except bw.SandboxError as e:
            cause = str(e.__cause__ or e)
            if "sandbox" in cause.lower():
                print("NOT RUN: this machine cannot provide Chromium's sandbox:", cause.splitlines()[0][:160]); sys.exit(77)
            raise
        assert bw.SANDBOX["on"]
        page = await b.new_page(); await page.goto("about:blank")
        await b.close()
    print(f"real Chromium started with its sandbox as uid {os.getuid()} ✔")
asyncio.run(main())
