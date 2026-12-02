"""Email (SMTP / Resend) and WhatsApp (Meta Cloud API / Twilio) notifications."""
import logging
import smtplib
from email.mime.text import MIMEText

import requests

log = logging.getLogger("oncontrol.notify")


def send_email(cfg: dict, subject: str, body: str):
    if not cfg.get("enabled"):
        return
    try:
        if cfg.get("provider") == "resend":
            r = requests.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {cfg['resend_api_key']}"},
                json={"from": cfg["from"], "to": cfg["to"], "subject": subject, "text": body},
                timeout=15,
            )
            r.raise_for_status()
        else:
            msg = MIMEText(body, "plain", "utf-8")
            msg["Subject"], msg["From"], msg["To"] = subject, cfg["from"], ", ".join(cfg["to"])
            with smtplib.SMTP(cfg["smtp_host"], cfg.get("smtp_port", 587), timeout=20) as s:
                s.starttls()
                s.login(cfg["smtp_user"], cfg["smtp_password"])
                s.send_message(msg)
        log.info("email sent: %s", subject)
    except Exception as e:
        log.error("email failed: %s", e)


def send_whatsapp(cfg: dict, text: str):
    if not cfg.get("enabled"):
        return
    text = text[:4000]
    for to in cfg.get("to", []):
        try:
            if cfg.get("provider") == "twilio":
                r = requests.post(
                    f"https://api.twilio.com/2010-04-01/Accounts/{cfg['twilio_sid']}/Messages.json",
                    auth=(cfg["twilio_sid"], cfg["twilio_token"]),
                    data={"From": cfg["twilio_from"], "To": f"whatsapp:+{to}", "Body": text},
                    timeout=15,
                )
            else:
                r = requests.post(
                    f"https://graph.facebook.com/v21.0/{cfg['meta_phone_number_id']}/messages",
                    headers={"Authorization": f"Bearer {cfg['meta_token']}"},
                    json={"messaging_product": "whatsapp", "to": to, "type": "text",
                          "text": {"body": text}},
                    timeout=15,
                )
            r.raise_for_status()
            log.info("whatsapp sent to %s", to)
        except Exception as e:
            log.error("whatsapp to %s failed: %s", to, e)


def alert(notify_cfg: dict, subject: str, body: str):
    send_email(notify_cfg.get("email", {}), subject, body)
    send_whatsapp(notify_cfg.get("whatsapp", {}), f"*{subject}*\n\n{body}")
