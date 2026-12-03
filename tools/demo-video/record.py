"""Record the OnControl demo scenes against the locally built web app with fake data.
Usage: python3 record.py desktop|mobile [scene ...]"""
import shutil, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
import mock
from mock import S, iso

BASE = "http://localhost:3100"
MODE = sys.argv[1] if len(sys.argv) > 1 else "desktop"
ONLY = sys.argv[2:]
OUT = Path(f"/home/claude/demo/raw/{MODE}"); OUT.mkdir(parents=True, exist_ok=True)
if MODE == "desktop":
    VIEW, SCALE = {"width": 1280, "height": 720}, 1
else:
    VIEW, SCALE = {"width": 540, "height": 960}, 1
VIDEO = {"width": int(VIEW["width"] * SCALE), "height": int(VIEW["height"] * SCALE)}
MOBILE = MODE == "mobile"

OVERLAY_JS = """
(() => {
  if (document.getElementById('demo-cursor')) return;
  const st = document.createElement('style');
  st.textContent = `
  #demo-cursor{position:fixed;left:0;top:0;width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:50%;
    background:rgba(255,255,255,.9);box-shadow:0 0 0 6px rgba(255,255,255,.18),0 2px 10px rgba(0,0,0,.5);z-index:2147483647;
    pointer-events:none;transition:transform .55s cubic-bezier(.4,0,.2,1),opacity .3s;opacity:0}
  #demo-cursor.tap{animation:tap .35s}
  @keyframes tap{50%{box-shadow:0 0 0 14px rgba(255,255,255,.28),0 2px 10px rgba(0,0,0,.5)}}
  #demo-cap{position:fixed;left:50%;bottom:${MOBILE}?28:36}px;transform:translate(-50%,12px);z-index:2147483646;pointer-events:none;
    max-width:min(88vw,900px);padding:12px 22px;border-radius:999px;background:rgba(10,10,10,.82);color:#fff;
    font:600 ${CAPSIZE}px/1.3 Geist, ui-sans-serif, system-ui;text-align:center;border:1px solid rgba(255,255,255,.16);
    backdrop-filter:blur(10px);opacity:0;transition:opacity .4s, transform .4s;letter-spacing:-.01em}
  #demo-cap.on{opacity:1;transform:translate(-50%,0)}
  #demo-note{position:fixed;top:18px;right:18px;z-index:2147483646;width:min(360px,calc(100vw - 36px));border-radius:18px;
    background:#fff;color:#111;padding:14px 16px;box-shadow:0 18px 50px rgba(0,0,0,.45);font:14px/1.45 Geist,ui-sans-serif,system-ui;
    transform:translateY(-140%);transition:transform .6s cubic-bezier(.2,.9,.3,1.1)}
  #demo-note.on{transform:none}
  #demo-note b{display:block;font-size:14px} #demo-note small{color:#666;font-size:12px}
  #demo-note p{margin:6px 0 0;color:#333;font-size:13px}`;
  document.head.appendChild(st);
  const c = document.createElement('div'); c.id = 'demo-cursor'; document.body.appendChild(c);
  const cap = document.createElement('div'); cap.id = 'demo-cap'; document.body.appendChild(cap);
})();
""".replace("${MOBILE}?28:36}", "28" if MOBILE else "36").replace("${CAPSIZE}", "15" if MOBILE else "19")


