"""Payment guard for browser journeys.

A journey is replayed every 15 minutes, so it must never pay or place an order, whatever the step looks
like: a click on a named button, a click on a CSS selector, Enter in a form, or a script-driven submit.
Three independent layers, each enough on its own for the common cases:

1. In the page (PAY_JS, injected before any site script): clicks on payment/order buttons and submits of
   forms that hold card fields are cancelled before the site sees them.
2. On the network (route handler): write requests (POST/PUT/PATCH) to payment providers, or to
   "place order / confirm payment" style endpoints, are aborted.
3. In the steps (journeys.validate_steps): clicks named like payment buttons and fills of card fields
   are refused before the journey is even saved.
"""
import re
import weakref
from urllib.parse import urlparse

_STATE: "weakref.WeakKeyDictionary" = weakref.WeakKeyDictionary()   # page -> guard state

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
WRITE = {"POST", "PUT", "PATCH"}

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


def is_payment_request(method: str, url: str) -> bool:
    if method.upper() not in WRITE:
        return False
    u = urlparse(url)
    host = (u.hostname or "").lower()
    if any(host == p or host.endswith("." + p) for p in PROVIDERS):
        return True
    return bool(FINAL_PATH.search(u.path or ""))


async def install(page) -> dict:
    """Arm the guard on a page. Returns a state dict; state['blocked'] says what was stopped, if anything."""
    state: dict = {"blocked": None}

    async def route(r):
        req = r.request
        if is_payment_request(req.method, req.url):
            state["blocked"] = f"{req.method} {urlparse(req.url).hostname}{urlparse(req.url).path[:40]}"
            await r.abort()
        else:
            await r.fallback()
    await page.add_init_script(PAY_JS)
    await page.route("**/*", route)   # registered last, so it runs before the address guard
    _STATE[page] = state
    return state


async def check(page, state: dict | None = None):
    """Raise if this step tried to pay or place an order."""
    state = state or _STATE.get(page) or {}
    try:
        in_page = await page.evaluate("window.__ocPayBlocked || null")
    except Exception:
        in_page = None
    what = in_page or state.get("blocked")
    if what:
        raise PermissionError(f"stopped: this step would pay or place an order ({what}). "
                              "Journeys never pay; end yours on the checkout page")
