"""Payment guard for browser journeys.

A journey is replayed every 15 minutes, so it must never pay or place an order, whatever the step looks
like: a click on a named button, a click on a CSS selector, Enter in a form, a script-driven submit, a
popup, a service worker or a redirect. The guard is armed on the whole browser context, so every page,
popup, frame and worker of the journey is covered from its very first request:

1. Service workers are blocked for journey contexts (browser_worker.new_journey_context): a worker's own
   requests would not pass through the context's request interception.
2. In the page (PAY_JS, injected into every page and popup before any site script): clicks on payment
   buttons and submits of forms that carry card fields or a payment provider frame are cancelled.
3. On the network (context route): every write request (POST/PUT/PATCH/DELETE) is decided here, not by
   button text: payment provider hosts, "place order / confirm payment" endpoints and bodies carrying card
   data are aborted. Redirects are not trusted either: the write is sent with redirects off, and each
   307/308 hop (which keeps the method and body) is checked before it is followed. A write whose outcome
   cannot be checked (fetch error, too many hops, unreadable target) is aborted: fail closed.
4. In the steps (journeys.validate_steps): clicks named like payment buttons and fills of card fields are
   refused before the journey is even saved.

Journeys never pay: a real payment always needs a human, outside OnControl.
"""
import logging
import re
import weakref
from urllib.parse import urljoin, urlparse

log = logging.getLogger("oncontrol.paywall")

_STATE: "weakref.WeakKeyDictionary" = weakref.WeakKeyDictionary()   # browser context -> guard state

PROVIDERS = (
    "stripe.com", "paypal.com", "paypalobjects.com", "braintreegateway.com", "braintree-api.com", "adyen.com",
    "adyenpayments.com", "mollie.com", "klarna.com", "klarnaservices.com", "squareup.com", "squareupsandbox.com",
    "checkout.com", "authorize.net", "razorpay.com", "paddle.com", "lemonsqueezy.com", "2checkout.com",
    "worldpay.com", "payu.com", "mercadopago.com", "shopifycs.com", "sumup.com", "revolut.com", "gocardless.com",
)
FINAL_PATH = re.compile(
    r"(place[-_]?order|submit[-_]?order|complete[-_]?(order|purchase|checkout|payment)|confirm[-_]?(order|payment|purchase)"
    r"|process[-_]?payment|/payment_intents|/charges?(/|$)|/pay(ments?)?/?(confirm|process|submit|charge)?/?$"
    r"|/orders?/(confirm|submit|complete|place|pay|checkout)|/checkout/(complete|confirm|submit|place|pay|payment)"
    r"|/(purchase|buy)(/|$))", re.I)
WRITE = {"POST", "PUT", "PATCH", "DELETE"}
MAX_HOPS = 5
# card data in a request body, recognised by structure rather than by any label on the page
CARD_FIELD = re.compile(r"(^|[&?{,\s\"'\[])(card[-_\[\]]*(number|num|no)|cardnumber|cc[-_]?(num|number|exp|csc|cvc)|"
                        r"card[-_\[\]]*(cvc|cvv)|cvc|cvv2?|security[-_]?code)[\]\"']*\s*[=:]", re.I)
DIGITS = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")
IIN = re.compile(r"^(4|5[1-5]|2[2-7]|3[47]|6011|65|35)")

PAY_JS = r"""
(() => {
  if (window.__ocPayGuard) return; window.__ocPayGuard = true;
  const TEXT = /\b(pay(\s+now)?|place\s+(my\s+)?order|complete\s+(the\s+)?(purchase|order|payment)|confirm\s+(and\s+pay|payment|purchase|order)|buy\s+now|submit\s+(order|payment)|checkout\s+now|payer|commander|valider\s+(la\s+)?commande|confirmer\s+(la\s+)?commande|proc[ée]der\s+au\s+paiement)\b|ادفع|إتمام\s*الشراء|إتمام\s*الطلب|تأكيد\s*الطلب|اشتر\s*الآن/i;
  const CARD = /(card.?num|cardnumber|cc.?(num|number|exp|csc)|\bcvc\b|\bcvv|security.?code|expir|\biban\b)/i;
  const PAYHOST = /(stripe|paypal|braintree|adyen|mollie|klarna|squareup|checkout\.com|authorize\.net|razorpay|paddle|worldpay)/i;
  const label = (e) => ((e.innerText || '') + ' ' + (e.value || '') + ' ' + (e.getAttribute && (e.getAttribute('aria-label') || '')) ).trim();
  const payForm = (f) => !!f && (
    [...f.querySelectorAll('input,select')].some((i) => (i.autocomplete || '').startsWith('cc-') || CARD.test((i.name || '') + ' ' + (i.id || '') + ' ' + (i.placeholder || ''))) ||
    [...f.querySelectorAll('iframe')].some((x) => PAYHOST.test(x.src || '')) ||
    /(pay|payment|place.?order|order\/(confirm|submit|complete)|checkout\/(complete|confirm|submit|place))/i.test(f.getAttribute('action') || ''));
  const payButton = (b) => !!b && (TEXT.test(label(b)) ||
    ((b.type === 'submit' || b.tagName === 'BUTTON' && !b.type) && payForm(b.form || b.closest('form'))));
  const block = (e, why) => { e.preventDefault(); e.stopImmediatePropagation(); window.__ocPayBlocked = why.slice(0, 60); };
  addEventListener('click', (e) => {
    const b = e.target.closest && e.target.closest('button,input[type=submit],input[type=button],input[type=image],[role=button],a');
    if (b && payButton(b)) block(e, label(b) || 'payment button');
  }, true);
  addEventListener('submit', (e) => {
    if (payForm(e.target) || (e.submitter && payButton(e.submitter))) block(e, 'payment form');
  }, true);
  const orig = HTMLFormElement.prototype.submit;
  HTMLFormElement.prototype.submit = function () { if (payForm(this)) { window.__ocPayBlocked = 'payment form'; return; } return orig.call(this); };
})();
"""


