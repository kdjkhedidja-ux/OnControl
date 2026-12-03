"""User journeys: plain-language description -> validated steps (AI), and the safe step format.

Step format (no arbitrary JavaScript, ever):
  {"action": "goto",        "url": "https://..."}
  {"action": "click",       "target": "Add to cart"}        # visible text, label, placeholder or CSS selector
  {"action": "fill",        "target": "Email", "value": "test@example.com"}
  {"action": "press",       "key": "Enter"}
  {"action": "expect_text", "text": "Order confirmed"}
  {"action": "expect_url",  "contains": "/checkout"}
  {"action": "wait",        "ms": 1000}
"""
import ipaddress
import json
import logging
import re
import socket
from html.parser import HTMLParser
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from . import config, db, egress
from . import redact
from .agents import require_user

log = logging.getLogger("oncontrol.journeys")
router = APIRouter()
MAX_STEPS = 20
ACTIONS = {"goto", "click", "fill", "press", "expect_text", "expect_url", "wait"}
KEYS = {"Enter", "Tab", "Escape", "ArrowDown", "ArrowUp", "Space"}
# A journey replays every 15 minutes: it must never press a button that spends money or places an order.
PAYMENT = re.compile(
    r"\b(pay(\s+now)?|place\s+(my\s+)?order|complete\s+(the\s+)?(purchase|order|payment)|confirm\s+(and\s+pay|payment|purchase|order)|"
    r"buy\s+now|submit\s+(order|payment)|checkout\s+now|payer|commander|valider\s+(la\s+)?commande|confirmer\s+(la\s+)?commande|"
    r"proc[ée]der\s+au\s+paiement)\b|ادفع|إتمام\s*الشراء|إتمام\s*الطلب|تأكيد\s*الطلب|اشتر\s*الآن",
    re.I)
CARD_FIELD = re.compile(r"(card.?num|card number|cc.?(num|exp|csc)|\bcvc\b|\bcvv|security code|expir|\biban\b|num[ée]ro de carte|رقم البطاقة|cc-number|cc-csc|cc-exp)", re.I)
PAYMENT_MSG = "OnControl never clicks a final payment or order button; end the journey on the checkout page with an expect_text"


FIELD = {"goto": "url", "click": "target", "fill": "target", "press": "key", "expect_text": "text",
         "expect_url": "contains", "wait": "ms"}


def normalize(steps):
    """Accept common model shapes: {"click": "Buy"}, {"click": {"target": "Buy"}}, {"type": "click", ...}."""
    if not isinstance(steps, list):
        return steps
    out = []
    for s in steps:
        if isinstance(s, dict) and "action" not in s:
            if s.get("type") in ACTIONS:
                s = {**s, "action": s["type"]}
            else:
                keys = [k for k in s if k in ACTIONS]
                if len(keys) == 1:
                    k, v = keys[0], s[keys[0]]
                    s = {"action": k, **v} if isinstance(v, dict) else {"action": k, FIELD[k]: v, **{x: y for x, y in s.items() if x != k}}
        out.append(s)
    return out


def validate_steps(steps) -> list[dict]:
    if not isinstance(steps, list) or not steps:
        raise ValueError("no steps")
    out = []
    for s in steps[:MAX_STEPS]:
        a = s.get("action") if isinstance(s, dict) else None
        if a not in ACTIONS:
            raise ValueError(f"unknown action: {a}")
        if a == "goto":
            u = str(s.get("url", ""))
            if urlparse(u).scheme not in ("http", "https"):
                raise ValueError("goto needs an http(s) url")
            out.append({"action": a, "url": u[:500]})
        elif a in ("click", "fill"):
            t = str(s.get("target", "")).strip()
            if not t:
                raise ValueError(f"{a} needs a target")
            if a == "click" and PAYMENT.search(t):
                raise ValueError(f"{PAYMENT_MSG} (step '{t[:40]}')")
            if a == "fill" and CARD_FIELD.search(t):
                raise ValueError(f"journeys never type card details (step '{t[:40]}')")
            step = {"action": a, "target": t[:200]}
            if a == "fill":
                step["value"] = str(s.get("value", ""))[:500]
            out.append(step)
        elif a == "press":
            k = str(s.get("key", "Enter"))
            out.append({"action": a, "key": k if k in KEYS else "Enter"})
        elif a == "expect_text":
            t = str(s.get("text", "")).strip()
            if not t:
                raise ValueError("expect_text needs text")
            out.append({"action": a, "text": t[:200]})
        elif a == "expect_url":
            out.append({"action": a, "contains": str(s.get("contains", ""))[:200]})
        elif a == "wait":
            out.append({"action": a, "ms": max(100, min(int(s.get("ms", 1000)), 10000))})
    return out


