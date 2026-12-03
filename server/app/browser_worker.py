"""Browser checks: a real headless Chromium loads the page like a visitor and measures it.

Runs as its own Railway service (heavy: Chromium), sharing the API's code and database.
Checks of kind "browser" have config:
  {"url": "...", "max_lcp_ms": 4000, "max_cls": 0.25, "max_load_ms": 10000,
   "contains": "optional text", "fail_on_js_errors": true}
"""
import asyncio
import json
import ipaddress
import logging
import os
import re
import socket
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from . import config, db, incidents
from . import paywall
from .journeys import describe, validate_steps

log = logging.getLogger("oncontrol.browser")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140 Safari/537.36 OnControlBot/0.1"
TICK = int(os.environ.get("BROWSER_TICK", "30"))

INIT_JS = """
window.__oc = { lcp: 0, cls: 0 };
try {
  new PerformanceObserver(l => { for (const e of l.getEntries()) window.__oc.lcp = e.renderTime || e.loadTime || e.startTime; })
    .observe({ type: 'largest-contentful-paint', buffered: true });
  new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__oc.cls += e.value; })
    .observe({ type: 'layout-shift', buffered: true });
} catch (e) {}
"""


def _blocked_ip(ip: str) -> bool:
    from .egress import ip_blocked  # one definition of "not public" for the pre-check and the proxy
    return ip_blocked(ip)


def host_problem(host: str | None) -> str | None:
    """SSRF guard: never let a customer's URL make us browse internal addresses.
    Returns None when the host is safe, otherwise a human-readable reason. DNS lookups are retried,
    so a one-off resolver hiccup is not reported as an outage (or mislabelled as a private address)."""
    if not host or host == "localhost" or host.endswith((".internal", ".local")):
        return "Blocked: URL points to a private address"
    for attempt in range(3):
        try:
            infos = socket.getaddrinfo(host, None)
            break
        except (OSError, UnicodeError):
            if attempt == 2:
                return f"DNS lookup failed for {host} (the domain did not resolve)"
            time.sleep(1.5 * (attempt + 1))
    try:
        if any(_blocked_ip(i[4][0]) for i in infos):
            return f"Blocked: {host} resolves to a private address"
    except ValueError:
        return f"Blocked: {host} resolves to an invalid address"
    return None


def host_is_public(host: str | None) -> bool:
    return host_problem(host) is None


def _literal_private(host: str | None) -> bool:
    try:
        return _blocked_ip(host or "")
    except ValueError:
        return bool(host) and (host == "localhost" or host.endswith((".internal", ".local")))


CSS_LIKE = re.compile(r"^(css=|[#.\[]|[a-z0-9]+[#.\[])", re.I)


FIELD_SEL = "input:not([type=hidden]):not([type=submit]):not([type=button]):not([type=checkbox]):not([type=radio]), textarea, select, [contenteditable=true]"


def _field_candidates(page, target: str):
    t = target.strip()
    low = t.lower()
    yield page.get_by_label(t, exact=True)
    yield page.get_by_placeholder(t, exact=True)
    yield page.get_by_role("textbox", name=t, exact=True)
    if "password" in low or "mot de passe" in low or "كلمة" in t:
        yield page.locator("input[type=password]")
    if "mail" in low or "بريد" in t:
        yield page.locator("input[type=email], input[name*=mail i], input[id*=mail i]")
    safe = re.sub(r"[^\w-]", "", low)
    if safe:
        yield page.locator(f"input[name*={safe} i], input[id*={safe} i], textarea[name*={safe} i]")
    yield page.get_by_label(t)
    yield page.get_by_placeholder(t)
    yield page.get_by_role("textbox", name=t)


def _click_candidates(page, target: str):
    for exact in (True, False):
        yield page.get_by_role("button", name=target, exact=exact)
        yield page.get_by_role("link", name=target, exact=exact)
        yield page.get_by_role("menuitem", name=target, exact=exact)
        yield page.get_by_role("tab", name=target, exact=exact)
    yield page.get_by_label(target)
    yield page.get_by_text(target, exact=False)


