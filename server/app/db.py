"""Tiny async client for Supabase PostgREST + Auth, using the secret (service) key."""
import httpx

from . import config

_client: httpx.AsyncClient | None = None


def client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(
            base_url=f"{config.SUPABASE_URL}/rest/v1",
            headers={"apikey": config.SUPABASE_SECRET_KEY,
                     "Authorization": f"Bearer {config.SUPABASE_SECRET_KEY}"},
            timeout=20,
        )
    return _client


async def select(table: str, params: dict | None = None) -> list[dict]:
    r = await client().get(f"/{table}", params=params or {})
    r.raise_for_status()
    return r.json()


async def insert(table: str, rows: dict | list, returning: bool = True) -> list[dict]:
    r = await client().post(f"/{table}", json=rows,
                            headers={"Prefer": "return=representation" if returning else "return=minimal"})
    r.raise_for_status()
    return r.json() if returning else []


async def update(table: str, match: dict, values: dict) -> list[dict]:
    r = await client().patch(f"/{table}", params=match, json=values,
                             headers={"Prefer": "return=representation"})
    r.raise_for_status()
    return r.json()


async def auth_user(jwt: str) -> dict | None:
    """Validate a customer's access token and return the user."""
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(f"{config.SUPABASE_URL}/auth/v1/user",
                        headers={"apikey": config.SUPABASE_SECRET_KEY, "Authorization": f"Bearer {jwt}"})
    return r.json() if r.status_code == 200 else None


async def audit(site_id: str | None, actor: str, event: str, details: dict | None = None):
    try:
        await insert("audit_log", {"site_id": site_id, "actor": actor, "event": event, "details": details},
                     returning=False)
    except httpx.HTTPError:
        pass