class Scene:
    def __init__(self, browser, name, path, setup=None):
        self.name = name
        self.ctx = browser.new_context(viewport=VIEW, device_scale_factor=SCALE, record_video_dir=str(OUT / "tmp"),
                                       record_video_size=VIDEO, is_mobile=MOBILE, has_touch=MOBILE, color_scheme="dark")
        self.ctx.route("**/*", mock.handle)
        self.ctx.add_init_script(f"localStorage.setItem('sb-girpceoxxnnppdrzeoft-auth-token', JSON.stringify({__import__('json').dumps(mock.session())}));"
                                 "localStorage.setItem('locale','en');")
        self.page = self.ctx.new_page()
        self.t_open = time.monotonic()
        if setup: setup()
        self.page.goto(BASE + path, wait_until="networkidle")
        self.page.wait_for_timeout(700)
        self.page.evaluate(OVERLAY_JS)
        self.x, self.y = VIEW["width"] * .6, VIEW["height"] * .7
        self.t0 = time.monotonic() - self.t_open  # video time where the scene really starts

    def wait(self, ms): self.page.wait_for_timeout(ms)

    def caption(self, text):
        self.page.evaluate("t => { const c = document.getElementById('demo-cap'); c.classList.remove('on');"
                           " setTimeout(() => { c.textContent = t; c.classList.add('on'); }, t ? 200 : 0); }", text)

    def cursor(self, x, y, show=True):
        self.page.evaluate("([x,y,s]) => { const c = document.getElementById('demo-cursor'); c.style.opacity = s ? 1 : 0;"
                           " c.style.transform = `translate(${x}px,${y}px)`; }", [x, y, show])
        self.x, self.y = x, y

    def click(self, loc, pause=650):
        loc.scroll_into_view_if_needed()
        b = loc.bounding_box()
        x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
        self.cursor(x, y); self.wait(pause)
        self.page.evaluate("() => { const c = document.getElementById('demo-cursor'); c.classList.remove('tap'); void c.offsetWidth; c.classList.add('tap'); }")
        loc.click()

    def type(self, loc, text, delay=45):
        self.click(loc, 450)
        loc.press_sequentially(text, delay=delay)

    def scroll_to(self, loc, offset=90, ms=900):
        self.page.evaluate("([el, off]) => window.scrollTo({top: el.getBoundingClientRect().top + scrollY - off, behavior: 'smooth'})",
                           [loc.element_handle(), offset])
        self.wait(ms)

    def end(self, length):
        """Hold until the scene has run `length` seconds, then save the clip."""
        left = length - (time.monotonic() - self.t_open - self.t0)
        if left > 0: self.wait(int(left * 1000) + 300)
        else: print(f"  ! {self.name} over by {-left:.1f}s")
        vid = self.page.video
        self.ctx.close()
        dst = OUT / f"{self.name}.webm"
        shutil.move(vid.path(), dst)
        (OUT / f"{self.name}.t0").write_text(f"{self.t0:.3f}")
        print(f"  {self.name}: t0={self.t0:.2f}s")


# ---------- scenes (lengths follow the narration) ----------
def s1_hero(b):
    s = Scene(b, "s1_hero", "/")
    s.wait(1200)
    s.page.mouse.wheel(0, 0)
    s.end(3.3)


