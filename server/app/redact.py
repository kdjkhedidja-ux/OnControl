"""Data minimisation before anything is sent to the AI provider.

Server logs, error messages and page text can contain secrets. Everything that leaves for the AI passes
through `payload()`, which masks credentials, tokens, keys, card numbers and e-mail addresses while keeping
the text readable enough for a diagnosis ("password=[hidden]" still tells the AI a login failed).
"""
import re

H = "[hidden]"
PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S), "[private key hidden]"),
    (re.compile(r"(?i)\b(authorization|proxy-authorization)\s*[:=]\s*(bearer|basic|token)?\s*[^\s,;\"']+"), rf"\1: {H}"),
    (re.compile(r"(?i)\bbearer\s+[A-Za-z0-9\-._~+/]{8,}=*"), f"Bearer {H}"),
    (re.compile(r"(?i)\b(\w+://)[^/\s:@]+:[^/\s@]+@"), rf"\1{H}@"),
    (re.compile(r"(?i)([?&;](?:access_token|refresh_token|id_token|token|api_?key|key|secret|signature|sig|password|passwd|pwd|auth|code)=)[^&\s#\"']+"), rf"\1{H}"),
    (re.compile(r"(?i)\b([\w.-]*(?:pass(?:word|wd)?|pwd|secret|token|api[_-]?key|access[_-]?key|private[_-]?key|client[_-]?secret|session(?:id)?|cookie|credential)s?[\w.-]*)(\"?\s*[:=]\s*)(\"[^\"]*\"|'[^']*'|[^\s,;&]+)"), rf"\1\2{H}"),
    (re.compile(r"\b([A-Z][A-Z0-9_]*(?:KEY|SECRET|TOKEN|PASS|PASSWORD|PWD|DSN|SALT))\s*=\s*(\"[^\"]*\"|'[^']*'|\S+)"), rf"\1={H}"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"), "[jwt hidden]"),
    (re.compile(r"\b(?:sk|pk|rk)_(?:live|test)_[A-Za-z0-9]{8,}|\bwhsec_[A-Za-z0-9]{8,}|\bsk-ant-[A-Za-z0-9_-]{8,}|\bsk-[A-Za-z0-9]{20,}"), "[api key hidden]"),
    (re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{20,}|\bxox[abprs]-[A-Za-z0-9-]{10,}|\bAIza[0-9A-Za-z_-]{35}"), "[api key hidden]"),
    (re.compile(r"\b\d{6,}:[A-Za-z0-9_-]{30,}\b"), "[bot token hidden]"),
    (re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b"), "[email]"),
]
CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")


def _luhn(digits: str) -> bool:
    total, alt = 0, False
    for d in reversed(digits):
        n = int(d)
        if alt:
            n = n * 2 - 9 if n > 4 else n * 2
        total += n
        alt = not alt
    return total % 10 == 0


def text(s: str) -> str:
    if not s:
        return s
    for pat, repl in PATTERNS:
        s = pat.sub(repl, s)
    return CARD.sub(lambda m: "[card]" if _luhn(re.sub(r"\D", "", m.group())) else m.group(), s)


def payload(body: dict, skip_first_user: bool = False) -> dict:
    """Return a copy of an Anthropic Messages request with every text part redacted.
    skip_first_user leaves the owner's own instructions untouched (e.g. the test account they asked us to type)."""
    out = dict(body)
    if isinstance(out.get("system"), str):
        out["system"] = text(out["system"])
    msgs = []
    first_user_seen = False
    for m in body.get("messages", []):
        # the AI's own earlier replies are not re-redacted; only what we send (user turns) is
        keep = m.get("role") != "user" or (skip_first_user and not first_user_seen)
        if m.get("role") == "user":
            first_user_seen = True
        c = m.get("content")
        if keep:
            msgs.append(m)
        elif isinstance(c, str):
            msgs.append({**m, "content": text(c)})
        elif isinstance(c, list):
            msgs.append({**m, "content": [{**b, "text": text(b["text"])} if b.get("type") == "text" else b for b in c]})
        else:
            msgs.append(m)
    out["messages"] = msgs
    return out