def describe(step: dict) -> str:
    a = step["action"]
    return {"goto": lambda: f"open {step['url']}", "click": lambda: f"click '{step['target']}'",
            "fill": lambda: f"type into '{step['target']}'", "press": lambda: f"press {step['key']}",
            "expect_text": lambda: f"see '{step['text']}'", "expect_url": lambda: f"URL contains '{step['contains']}'",
            "wait": lambda: f"wait {step['ms']} ms"}[a]()


class _Outline(HTMLParser):
    """Collect what a visitor can interact with, to ground the AI in the real page."""
    def __init__(self):
        super().__init__()
        self.items, self._tag, self._buf = [], None, ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("input", "textarea", "select"):
            desc = ", ".join(f"{k}={a[k]}" for k in ("type", "name", "id", "placeholder", "aria-label") if a.get(k))
            if a.get("type") not in ("hidden",):
                self.items.append(f"{tag}: {desc}")
        elif tag in ("a", "button", "label", "h1", "h2"):
            self._tag, self._buf = tag, (a.get("aria-label") or "")

    def handle_data(self, data):
        if self._tag:
            self._buf += data

    def handle_endtag(self, tag):
        if self._tag == tag:
            text = re.sub(r"\s+", " ", self._buf).strip()
            if text:
                self.items.append(f"{tag}: {text[:80]}")
            self._tag = None


def _public(host: str | None) -> bool:
    if not host or host == "localhost" or host.endswith((".internal", ".local")):
        return False
    try:
        for i in socket.getaddrinfo(host, None):
            ip = ipaddress.ip_address(i[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False
        return True
    except (OSError, ValueError):
        return False


async def page_outline(url: str) -> str:
    if not _public(urlparse(url).hostname):
        return ""
    try:
        # each redirect hop is re-checked and the connection goes to the checked address (no SSRF, no DNS rebinding)
        async with egress.public_client(timeout=15, follow_redirects=True, max_redirects=5,
                                        headers={"User-Agent": "OnControlBot/0.1"}) as c:
            r = await c.get(url)
        p = _Outline()
        p.feed(r.text[:400_000])
        seen, lines = set(), []
        for it in p.items:
            if it not in seen:
                seen.add(it)
                lines.append(it)
        return "\n".join(lines[:150])
    except httpx.HTTPError:
        return ""


class DraftIn(BaseModel):
    url: str = Field(max_length=500)
    description: str = Field(min_length=5, max_length=1500)


@router.post("/sites/{site_id}/journeys/draft")
async def draft(site_id: str, body: DraftIn, authorization: str | None = Header(None)):
    user = await require_user(authorization)
    site = await db.select("sites", {"id": f"eq.{site_id}", "owner_id": f"eq.{user['id']}", "select": "id"})
    if not site:
        raise HTTPException(404, "site not found")
    if not config.ANTHROPIC_API_KEY:
        raise HTTPException(503, "AI not configured")
    outline = await page_outline(body.url)
    prompt = (
        "Convert this website user journey into browser test steps.\n"
        f"Start URL: {body.url}\nJourney (written by the site owner): {body.description}\n\n"
        f"Interactive elements found on the start page:\n{redact.text(outline) if outline else '(could not read the page)'}\n\n"
        "Allowed actions (JSON objects): goto{url}, click{target}, fill{target,value}, press{key}, "
        "expect_text{text}, expect_url{contains}, wait{ms}. A target is the visible text of a button/link, "
        "a field's label or placeholder, or a CSS selector like #email. Prefer visible text from the list above. "
        "The browser is already on the start URL, so do not begin with goto. End with at least one expect_text or "
        f"expect_url that proves the journey worked. At most {MAX_STEPS} steps. "
        'Each step is an object with an "action" field, e.g. {"action": "click", "target": "Add to cart"}. '
        'Reply with JSON only: {"steps": [...]}'
    )
    try:
        async with httpx.AsyncClient(timeout=60) as c:
            r = await c.post("https://api.anthropic.com/v1/messages",
                             headers={"x-api-key": config.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01"},
                             json=redact.payload({"model": config.AI_MODEL, "max_tokens": 1200,
                                   "messages": [{"role": "user", "content": prompt}]}, skip_first_user=True))
            r.raise_for_status()
            data = r.json()
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        raw = json.loads(text[text.find("{"): text.rfind("}") + 1])
        steps = validate_steps(normalize(raw.get("steps") if isinstance(raw, dict) else raw))
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError, AttributeError) as e:
        log.warning("journey draft failed: %s %s | stop=%s blocks=%s", type(e).__name__, str(e)[:120],
                    locals().get("data", {}).get("stop_reason") if isinstance(locals().get("data"), dict) else None,
                    [b.get("type") for b in locals().get("data", {}).get("content", [])] if isinstance(locals().get("data"), dict) else None)
        raise HTTPException(422, "could not turn this description into steps; try describing it more concretely")
    return {"steps": steps, "readable": [describe(s) for s in steps]}