def _luhn(num: str) -> bool:
    total, alt = 0, False
    for ch in reversed(num):
        d = int(ch) * (2 if alt else 1)
        total += d - 9 if d > 9 else d
        alt = not alt
    return total % 10 == 0


def has_card_data(body: bytes | None) -> bool:
    """A card number (valid checksum and issuer prefix) or a card field name in a request body."""
    if not body:
        return False
    text = body[:65536].decode("latin-1")
    if CARD_FIELD.search(text):
        return True
    for m in DIGITS.finditer(text):
        n = re.sub(r"[ -]", "", m.group(0))
        if 13 <= len(n) <= 19 and IIN.match(n) and _luhn(n):
            return True
    return False


def is_payment_request(method: str, url: str, body: bytes | None = None) -> bool:
    if method.upper() not in WRITE:
        return False
    u = urlparse(url)
    host = (u.hostname or "").lower()
    if any(host == p or host.endswith("." + p) for p in PROVIDERS):
        return True
    return bool(FINAL_PATH.search(u.path or "")) or has_card_data(body)


def _short(method: str, url: str) -> str:
    u = urlparse(url)
    return f"{method} {u.hostname}{(u.path or '')[:40]}"


async def install(ctx, deny=None) -> dict:
    """Arm the guard on a whole browser context (every page, popup, frame and worker in it).

    deny(host) -> True refuses a redirect target (the caller's internal-address rule).
    Returns the context's state; state['blocked'] says what was stopped, if anything."""
    state: dict = {"blocked": None}

    def stop(what: str):
        state["blocked"] = state["blocked"] or what[:80]

    async def route(r):
        req = r.request
        method = req.method.upper()
        try:
            body = req.post_data_buffer
        except Exception:
            body = None
        if is_payment_request(method, req.url, body):
            stop(_short(method, req.url))
            return await r.abort()
        if method not in WRITE:
            return await r.fallback()
        # A write: send it ourselves with redirects off, so a 307/308 cannot carry it to a payment endpoint.
        url = req.url
        try:
            for _ in range(MAX_HOPS + 1):
                resp = await r.fetch(url=url, max_redirects=0)
                if resp.status not in (307, 308):
                    return await r.fulfill(response=resp)   # 301/302/303 turn into a GET: the browser follows
                nxt = urljoin(url, resp.headers.get("location") or "")
                host = urlparse(nxt).hostname
                if not host or (deny and deny(host)) or is_payment_request(method, nxt, body):
                    stop(_short(method, nxt) + " (redirect)")
                    return await r.abort()
                url = nxt
            stop(_short(method, url) + " (too many redirects)")
        except Exception as e:   # outcome unknown: fail closed
            log.warning("payment guard aborted %s: %s", _short(method, url), str(e)[:120])
            stop(_short(method, url) + " (could not be checked)")
        await r.abort()

    await ctx.add_init_script(PAY_JS)
    await ctx.route("**/*", route)
    _STATE[ctx] = state
    return state


async def check(page, state: dict | None = None):
    """Raise if this step (in the page or in any popup it opened) tried to pay or place an order."""
    ctx = page.context
    state = state or _STATE.get(ctx) or {}
    what = state.get("blocked")
    if not what:
        for p in list(ctx.pages):
            try:
                what = await p.evaluate("window.__ocPayBlocked || null")
            except Exception:
                what = None
            if what:
                break
    if what:
        raise PermissionError(f"stopped: this step would pay or place an order ({what}). "
                              "Journeys never pay; end yours on the checkout page")
