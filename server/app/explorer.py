"""AI explorer: turns a plain-language journey into replayable steps by walking the REAL site once.

Runs inside the browser worker. Claude sees what is on screen after every step (the buttons, links and
fields a visitor sees, plus some visible text) and chooses the next step; we execute it in Chromium and
report back. The result is a fixed list of steps that the worker then replays deterministically and for
free every 15 minutes, so the AI cost is paid once, when the journey is created.
"""
import asyncio
import json
import logging
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

import httpx

from . import config, db
from . import paywall
from . import redact
from .browser_worker import UA, _literal_private, host_problem, run_steps
from .journeys import MAX_STEPS, describe, normalize, validate_steps

log = logging.getLogger("oncontrol.explorer")
MAX_TURNS = 30          # AI calls per draft (steps + retries)
MAX_FAILS = 6           # failed attempts allowed in total

PAGE_JS = r"""() => {
  const vis = (e) => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const clean = (t) => (t || '').trim().replace(/\s+/g, ' ').slice(0, 60);
  const labelOf = (e) => {
    if (e.id) { const l = document.querySelector(`label[for="${CSS.escape(e.id)}"]`); if (l) return clean(l.innerText); }
    const l = e.closest('label'); return l ? clean(l.innerText) : '';
  };
  const items = [], seen = new Set();
  for (const e of document.querySelectorAll('a[href], button, [role=button], [role=link], [role=menuitem], [role=tab], input, textarea, select, [contenteditable=true]')) {
    if (!vis(e) || (e.tagName === 'INPUT' && e.type === 'hidden')) continue;
    let d;
    if (['INPUT', 'TEXTAREA', 'SELECT'].includes(e.tagName) || e.isContentEditable) {
      d = `field type=${e.type || e.tagName.toLowerCase()}` + (labelOf(e) ? ` label="${labelOf(e)}"` : '')
        + (e.placeholder ? ` placeholder="${clean(e.placeholder)}"` : '') + (e.name ? ` name="${clean(e.name)}"` : '')
        + (e.getAttribute('aria-label') ? ` aria-label="${clean(e.getAttribute('aria-label'))}"` : '');
    } else {
      const n = clean(e.getAttribute('aria-label') || e.innerText || e.getAttribute('title'));
      if (!n) continue;
      d = `${e.tagName === 'A' || e.getAttribute('role') === 'link' ? 'link' : 'button'} "${n}"`;
    }
    if (!seen.has(d)) { seen.add(d); items.push(d); }
    if (items.length >= 70) break;
  }
  const heads = [...document.querySelectorAll('h1,h2,h3,[role=alert]')].filter(vis).map(e => clean(e.innerText)).filter(Boolean).slice(0, 8);
  return { url: location.href, title: document.title.slice(0, 80), heads, items,
           text: (document.body.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 700) };
}"""

RULES = (
    "You are recording an automated browser test of a website by actually using it. "
    "Each turn you see the page as it is now and choose ONE next step. "
    "Allowed steps (JSON): {\"action\":\"click\",\"target\":T}, {\"action\":\"fill\",\"target\":T,\"value\":V}, "
    "{\"action\":\"press\",\"key\":\"Enter\"}, {\"action\":\"expect_text\",\"text\":X}, {\"action\":\"expect_url\",\"contains\":X}, "
    "{\"action\":\"wait\",\"ms\":N}, {\"action\":\"goto\",\"url\":U}. "
    "T must be the exact visible name of a button/link from the list, or a field's label, placeholder or aria-label, "
    "or a CSS selector like input[type=password]. Use only names that appear on the current page. "
    "Never type credentials unless the owner gave a test account (as {{login}} / {{password}} placeholders). "
    "Never click a button that pays, places or confirms an order (Pay, Place order, Buy now…): the test replays every "
    "15 minutes, so stop on the checkout page and prove it loaded with expect_text. "
    "When the goal is reached, first add an expect_text or expect_url step that proves it, then reply done. "
    "Expectations must stay true tomorrow: never expect dates, times, counters, prices that change, or the user's own "
    "data; prefer stable headings, labels or URL parts. "
    "If the goal is impossible on this site, reply impossible with a short reason. "
    "Reply with JSON only, one of: {\"step\": {...}} | {\"done\": true} | {\"impossible\": \"reason\"}"
)


def _page_text(p: dict) -> str:
    return (f"URL: {p['url']}\nTitle: {p['title']}\nHeadings: {' | '.join(p['heads']) or '-'}\n"
            f"Interactive elements:\n" + "\n".join(f"- {i}" for i in p["items"]) + f"\nVisible text: {p['text']}")


