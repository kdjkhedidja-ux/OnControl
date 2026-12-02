"""OnControl main loop: check -> alert -> (AI fix) -> re-check -> report."""
import argparse
import json
import logging
import os
import re
import time
from datetime import datetime
from pathlib import Path

import yaml

from . import ai_fixer, checks, notify

log = logging.getLogger("oncontrol")
STATE_FILE = Path(os.environ.get("ONCONTROL_STATE", "state.json"))


def load_config(path: str) -> dict:
    raw = Path(path).read_text(encoding="utf-8")
    raw = re.sub(r"\$\{(\w+)\}", lambda m: os.environ.get(m.group(1), ""), raw)
    return yaml.safe_load(raw)


def load_state() -> dict:
    try:
        return json.loads(STATE_FILE.read_text())
    except (OSError, ValueError):
        return {}


def save_state(st: dict):
    STATE_FILE.write_text(json.dumps(st, indent=1))


def fmt(results) -> str:
    return "\n".join(f"{'✅' if r.ok else '❌'} [{r.kind}] {r.name} — {r.detail}" for r in results)


def cycle(cfg: dict, state: dict):
    site = cfg.get("site_name", "site")
    results = checks.run_all(cfg)
    failures = [r for r in results if not r.ok]
    now = time.time()
    cooldown = cfg.get("alert_cooldown_seconds", 1800)

    # Recovery notices
    for r in results:
        if r.ok and state.get(r.key, {}).get("failing"):
            notify.alert(cfg["notify"], f"🟢 {site}: تعافى {r.name}", f"{r.name} يعمل الآن: {r.detail}")
            state.pop(r.key, None)

    new = [f for f in failures if now - state.get(f.key, {}).get("last_alert", 0) > cooldown]
    for f in failures:
        state.setdefault(f.key, {})["failing"] = True
    log.info("%d checks, %d failing, %d to alert", len(results), len(failures), len(new))
    if not new:
        return

    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    body = f"الموقع: {site}\nالوقت: {ts}\n\nالأعطال:\n{fmt(new)}"

    ai_cfg = cfg.get("ai_fix", {})
    mode = ai_cfg.get("mode", "off")
    if mode != "off" and ai_cfg.get("api_key"):
        plan = ai_fixer.ask_ai(ai_cfg, site, new)
        if plan:
            body += f"\n\n🤖 تشخيص الذكاء الاصطناعي:\n{plan.get('diagnosis', '')}"
            body += f"\nالإجراء المقترح: {', '.join(plan['actions']) or 'لا شيء'}"
            if mode == "auto" and plan["actions"]:
                report = ai_fixer.execute(ai_cfg, plan)
                time.sleep(10)
                recheck = [r for r in checks.run_all(cfg) if r.key in {f.key for f in new}]
                body += "\n\n🔧 تم التنفيذ تلقائياً:\n" + "\n".join(report)
                body += "\n\nإعادة الفحص:\n" + fmt(recheck)
            if plan.get("manual_steps"):
                body += f"\n\n👤 للتحقق يدوياً:\n{plan['manual_steps']}"

    notify.alert(cfg["notify"], f"🔴 {site}: {len(new)} عطل", body)
    for f in new:
        state[f.key]["last_alert"] = now


def main():
    ap = argparse.ArgumentParser(description="OnControl website & server monitor")
    ap.add_argument("-c", "--config", default="config.yaml")
    ap.add_argument("--once", action="store_true", help="run one cycle and exit (for cron)")
    ap.add_argument("--dry-run", action="store_true", help="print results only, no alerts/AI")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    cfg = load_config(args.config)

    if args.dry_run:
        print(fmt(checks.run_all(cfg)))
        return

    while True:
        state = load_state()
        try:
            cycle(cfg, state)
        except Exception:
            log.exception("cycle failed")
        save_state(state)
        if args.once:
            break
        time.sleep(cfg.get("interval_seconds", 300))


if __name__ == "__main__":
    main()
