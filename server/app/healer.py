"""Self-healing journeys.

When a recorded step can no longer find its button, field or text (renamed, moved into a menu…), we show
Claude what is on screen at that moment and ask for the ONE equivalent element. The proposal is tried on
the live page; only if it works AND the rest of the journey then passes is it kept, as a proposal the owner
accepts or rejects in the dashboard. If the element is really gone (a real bug), the AI says so and the
journey fails as usual.
"""
import json
import logging
import time

import httpx

from . import config
from . import redact
from .journeys import describe, normalize, validate_steps

log = logging.getLogger("oncontrol.healer")
HEALABLE = {"click", "fill", "expect_text"}
_cooldown: dict[tuple, float] = {}   # (check_id, step_index) -> time of last unsuccessful attempt
COOLDOWN_S = 6 * 3600

RULES = (
    "A recorded browser test step no longer works on a website. Decide whether the same element still exists "
    "under another name or place on the CURRENT page (renamed button, new label, icon with an aria-label…). "
    "Only propose an element that clearly does the same job for a visitor. Never propose something that would "
    "hide a real failure (for example an error message, a different product, or a 'contact support' link). "
    "Keep the same action type; for fill keep the same value. Use only names listed on the current page. "
    "If the old step expected a date, time, counter or other value that naturally changes (e.g. yesterday's date), "
    "replace it with stable text on the page that proves the same thing (a heading, a label), never with today's value. "
    'Reply with JSON only: {"step": {...}, "reason": "short"} or {"none": "short reason"}'
)


def can_try(check_id: str, idx: int) -> bool:
    t = _cooldown.get((check_id, idx))
    return t is None or time.time() - t > COOLDOWN_S


def failed_attempt(check_id: str, idx: int):
    _cooldown[(check_id, idx)] = time.time()


async def _ask(prompt: str) -> dict:
    from .explorer import first_json
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.post("https://api.anthropic.com/v1/messages",
                         headers={"x-api-key": config.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01"},
                         json=redact.payload({"model": config.AI_MODEL_SMART, "max_tokens": 500, "system": RULES,
                               "messages": [{"role": "user", "content": prompt}]}))
        r.raise_for_status()
        data = r.json()
    return first_json("".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"))


async def propose(page, steps: list[dict], idx: int, error: str) -> dict | None:
    """Ask for a replacement of steps[idx] and try it on the live page. Returns {"step", "reason"} or None."""
    from .browser_worker import run_steps
    from .explorer import PAGE_JS, _page_text
    old = steps[idx]
    if old["action"] not in HEALABLE or not config.ANTHROPIC_API_KEY:
        return None
    try:
        page_now = _page_text(await page.evaluate(PAGE_JS))
    except Exception:
        return None
    journey = "\n".join(f"{k + 1}. {describe(s)}{'   <-- FAILED' if k == idx else ''}" for k, s in enumerate(steps))
    shown = {**old, "value": "(hidden)"} if old["action"] == "fill" else old   # typed values never go to the AI
    prompt = (f"Journey:\n{journey}\n\nFailed step {idx + 1}: {json.dumps(shown)}\nError: {error.split(' · ')[0]}\n\n"
              f"Current page:\n{page_now}")
    try:
        ans = await _ask(prompt)
        if ans.get("none") or not ans.get("step"):
            log.info("no repair for step %d: %s", idx + 1, str(ans.get("none"))[:120])
            return None
        new = validate_steps(normalize([ans["step"]]))[0]
    except (httpx.HTTPError, ValueError, TypeError, KeyError, IndexError) as e:
        log.warning("repair request failed: %s", type(e).__name__)
        return None
    if new["action"] != old["action"] or new == old:
        return None
    if old["action"] == "fill":
        new["value"] = old["value"]
    ok, _ = await run_steps(page, [new])
    if not ok:
        return None
    return {"step": new, "reason": str(ans.get("reason") or "")[:200]}