async def _usable(loc, field: bool):
    n = min(await loc.count(), 5)
    for k in range(n):
        el = loc.nth(k)
        try:
            if not await el.is_visible():
                continue
            if field and not (await el.evaluate(f"e => e.matches({json.dumps(FIELD_SEL)})") and await el.is_editable()):
                continue
            return el
        except Exception:
            continue
    return None


async def locate(page, target: str, timeout_ms: int = 10000, field: bool = False):
    """Find an element by visible text / label / placeholder, or by CSS selector. Polls until it appears.
    For fields (fill), only real editable inputs count, so a 'Forgot password?' link or a
    'Show password' button never wins over the password box itself."""
    deadline = time.monotonic() + timeout_ms / 1000
    while True:
        cands = [page.locator(target.removeprefix("css="))] if CSS_LIKE.match(target) else \
            (_field_candidates(page, target) if field else _click_candidates(page, target))
        for cand in cands:
            el = await _usable(cand, field)
            if el is not None:
                return el
        if time.monotonic() > deadline:
            raise LookupError(f"{'field' if field else 'element'} '{target[:60]}' not found")
        await page.wait_for_timeout(300)


COVER_JS = r"""e => {
  const r = e.getBoundingClientRect(); const x = r.left + r.width / 2, y = r.top + r.height / 2;
  const top = document.elementFromPoint(x, y);
  if (!top || top === e || e.contains(top) || top.contains(e)) return null;
  const cls = (typeof top.className === 'string' ? top.className : '').trim().split(/\s+/).slice(0, 2).join('.');
  const txt = (top.innerText || top.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 30);
  return top.tagName.toLowerCase() + (top.id ? '#' + top.id : '') + (cls ? '.' + cls : '') + (txt ? ` "${txt}"` : '');
}"""


async def smart_click(page, target: str) -> str | None:
    """Click like a patient user. Returns None, or a note when the click needed help.
    1) normal click; 2) re-find the element (SPA re-render) and retry; 3) press Escape to close a stray
    popup/drawer and retry; 4) last resort: script click, reported as a note naming what covers the element."""
    el = await locate(page, target)
    try:
        await el.click(timeout=4000)
        return None
    except Exception:
        pass
    el = await locate(page, target, timeout_ms=4000)
    try:
        await el.scroll_into_view_if_needed(timeout=2000)
        await el.click(timeout=3000)
        return None
    except Exception:
        pass
    covered = None
    try:
        covered = await el.evaluate(COVER_JS)
    except Exception:
        pass
    if covered:
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(400)
        try:
            el = await locate(page, target, timeout_ms=3000)
            await el.click(timeout=3000)
            return f"'{target[:40]}' was covered by {covered}; closed it with Escape"
        except Exception:
            pass
    el = await locate(page, target, timeout_ms=3000)
    await el.evaluate("e => e.click()")
    return (f"'{target[:40]}' is covered by {covered} (a visitor may not be able to click it); clicked it by script"
            if covered else f"'{target[:40]}' never stopped moving or re-rendering; clicked it by script")


async def run_steps(page, steps: list[dict], notes: list | None = None, state: dict | None = None) -> tuple[bool, str]:
    notes = notes if notes is not None else []
    for n, st in enumerate(steps, 1):
        if state is not None:
            state["failed"] = n - 1
        try:
            await paywall.check(page)   # a payment the previous step triggered asynchronously (fetch, timers)
            a = st["action"]
            if a == "goto":
                problem = await asyncio.to_thread(host_problem, urlparse(st["url"]).hostname)
                if problem:
                    raise LookupError(problem)
                await page.goto(st["url"], wait_until="load", timeout=30000)
            elif a == "click":
                note = await smart_click(page, st["target"])
                if note:
                    notes.append(f"step {n}: {note}")
                await paywall.check(page)
                await page.wait_for_load_state("load", timeout=15000)
            elif a == "fill":
                await (await locate(page, st["target"], field=True)).fill(st["value"], timeout=10000)
            elif a == "press":
                await page.keyboard.press(st["key"])
                await paywall.check(page)
                await page.wait_for_load_state("load", timeout=15000)
            elif a == "expect_text":
                await page.get_by_text(st["text"], exact=False).first.wait_for(state="visible", timeout=10000)
            elif a == "expect_url":
                deadline = time.monotonic() + 10
                while st["contains"] not in page.url:
                    if time.monotonic() > deadline:
                        raise LookupError(f"URL is {page.url[:80]}")
                    await page.wait_for_timeout(250)
            elif a == "wait":
                await page.wait_for_timeout(st["ms"])
        except Exception as e:
            msg = str(e).splitlines()[0] if str(e) else type(e).__name__
            if "Timeout" in type(e).__name__ or "Timeout" in msg:
                msg = "timed out"
            return False, f"Step {n} ({describe(st)}): {msg[:120]}{await snapshot(page)}"
    try:  # anything the last step fired late
        if steps and steps[-1]["action"] in ("click", "press"):
            await page.wait_for_timeout(400)
        await paywall.check(page)
    except PermissionError as e:
        return False, f"Step {len(steps)} ({describe(steps[-1])}): {e}"
    if state is not None:
        state["failed"] = None
    return True, ""