def s2_add(b):
    s = Scene(b, "s2_add", "/dashboard")
    s.caption("Add your URL — checks are set up in seconds")
    if MOBILE:
        s.scroll_to(s.page.get_by_placeholder("Site name"), 160, 700)
    s.type(s.page.get_by_placeholder("Site name"), "Acme Shop", 40)
    s.type(s.page.get_by_placeholder("https://example.com"), "shop.example.com", 40)
    s.click(s.page.get_by_role("button", name="Add", exact=True), 400)
    s.wait(900)
    site = [x for x in S.t["sites"] if x["name"] == "Acme Shop"][0]
    details = {"page": "200 OK · 182 ms", "ssl": "valid · 74 days left", "browser": "loaded in 1.4 s · no errors"}
    for c in S.t["checks"]:
        if c["site_id"] == site["id"]:
            c.update(last_status="ok", last_checked_at=iso(4))
            S.add("check_results", {"site_id": site["id"], "check_id": c["id"], "detail": details.get(c["kind"], "ok")})
    S.add("checks", {"site_id": site["id"], "kind": "api", "name": "Checkout API", "last_status": "ok", "last_checked_at": iso(9),
                     "config": {"url": "https://shop.example.com/api/checkout/health"}})
    S.add("check_results", {"site_id": site["id"], "check_id": S.t["checks"][-1]["id"], "detail": "200 OK · 96 ms"})
    S.t["agents"].append({"id": S.id(), "site_id": site["id"], "hostname": "web-01", "status": "online", "created_at": iso(),
                          "actions": {"restart_php_fpm": {}, "restart_nginx": {}, "clear_cache": {}}})
    S.t["notification_channels"] += [{"id": S.id(), "site_id": site["id"], "kind": "telegram", "target": "123", "created_at": iso(), "enabled": True},
                                     {"id": S.id(), "site_id": site["id"], "kind": "slack", "target": "https://hooks.slack.com/x/abc123", "created_at": iso(), "enabled": True}]
    s.page.reload(wait_until="networkidle"); s.page.evaluate(OVERLAY_JS); s.caption("Add your URL — checks are set up in seconds")
    s.cursor(s.x, s.y)
    s.wait(500)
    s.click(s.page.get_by_text("Acme Shop", exact=True), 500)
    s.page.wait_for_url("**/dashboard/site/**"); s.page.wait_for_load_state("networkidle")
    s.page.evaluate(OVERLAY_JS); s.caption("Pages, APIs and SSL — watched around the clock")
    s.end(9.4)


def site_id():
    return [x for x in S.t["sites"] if x["name"] == "Acme Shop"][0]["id"]


def s3_journey(b):
    s = Scene(b, "s3_journey", f"/dashboard/site/{site_id()}")
    s.caption("Real browser checks, like a real visitor")
    form = s.page.get_by_role("button", name="Add API check")
    s.scroll_to(form, 380 if not MOBILE else 300, 700)
    # pick "User journey" in the type dropdown
    s.click(s.page.get_by_role("button", name="Check type"), 450)
    s.click(s.page.get_by_role("option", name="User journey"), 400)
    s.caption("Describe a journey in plain English — AI records it")
    s.type(s.page.get_by_placeholder("Check name"), "Sign in", 35)
    s.type(s.page.get_by_placeholder("https://shop.example.com"), "https://shop.example.com", 18)
    s.type(s.page.locator("textarea"), "Sign in with the test account and check that My orders is visible", 16)
    S.draft_polls = 0
    s.click(s.page.get_by_role("button", name="Generate steps"), 400)
    s.page.get_by_text("My orders").last.wait_for(timeout=15000)
    s.wait(300)
    s.scroll_to(s.page.locator("ol").last, 200 if not MOBILE else 120, 800)
    s.end(11.9)


def s4_incident(b):
    sid = site_id()
    api = [c for c in S.t["checks"] if c["site_id"] == sid and c["kind"] == "api"][0]
    api.update(last_status="failing", last_checked_at=iso(12))
    S.add("check_results", {"site_id": sid, "check_id": api["id"], "detail": "502 Bad Gateway · 30 s timeout"})
    S.add("incidents", {"site_id": sid, "check_id": api["id"], "status": "open", "started_at": iso(70), "parent_id": None,
                        "title": "Checkout API is down — 502 Bad Gateway",
                        "ai_diagnosis": "PHP-FPM stopped answering after a memory spike, so nginx returns 502 on /api/checkout. "
                                        "The rest of the site is up. Likely fix: restart php-fpm, then watch memory on web-01."})
    s = Scene(b, "s4_incident", f"/dashboard/site/{sid}")
    s.caption("When something breaks, you're the first to know")
    s.wait(700)
    s.page.evaluate("""() => { const n = document.createElement('div'); n.id = 'demo-note';
      n.innerHTML = '<small>OnControl · now</small><b>🔴 Acme Shop — Checkout API is down</b><p>502 Bad Gateway since 1 min. AI: PHP-FPM stopped answering; restart suggested.</p>';
      document.body.appendChild(n); requestAnimationFrame(() => requestAnimationFrame(() => n.classList.add('on'))); }""")
    s.wait(2600)
    s.caption("Email, Telegram, Slack or Discord — with an AI diagnosis")
    s.scroll_to(s.page.get_by_text("Checkout API is down — 502 Bad Gateway"), 140, 900)
    s.page.evaluate("() => document.getElementById('demo-note')?.classList.remove('on')")
    s.end(9.8)


