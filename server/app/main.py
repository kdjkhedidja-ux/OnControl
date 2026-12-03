import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import account, agents, billing, config, demo, install, journeys, limits, scheduler, status, telegram

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
# httpx logs full request URLs at INFO — the Telegram bot token is part of the URL, so never log them.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = None
    await telegram.setup_webhook()
    if config.ENABLE_SCHEDULER and config.SUPABASE_URL and config.SUPABASE_SECRET_KEY:
        task = asyncio.create_task(scheduler.loop())
    yield
    if task:
        task.cancel()


app = FastAPI(title="OnControl API", version="0.1.0", lifespan=lifespan)
# Size and rate limits run inside CORS, so a 413/429 still reaches the dashboard as a readable error.
app.add_middleware(limits.Limits)
# Only the OnControl web app may call the API from a browser. Agents, Stripe and Telegram are not browsers.
ALLOWED_ORIGINS = sorted({config.APP_URL, "https://oncontrol.app", "https://www.oncontrol.app", "http://localhost:3000"})
app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
                   allow_headers=["authorization", "content-type"])
app.include_router(agents.router)
app.include_router(install.router)
app.include_router(telegram.router)
app.include_router(journeys.router)
app.include_router(account.router)
app.include_router(status.router)
app.include_router(billing.router)
app.include_router(demo.router)


@app.get("/health")
async def health():
    return {"ok": True, "db_configured": bool(config.SUPABASE_URL and config.SUPABASE_SECRET_KEY),
            "email": bool(config.RESEND_API_KEY),
            "ai": bool(config.ANTHROPIC_API_KEY), "telegram": bool(config.TELEGRAM_BOT_TOKEN)}