SNAPSHOT_JS = r"""() => {
  const vis = (e) => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const name = (e) => (e.getAttribute('aria-label') || e.innerText || e.getAttribute('title') || e.value || '').trim().replace(/\s+/g, ' ').slice(0, 40);
  const seen = new Set(), clickable = [];
  for (const e of document.querySelectorAll('button, a[href], [role=button], [role=link], [role=menuitem], [role=tab], input[type=submit]')) {
    const n = name(e); if (n && vis(e) && !seen.has(n)) { seen.add(n); clickable.push(n); } if (clickable.length >= 15) break; }
  const errs = [];
  for (const e of document.querySelectorAll('[role=alert], [aria-live], .error, .alert, [class*=error i], [class*=toast i]')) {
    const t = (e.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 100); if (t && vis(e) && !errs.includes(t)) errs.push(t); if (errs.length >= 2) break; }
  return { clickable, errs };
}"""


async def snapshot(page) -> str:
    """What the browser actually saw when a step failed: visible error messages and clickable names."""
    try:
        snap = await page.evaluate(SNAPSHOT_JS)
    except Exception:
        return ""
    out = ""
    if snap.get("errs"):
        out += " · Page says: " + " | ".join(f"'{e}'" for e in snap["errs"])
    if snap.get("clickable"):
        out += " · Visible buttons/links: " + ", ".join(snap["clickable"])
    return out


async def new_journey_context(browser, **kw):
    """A browser context for journeys and the recording AI: service workers blocked (their requests would
    escape interception), the payment guard armed on every page/popup/frame/worker, internal hosts refused."""
    kw.setdefault("viewport", {"width": 1366, "height": 768})
    kw.setdefault("user_agent", UA)
    ctx = await browser.new_context(service_workers="block", ignore_https_errors=False, **kw)
    await paywall.install(ctx, deny=_literal_private)   # journeys never pay or place an order

    async def guard(route):  # registered last, so it runs first: internal hosts never get a request
        if _literal_private(urlparse(route.request.url).hostname):
            await route.abort()
        else:
            await route.fallback()
    await ctx.route("**/*", guard)
    return ctx


