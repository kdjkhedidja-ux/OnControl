"""Chromium's sandbox is mandatory in production: missing or disabled enforcement is refused, a sandbox that
cannot start stops the worker (no --no-sandbox fallback), journeys never run unsandboxed, the image runs as a
non-root user, and the development opt-out needs two explicit settings outside production."""
import asyncio, os, re, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.update(SUPABASE_URL="http://fake", SUPABASE_SECRET_KEY="x")
for k in ("ONCONTROL_ENV", "REQUIRE_SANDBOX", "ONCONTROL_ALLOW_NO_SANDBOX"):
    os.environ.pop(k, None)
from app import browser_worker as bw
from app import egress

SERVER = Path(__file__).resolve().parent.parent
PROD = {"ONCONTROL_ENV": "production", "REQUIRE_SANDBOX": "1"}
DEV = {"ONCONTROL_ENV": "development", "ONCONTROL_ALLOW_NO_SANDBOX": "1"}


def refused(env):
    try:
        bw.sandbox_policy(env)
    except bw.SandboxError:
        return True
    return False

# 1. configuration: production (also the default when nothing is set) must enforce the sandbox
assert refused({}), "no settings = production; REQUIRE_SANDBOX missing must be refused"
assert refused({"ONCONTROL_ENV": "production"})
assert refused({"ONCONTROL_ENV": "production", "REQUIRE_SANDBOX": "0"})
assert refused({**PROD, "ONCONTROL_ALLOW_NO_SANDBOX": "1"}), "the development opt-out is refused in production"
assert refused({"ONCONTROL_ENV": "staging", "REQUIRE_SANDBOX": "1"})
assert bw.sandbox_policy(PROD) is False
assert bw.sandbox_policy({"ONCONTROL_ENV": "development"}) is False, "development still needs the explicit opt-out"
assert bw.sandbox_policy({**DEV, "REQUIRE_SANDBOX": "1"}) is False
assert bw.sandbox_policy(DEV) is True
print("  production config rejects missing/disabled sandbox enforcement")


# 2. launch: a fake Playwright records every Chromium launch
class FakePage:
    def __init__(self, fail): self.fail = fail
    async def goto(self, url):
        if self.fail:
            raise RuntimeError("Failed to launch: No usable sandbox!")
    async def close(self): pass

class FakeBrowser:
    def __init__(self, fail): self.fail = fail; self.closed = False
    async def new_page(self): return FakePage(self.fail)
    async def close(self): self.closed = True

class FakePW:
    def __init__(self, sandbox_works):
        self.launches = []; self.sandbox_works = sandbox_works
        self.chromium = self
    async def launch(self, **kw):
        self.launches.append(kw)
        if kw.get("chromium_sandbox") is False or "--no-sandbox" in kw.get("args", []):
            return FakeBrowser(False)
        return FakeBrowser(not self.sandbox_works)

async def launches(sandbox_works, env, uid=1001):
    pw = FakePW(sandbox_works)
    try:
        b = await bw.launch_browser(pw, env=env, uid=uid)
        return pw.launches, b, None
    except bw.SandboxError as e:
        return pw.launches, None, e

async def main():
    # valid production configuration with a working sandbox: starts, sandbox flag on, no --no-sandbox
    ls, b, err = await launches(True, PROD)
    assert b and not err and bw.SANDBOX["on"] and len(ls) == 1 and ls[0]["chromium_sandbox"] is True
    assert "--no-sandbox" not in ls[0]["args"]
    print("  valid sandbox-enabled configuration starts")
    # sandbox fails in production: the worker refuses to start, and never retries without the sandbox
    bw.SANDBOX["on"] = False
    ls, b, err = await launches(False, PROD)
    assert err and b is None and len(ls) == 1, (ls, err)
    assert all("--no-sandbox" not in l["args"] for l in ls)
    print("  fails closed when the sandbox cannot start")
    # running as root in production is refused before Chromium is even launched
    ls, b, err = await launches(True, PROD, uid=0)
    assert err and not ls
    # misconfigured production refuses before launching
    ls, b, err = await launches(True, {"ONCONTROL_ENV": "production"})
    assert err and not ls
    # development opt-out: the only path that may launch with --no-sandbox
    ls, b, err = await launches(False, DEV, uid=0)
    assert b and not err and ls[-1]["args"][0] == "--no-sandbox" and bw.SANDBOX["on"] is False

    # a journey never runs in an unsandboxed browser in production
    class NoBrowser:
        async def new_context(self, **kw): raise AssertionError("a context was created without the sandbox")
    os.environ.update(PROD)
    bw.SANDBOX["on"] = False
    r = await bw.run_check(NoBrowser(), {"url": "https://example.com/"})
    assert not r["ok"] and "sandbox" in r["detail"].lower(), r
    print("  journeys refuse to run when the sandbox is off")

asyncio.run(main())

# 3. no production path can add --no-sandbox: the flag appears once in the app, inside the development branch
src = (SERVER / "app/browser_worker.py").read_text()
hits = [m.start() for m in re.finditer(r"--no-sandbox\"", src)]
assert len(hits) == 1, hits
before = src[:hits[0]]
assert before.rfind("if not allow_unsandboxed:") > before.rfind("async def launch_browser"), "flag must sit after the fail-closed check"
assert "--no-sandbox" not in "".join(egress.CHROMIUM_ARGS)
for f in (SERVER / "app").glob("*.py"):
    if f.name != "browser_worker.py":
        assert '"--no-sandbox"' not in f.read_text(), f
print("  no production execution path launches Chromium with --no-sandbox")

# 4. the image: non-root user, sandbox enforced by default, no opt-out baked in
docker = (SERVER / "Dockerfile.browser").read_text()
users = re.findall(r"^USER\s+(\S+)", docker, re.M)
assert users and users[-1] not in ("root", "0"), users
assert re.search(r"ONCONTROL_ENV=production", docker) and re.search(r"REQUIRE_SANDBOX=1", docker)
assert "ALLOW_NO_SANDBOX=1" not in docker.split("#")[0] and not re.search(r"^ENV[^#\n]*ALLOW_NO_SANDBOX", docker, re.M)
assert "no-sandbox" not in re.findall(r"^CMD.*$", docker, re.M)[-1]
print("  Docker image runs as a non-root user with the sandbox enforced")
print("chromium sandbox is mandatory ✔")