def _cached(messages: list) -> list:
    """Mark the end of the conversation so far for prompt caching: each turn re-reads the history from cache."""
    out = [dict(m) for m in messages]
    last = out[-1]
    out[-1] = {**last, "content": [{"type": "text", "text": last["content"], "cache_control": {"type": "ephemeral"}}]}
    return out


async def _ask(messages: list, model: str | None = None) -> dict:
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.post("https://api.anthropic.com/v1/messages",
                         headers={"x-api-key": config.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01"},
                         json=redact.payload({"model": model or config.AI_MODEL_FAST, "max_tokens": 1000,
                               "system": [{"type": "text", "text": RULES, "cache_control": {"type": "ephemeral"}}],
                               "messages": _cached(messages)}))   # everything sent is masked; test-account values never are in it
        r.raise_for_status()
        data = r.json()
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    return first_json(text)


def first_json(text: str) -> dict:
    """First JSON object in a reply, tolerating prose, code fences or several objects in a row."""
    dec = json.JSONDecoder()
    i = text.find("{")
    while i != -1:
        try:
            obj, _ = dec.raw_decode(text, i)
            if isinstance(obj, dict):
                if isinstance(obj.get("steps"), list) and obj["steps"]:  # several steps at once: take the first
                    return {"step": obj["steps"][0]}
                if "action" in obj:  # a bare step
                    return {"step": obj}
                return obj
        except json.JSONDecodeError:
            pass
        i = text.find("{", i + 1)
    raise ValueError("no JSON in reply")


PLACEHOLDERS = {"login": "{{login}}", "password": "{{password}}"}


def fill_in(step: dict, secrets: dict | None) -> dict:
    """The real value for a step the AI wrote with a placeholder. Only the browser ever sees it."""
    if step.get("action") != "fill" or not secrets:
        return step
    v = step.get("value", "")
    for k, ph in PLACEHOLDERS.items():
        if secrets.get(k):
            v = v.replace(ph, secrets[k])
    return {**step, "value": v}


def account_note(secrets: dict | None) -> str:
    if not secrets:
        return ""
    parts = [f"{ph} for the {k} field" for k, ph in PLACEHOLDERS.items() if secrets.get(k)]
    return ("\n\nTest account: the owner gave its details separately. To type them, use exactly these values: "
            + ", ".join(parts) + ". They are replaced by the real values in the browser; never guess or invent them.")


async def explore(browser, url: str, goal: str, progress=None, model: str | None = None, secrets: dict | None = None) -> list[dict]:
    """Walk the site with Claude choosing each step. Returns validated steps; raises ValueError on failure."""
    problem = await asyncio.to_thread(host_problem, urlparse(url).hostname)
    if problem:
        raise ValueError(problem)
    ctx = await browser.new_context(viewport={"width": 1366, "height": 768}, user_agent=UA)
    page = await ctx.new_page()

    async def guard(route):  # never let the page pull from internal hosts
        if _literal_private(urlparse(route.request.url).hostname):
            await route.abort()
        else:
            await route.continue_()
    await page.route("**/*", guard)
    await paywall.install(page)   # the recording AI cannot pay or place an order either
    steps: list[dict] = []
    fails = 0
    try:
        await page.goto(url, wait_until="load", timeout=30000)
        await page.wait_for_timeout(1500)
        history = [{"role": "user", "content": f"Goal (written by the site owner): {goal}{account_note(secrets)}\n\nCurrent page:\n"
                                               f"{redact.text(_page_text(await page.evaluate(PAGE_JS)))}"}]
        for _ in range(MAX_TURNS):
            try:
                ans = await _ask(history, model)
            except ValueError:  # unreadable reply: ask again instead of giving up
                fails += 1
                if fails > MAX_FAILS:
                    raise ValueError("the AI replies could not be read")
                history.append({"role": "assistant", "content": "(unreadable)"})
                history.append({"role": "user", "content": "Reply with exactly ONE JSON object, nothing else."})
                continue
            history.append({"role": "assistant", "content": json.dumps(ans)})
            if ans.get("impossible"):
                raise ValueError(str(ans["impossible"])[:200])
            if ans.get("done"):
                if not steps or steps[-1]["action"] not in ("expect_text", "expect_url"):
                    history.append({"role": "user", "content": "Add an expect_text or expect_url step that proves the goal first."})
                    continue
                return steps
            try:
                step = validate_steps(normalize([ans.get("step")]))[0]
            except (ValueError, TypeError, AttributeError, IndexError) as e:
                fails += 1
                history.append({"role": "user", "content": f"Invalid step ({e}). Reply with one allowed step."})
                if fails > MAX_FAILS:
                    raise ValueError("the AI could not find valid steps")
                continue
            ok, msg = await run_steps(page, [fill_in(step, secrets)])   # recorded step keeps the placeholder
            await page.wait_for_timeout(1200)
            now_page = _page_text(await page.evaluate(PAGE_JS))
            if ok:
                steps.append(step)
                if progress:
                    await progress(f"{len(steps)}. {describe(step)}", steps)
                if len(steps) >= MAX_STEPS:
                    raise ValueError(f"journey needs more than {MAX_STEPS} steps; describe a shorter one")
                history.append({"role": "user", "content": f"Step worked. Current page:\n{now_page}"})
            else:
                fails += 1
                if fails > MAX_FAILS:
                    raise ValueError(f"stuck: {msg.split(' · ')[0][:150]}")
                history.append({"role": "user", "content": f"That step FAILED: {msg.split(' · ')[0]}\n"
                                                           f"Choose a different step. Current page:\n{now_page}"})
        raise ValueError("took too many tries; describe the journey more precisely")
    finally:
        await ctx.close()


async def _run_evals():
    """Model comparison on real inputs: rows inserted by an operator in ai_evals (service-only table)."""
    from . import incidents, remediation
    rows = await db.select("ai_evals", {"status": "eq.pending", "order": "created_at", "limit": "5", "select": "*"})
    for e in rows:
        t0 = time.monotonic()
        i = e["input"]
        try:
            if e["kind"] == "diagnosis":
                out = {"text": await incidents.diagnose(i["site"], i["check"], i["result"], i.get("related"), model=e["model"])}
            else:
                out = {"plan": await remediation.ask_ai(i["site"], i["check"], i["result"], i["actions"], i.get("lang", "English"),
                                                        model=e["model"])}
            await db.update("ai_evals", {"id": f"eq.{e['id']}"}, {"status": "done", "output": out, "ms": int((time.monotonic() - t0) * 1000)})
        except Exception as ex:  # noqa: BLE001
            await db.update("ai_evals", {"id": f"eq.{e['id']}"}, {"status": "failed", "output": {"error": type(ex).__name__}})


async def drafts_loop(browser):
    """Pick up journey drafts requested from the dashboard (journey_drafts table) and explore them."""
    while True:
        try:
            await _run_evals()
            pending = await db.select("journey_drafts", {"status": "eq.pending", "order": "created_at", "limit": "1",
                                                         "select": "id,url,description,created_at,model,secrets"})
            for d in pending:
                await _run_draft(browser, d)
        except Exception:
            log.exception("drafts loop failed")
        await asyncio.sleep(2)


async def _run_draft(browser, d: dict):
    stamp = lambda: datetime.now(timezone.utc).isoformat()  # noqa: E731
    claimed = await db.update("journey_drafts", {"id": f"eq.{d['id']}", "status": "eq.pending"},
                              {"status": "running", "progress": "Opening the site…", "updated_at": stamp()})
    if not claimed:
        return

    async def progress(text, steps):
        await db.update("journey_drafts", {"id": f"eq.{d['id']}"},
                        {"progress": text[:200], "steps": steps, "updated_at": stamp()})

    t0 = time.monotonic()
    try:
        if not config.ANTHROPIC_API_KEY:
            raise ValueError("AI not configured")
        chain = [d["model"]] if d.get("model") else list(dict.fromkeys([config.AI_MODEL_FAST, config.AI_MODEL]))
        last_err = None
        for i, model in enumerate(chain):
            try:
                steps = await asyncio.wait_for(explore(browser, d["url"], d["description"], progress, model, d.get("secrets")), timeout=240)
                break
            except (ValueError, asyncio.TimeoutError) as e:
                last_err = e
                log.info("journey draft %s: %s could not finish (%s)", d["id"], model, str(e)[:120] or "timeout")
                if i + 1 < len(chain):
                    await progress(f"Trying again with a stronger model…", [])
        else:
            raise last_err
        await db.update("journey_drafts", {"id": f"eq.{d['id']}"},
                        {"status": "done", "steps": steps, "progress": None, "used_model": model, "secrets": None, "updated_at": stamp()})
        log.info("journey draft %s: %d steps in %.0fs with %s", d["id"], len(steps), time.monotonic() - t0, model)
    except Exception as e:
        reason = "took too long (4 min)" if isinstance(e, asyncio.TimeoutError) else \
            (str(e) if isinstance(e, ValueError) else f"{type(e).__name__}")
        await db.update("journey_drafts", {"id": f"eq.{d['id']}"},  # steps recorded so far stay, for review
                        {"status": "failed", "error": reason[:300], "secrets": None, "updated_at": stamp()})
        log.warning("journey draft %s failed: %s", d["id"], reason[:200])