async def run_check(browser, cfg: dict) -> dict:
    try:
        require_sandbox()
    except SandboxError as e:
        return {"ok": False, "detail": str(e)}
    url = cfg["url"]
    problem = await asyncio.to_thread(host_problem, urlparse(url).hostname)
    if problem:
        return {"ok": False, "detail": problem}
    ctx = await new_journey_context(browser)
    page = await ctx.new_page()
    js_errors, console_errors, failed = [], [], []
    origin = urlparse(url).hostname
    page.on("pageerror", lambda e: js_errors.append(str(e)[:200]))
    page.on("console", lambda m: m.type == "error" and console_errors.append(m.text[:200]))
    page.on("response", lambda r: r.status >= 400 and failed.append(f"{r.status} {r.url[:140]}"))
    page.on("requestfailed", lambda r: failed.append(f"{r.failure or 'failed'} {r.url[:140]}"))

    await page.add_init_script(INIT_JS)

    try:
        t0 = time.monotonic()
        resp = await page.goto(url, wait_until="load", timeout=cfg.get("timeout_ms", 30000))
        load_ms = int((time.monotonic() - t0) * 1000)
        await page.wait_for_timeout(2500)  # let LCP/CLS settle
        m = await page.evaluate("""() => {
          const n = performance.getEntriesByType('navigation')[0] || {};
          return { lcp: Math.round(window.__oc?.lcp || 0), cls: Math.round((window.__oc?.cls || 0) * 1000) / 1000,
                   ttfb: Math.round(n.responseStart || 0), requests: performance.getEntriesByType('resource').length,
                   title: document.title.slice(0, 120) };
        }""")
        body = await page.content() if cfg.get("contains") else ""
        status = resp.status if resp else 0
        journey_ok, journey_msg, journey_ms, notes, heal = True, "", 0, [], None
        if cfg.get("steps"):
            t1 = time.monotonic()
            steps = validate_steps(cfg["steps"])
            patches = cfg.get("_patches") or {}          # pending AI repairs, used until the owner decides
            for i, fix in patches.items():
                if i < len(steps):
                    steps[i] = fix
                    notes.append(f"step {i + 1} uses an AI repair awaiting your review")
            state = {}
            journey_ok, journey_msg = await run_steps(page, steps, notes, state)
            i = state.get("failed")
            heal_ok = cfg.get("_can_heal")
            if not journey_ok and i is not None and i not in patches and heal_ok and heal_ok(i, steps[i]):
                from . import healer
                fix = await healer.propose(page, steps, i, journey_msg)
                rest_ok, _ = (await run_steps(page, steps[i + 1:], notes)) if fix else (False, "")
                if fix and rest_ok:
                    heal = {"index": i, "old": steps[i], "new": fix["step"], "reason": fix["reason"]}
                    notes.append(f"step {i + 1} repaired by AI ({describe(steps[i])} → {describe(fix['step'])}); review it in the dashboard")
                    journey_ok, journey_msg = True, ""
                elif cfg.get("_heal_failed"):
                    cfg["_heal_failed"](i)
            journey_ms = int((time.monotonic() - t1) * 1000)
    except Exception as e:
        shot = await _screenshot(page)
        await ctx.close()
        return {"ok": False, "detail": f"{type(e).__name__}: {str(e).splitlines()[0][:200]}", "_shot": shot}
    shot = None if journey_ok else await _screenshot(page)
    await ctx.close()

    data = {**m, "load_ms": load_ms, "status": status, "journey_ms": journey_ms, "js_errors": js_errors[:5],
            "console_errors": console_errors[:5], "failed_requests": failed[:10], "notes": notes[:5]}
    if heal:
        data["heal"] = heal
    problems = []
    if not journey_ok:
        problems.append(journey_msg)
    if status >= 400:
        problems.append(f"HTTP {status}")
    if cfg.get("contains") and cfg["contains"] not in body:
        problems.append(f"missing '{cfg['contains']}'")
    if cfg.get("fail_on_js_errors", True) and js_errors:
        problems.append(f"{len(js_errors)} JS error(s): {js_errors[0][:80]}")
    own_failed = [f for f in failed if origin and origin in f]
    if own_failed:
        problems.append(f"{len(own_failed)} broken resource(s): {own_failed[0][:80]}")
    if m["lcp"] and m["lcp"] > cfg.get("max_lcp_ms", 4000):
        problems.append(f"slow LCP {m['lcp'] / 1000:.1f} s")
    if m["cls"] > cfg.get("max_cls", 0.25):
        problems.append(f"layout shift CLS {m['cls']}")
    if load_ms > cfg.get("max_load_ms", 10000):
        problems.append(f"slow load {load_ms / 1000:.1f} s")

    summary = f"LCP {m['lcp'] / 1000:.1f} s · CLS {m['cls']} · load {load_ms / 1000:.1f} s"
    if cfg.get("steps"):
        summary = f"{len(cfg['steps'])} steps passed in {journey_ms / 1000:.1f} s · " + summary
        if notes:
            summary += " · note: " + "; ".join(notes)
    return {"ok": not problems, "detail": ("; ".join(problems) if problems else summary)[:480],
            "latency_ms": load_ms, "data": data, "_shot": shot}