def s5_fix(b):
    sid = site_id()
    S.t["remediation_policies"] = [p if p["site_id"] != sid else {**p, "mode": "auto"} for p in S.t["remediation_policies"]]
    s = Scene(b, "s5_fix", f"/dashboard/site/{sid}")
    s.caption("Install the agent — AI fixes common failures")
    s.scroll_to(s.page.get_by_text("web-01", exact=True), 160 if not MOBILE else 120, 900)
    s.wait(1200)
    # the fix runs: history entry appears, check recovers, incident resolves
    api = [c for c in S.t["checks"] if c["site_id"] == sid and c["kind"] == "api"][0]
    S.t["remediation_actions"].append({"id": S.id(), "site_id": sid, "action_id": "restart_php_fpm", "status": "executed",
                                       "requested_at": iso(20), "reason": "AI: php-fpm unresponsive"})
    api.update(last_status="ok", last_checked_at=iso(3))
    S.add("check_results", {"site_id": sid, "check_id": api["id"], "detail": "200 OK · 104 ms"})
    for i in S.t["incidents"]:
        i.update(status="resolved", resolved_at=iso(5))
    y = s.page.evaluate("scrollY")
    s.page.reload(wait_until="networkidle"); s.page.evaluate(OVERLAY_JS)
    s.page.evaluate(f"window.scrollTo(0,{y})")
    s.caption("Restarted php-fpm — always within the rules you set")
    s.scroll_to(s.page.get_by_text("restart_php_fpm", exact=True).last, 260 if not MOBILE else 200, 900)
    s.end(8.4)


def s6_status(b):
    s = Scene(b, "s6_status", "/status/acme")
    s.caption("A clean public status page for your customers")
    s.wait(2600)
    s.page.evaluate("window.scrollTo({top: %d, behavior: 'smooth'})" % (300 if not MOBILE else 520))
    s.end(5.3)


def s7_outro(b):
    s = Scene(b, "s7_outro", "/")
    s.page.evaluate("""() => { document.body.innerHTML = `<div style="position:fixed;inset:0;display:grid;place-items:center;background:#000;color:#fff;font-family:Geist,ui-sans-serif,system-ui">
      <div style="text-align:center;opacity:0;transform:translateY(10px);transition:all .8s" id="o">
        <img src="/icon.svg" style="width:64px;height:64px;border-radius:14px;margin:0 auto 22px;display:block">
        <div style="font-size:44px;font-weight:600;letter-spacing:-.03em">OnControl</div>
        <div style="margin-top:12px;font-size:21px;color:#a3a3a3">Monitoring that fixes what breaks.</div>
        <div style="margin-top:30px;display:inline-block;padding:12px 26px;border-radius:999px;background:#fff;color:#000;font-weight:600;font-size:17px">Start free — oncontrol.app</div>
      </div></div>`; requestAnimationFrame(() => requestAnimationFrame(() => { document.getElementById('o').style.cssText += ';opacity:1;transform:none'; })); }""")
    s.end(5.6)


SCENES = [s1_hero, s2_add, s3_journey, s4_incident, s5_fix, s6_status, s7_outro]

with sync_playwright() as p:
    b = p.chromium.launch()
    for fn in SCENES:
        if ONLY and fn.__name__.split("_")[0] not in ONLY and fn.__name__ not in ONLY:
            # still run state-changing scenes silently? keep order simple: run all
            pass
        print("recording", fn.__name__)
        fn(b)
    b.close()
