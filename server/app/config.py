import os

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_SECRET_KEY = os.environ.get("SUPABASE_SECRET_KEY", "")

PUBLIC_API_URL = os.environ.get("PUBLIC_API_URL", "").rstrip("/")  # e.g. https://api.oncontrol.app

RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "")
ALERT_FROM = os.environ.get("ALERT_FROM", "OnControl <alerts@oncontrol.app>")


ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
AI_MODEL = os.environ.get("AI_MODEL", "claude-sonnet-5-5")              # general / fallback
AI_MODEL_FAST = os.environ.get("AI_MODEL_FAST", AI_MODEL)  # high volume: diagnoses, journey recording (Haiku once validated)
AI_MODEL_SMART = os.environ.get("AI_MODEL_SMART", "claude-opus-5-5")   # rare, consequential: server repairs, journey repairs

SCHEDULER_TICK = int(os.environ.get("SCHEDULER_TICK", "30"))
AGENT_OFFLINE_AFTER = int(os.environ.get("AGENT_OFFLINE_AFTER", "300"))
MAX_CONCURRENCY = int(os.environ.get("MAX_CONCURRENCY", "20"))
ENABLE_SCHEDULER = os.environ.get("ENABLE_SCHEDULER", "1") == "1"

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_BOT_USERNAME = os.environ.get("TELEGRAM_BOT_USERNAME", "OnControlAlertsBot")
APP_URL = os.environ.get("APP_URL", "https://oncontrol.app").rstrip("/")

# Billing (Stripe). Keys are set in Railway, never in code.
STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET", "")            # live mode
STRIPE_TEST_WEBHOOK_SECRET = os.environ.get("STRIPE_TEST_WEBHOOK_SECRET", "")  # test mode
STRIPE_PRICE_STARTER = os.environ.get("STRIPE_PRICE_STARTER", "")
STRIPE_PRICE_PRO = os.environ.get("STRIPE_PRICE_PRO", "")
STRIPE_PRICE_BUSINESS = os.environ.get("STRIPE_PRICE_BUSINESS", "")
STRIPE_PRICE_STARTER_YEARLY = os.environ.get("STRIPE_PRICE_STARTER_YEARLY", "")
STRIPE_PRICE_PRO_YEARLY = os.environ.get("STRIPE_PRICE_PRO_YEARLY", "")
STRIPE_PRICE_BUSINESS_YEARLY = os.environ.get("STRIPE_PRICE_BUSINESS_YEARLY", "")