VAULT = re.compile(r"^vault:[0-9a-f-]{36}$")


async def _reveal(check_id: str, steps: list) -> list:
    """Journey values live in Supabase Vault; fetch this check's own values just for this run."""
    if not any(isinstance(s, dict) and VAULT.match(str(s.get("value", ""))) for s in steps):
        return steps
    try:
        revealed = await db.rpc("journey_steps_revealed", {"p_check": check_id})
        return revealed if isinstance(revealed, list) and len(revealed) == len(steps) else steps
    except Exception:
        log.warning("could not reveal journey values for %s", check_id)
        return steps


def _reveal_patches(cfg: dict, sealed: list):
    """Pending repairs of a fill step carry the vault reference: use the revealed value instead."""
    plain = {s.get("value"): r.get("value") for s, r in zip(sealed, cfg["steps"]) if isinstance(s, dict) and VAULT.match(str(s.get("value", "")))}
    for i, st in (cfg.get("_patches") or {}).items():
        if st.get("action") == "fill" and st.get("value") in plain:
            cfg["_patches"][i] = {**st, "value": plain[st["value"]]}


def _reseal(heal: dict, sealed: list | None) -> dict:
    if not sealed or heal["old"].get("action") != "fill" or heal["index"] >= len(sealed):
        return heal
    ref = sealed[heal["index"]].get("value")
    return {**heal, "old": {**heal["old"], "value": ref}, "new": {**heal["new"], "value": ref}}


async def _attach_repairs(c: dict, cfg: dict):
    """Pending repairs patch the journey; rejected ones are never proposed again; AI is not retried for 6 h."""
    from . import healer
    rows = await db.select("journey_repairs", {"check_id": f"eq.{c['id']}", "status": "in.(pending,rejected)",
                                               "select": "step_index,old_step,new_step,status"})
    cfg["_patches"] = {r["step_index"]: r["new_step"] for r in rows if r["status"] == "pending"}
    rejected = {(r["step_index"], json.dumps(r["old_step"], sort_keys=True)) for r in rows if r["status"] == "rejected"}
    cfg["_can_heal"] = lambda i, st: (i, json.dumps(st, sort_keys=True)) not in rejected and healer.can_try(c["id"], i)
    cfg["_heal_failed"] = lambda i: healer.failed_attempt(c["id"], i)


async def _screenshot(page) -> bytes | None:
    try:
        return await page.screenshot(type="jpeg", quality=60, timeout=5000)
    except Exception:
        return None


def _due(c: dict, now: datetime) -> bool:
    last = c.get("last_checked_at")
    return not last or datetime.fromisoformat(last) + timedelta(seconds=c["interval_seconds"]) <= now


SANDBOX = {"on": False}


class SandboxError(RuntimeError):
    pass


def sandbox_policy(env=None) -> bool:
    """Whether Chromium may run WITHOUT its sandbox. Production (the default) never may.

    Production: REQUIRE_SANDBOX must be set to 1 (the browser image sets it) and the worker must not be root.
    Development only: ONCONTROL_ENV=development plus ONCONTROL_ALLOW_NO_SANDBOX=1 allows --no-sandbox,
    for laptops and containers where Chromium's sandbox cannot start. Anything else is refused."""
    env = os.environ if env is None else env
    mode = env.get("ONCONTROL_ENV", "production").strip().lower()
    if mode not in ("production", "development"):
        raise SandboxError(f"ONCONTROL_ENV must be 'production' or 'development', not {mode!r}")
    if mode == "production":
        if env.get("REQUIRE_SANDBOX") != "1":
            raise SandboxError("production requires REQUIRE_SANDBOX=1: the browser worker never runs Chromium without its sandbox")
        if env.get("ONCONTROL_ALLOW_NO_SANDBOX"):
            raise SandboxError("ONCONTROL_ALLOW_NO_SANDBOX is a development-only setting; remove it in production")
        return False
    return env.get("ONCONTROL_ALLOW_NO_SANDBOX") == "1" and env.get("REQUIRE_SANDBOX") != "1"


