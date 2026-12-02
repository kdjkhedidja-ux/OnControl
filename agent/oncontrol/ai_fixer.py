"""AI-assisted remediation.

Safety model: the AI never writes shell commands. It may only pick action IDs
from `allowed_actions` in the config. Modes:
  off     -> disabled
  suggest -> diagnosis + recommended action sent to owner, nothing executed
  auto    -> recommended action executed, then the failed check is re-run
"""
import json
import logging
import subprocess
import time

import requests

log = logging.getLogger("oncontrol.ai")
_history: list[float] = []

PROMPT = """You are an SRE assistant for the website "{site}". A monitoring check failed.

Failed checks:
{failures}

You may ONLY choose remediation actions from this allowlist (id: command):
{actions}

Reply with JSON only, no prose:
{{"diagnosis": "<short root-cause guess, in Arabic>",
  "actions": ["<action_id>", ...],   // empty list if no allowed action is appropriate
  "confidence": <0..1>,
  "manual_steps": "<what a human should check if this doesn't fix it, in Arabic>"}}"""


def ask_ai(cfg: dict, site: str, failures: list) -> dict | None:
    actions = cfg.get("allowed_actions", {})
    fl = "\n".join(
        f"- [{f.kind}] {f.name}: {f.detail}\n  data: {json.dumps(f.data, ensure_ascii=False)[:1500]}"
        for f in failures
    )
    try:
        r = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": cfg["api_key"], "anthropic-version": "2023-06-01",
                     "content-type": "application/json"},
            json={"model": cfg.get("model", "claude-sonnet-5-5"), "max_tokens": 800,
                  "messages": [{"role": "user", "content": PROMPT.format(
                      site=site, failures=fl,
                      actions="\n".join(f"{k}: {v}" for k, v in actions.items()))}]},
            timeout=60,
        )
        r.raise_for_status()
        text = r.json()["content"][0]["text"].strip()
        text = text[text.find("{"): text.rfind("}") + 1]
        plan = json.loads(text)
        plan["actions"] = [a for a in plan.get("actions", []) if a in actions]  # enforce allowlist
        return plan
    except Exception as e:
        log.error("AI request failed: %s", e)
        return None


def _rate_ok(limit: int) -> bool:
    now = time.time()
    _history[:] = [t for t in _history if now - t < 3600]
    return len(_history) < limit


def execute(cfg: dict, plan: dict) -> list[str]:
    report = []
    for aid in plan["actions"]:
        if not _rate_ok(cfg.get("max_actions_per_hour", 5)):
            report.append(f"⛔ {aid}: hourly action limit reached")
            break
        _history.append(time.time())
        cmd = cfg["allowed_actions"][aid]
        try:
            p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120)
            status = "✅" if p.returncode == 0 else f"❌ exit {p.returncode}"
            report.append(f"{status} {aid}: {(p.stdout + p.stderr).strip()[:300]}")
        except subprocess.TimeoutExpired:
            report.append(f"❌ {aid}: timeout")
    return report