async def launch_browser(pw, env=None, uid=None):
    """Chromium with its own sandbox (renderer processes isolated from the worker), behind the egress filter.
    Fails closed: if the sandbox cannot start, the worker refuses to start (no silent --no-sandbox)."""
    from .egress import launch_filtered
    env = os.environ if env is None else env
    uid = os.getuid() if uid is None else uid
    allow_unsandboxed = sandbox_policy(env)
    if uid == 0 and not allow_unsandboxed:
        raise SandboxError("the browser worker must not run as root (Chromium's sandbox needs an unprivileged user)")
    exe = env.get("CHROMIUM_PATH") or None
    browser = None
    try:
        browser, _ = await launch_filtered(pw, executable_path=exe, chromium_sandbox=True, args=["--disable-dev-shm-usage"])
        page = await browser.new_page()          # the sandbox fails at the first renderer, not at launch
        await page.goto("about:blank")
        await page.close()
        SANDBOX["on"] = True
        log.info("chromium sandbox: ON (running as uid %s)", uid)
        return browser
    except Exception as e:
        if browser is not None:
            try:
                await browser.close()
            except Exception:
                pass
        if not allow_unsandboxed:
            log.error("chromium sandbox: FAILED (%s) — refusing to start", str(e).splitlines()[0][:160])
            raise SandboxError("Chromium sandbox could not start; the browser worker refuses to run without it") from e
        log.warning("chromium sandbox: OFF — development mode (ONCONTROL_ENV=development, ONCONTROL_ALLOW_NO_SANDBOX=1)")
    SANDBOX["on"] = False
    browser, _ = await launch_filtered(pw, executable_path=exe, args=["--no-sandbox", "--disable-dev-shm-usage"])
    return browser


def require_sandbox():
    """Per task: never run a journey in an unsandboxed browser unless development mode allowed it."""
    if not SANDBOX["on"] and not sandbox_policy():
        raise SandboxError("Chromium sandbox is not on; journey not run")


async def loop():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        browser = await launch_browser(pw)
        log.info("browser worker started")
        from .explorer import drafts_loop
        asyncio.create_task(drafts_loop(browser))
        while True:
            try:
                now = datetime.now(timezone.utc)
                rows = await db.select("checks", {"enabled": "eq.true", "kind": "eq.browser",
                                                  "select": "id,site_id,kind,name,config,interval_seconds,last_checked_at,sites(id,name,url)"})
                for c in [r for r in rows if _due(r, now)]:
                    try:
                        cfg = dict(c["config"])
                        sealed = None
                        if cfg.get("steps"):
                            sealed = cfg["steps"]
                            cfg["steps"] = await _reveal(c["id"], sealed)
                            await _attach_repairs(c, cfg)
                            _reveal_patches(cfg, sealed)
                        result = await run_check(browser, cfg)
                        heal = (result.get("data") or {}).get("heal")
                        if heal:
                            heal = _reseal(heal, sealed)   # proposals never store a typed value in clear
                            await db.insert("journey_repairs", {"check_id": c["id"], "site_id": c["site_id"], "step_index": heal["index"],
                                                                "old_step": heal["old"], "new_step": heal["new"], "reason": heal["reason"]},
                                            returning=False)
                            await db.audit(c["site_id"], "ai", "journey.repaired", {"check": c["name"], "step": heal["index"] + 1})
                        shot = result.pop("_shot", None)
                        if shot and not result["ok"]:
                            path = f"{c['site_id']}/{c['id']}/last.jpg"
                            if await db.upload_object("screenshots", path, shot, "image/jpeg"):
                                result["data"] = {**(result.get("data") or {}), "screenshot": path,
                                                  "screenshot_at": now.isoformat()}
                        await incidents.record(c["sites"], c, result)
                        log.info("browser check %s: %s", c["name"], result["detail"][:120])
                    except Exception:
                        log.exception("browser check %s failed to run", c["id"])
                if not browser.is_connected():
                    raise RuntimeError("browser disconnected")
            except RuntimeError:
                raise
            except Exception:
                log.exception("browser tick failed")
            await asyncio.sleep(TICK)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    if not (config.SUPABASE_URL and config.SUPABASE_SECRET_KEY):
        raise SystemExit("SUPABASE_URL / SUPABASE_SECRET_KEY missing")
    asyncio.run(loop())
