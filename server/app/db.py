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


async def upload_object(bucket: str, path: str, data: bytes, content_type: str) -> bool:
    """Upsert a file in Supabase Storage (service key)."""
    async with httpx.AsyncClient(timeout=20) as c:
        r = await c.post(f"{config.SUPABASE_URL}/storage/v1/object/{bucket}/{path}", content=data,
                         headers={"apikey": config.SUPABASE_SECRET_KEY, "Authorization": f"Bearer {config.SUPABASE_SECRET_KEY}",
                                  "Content-Type": content_type, "x-upsert": "true", "Cache-Control": "no-cache"})
        return r.status_code < 300


async def delete(table: str, match: dict) -> None:
    r = await client().delete(f"/{table}", params=match, headers={"Prefer": "return=minimal"})
    r.raise_for_status()


async def rpc(fn: str, args: dict) -> list[dict]:
    r = await client().post(f"/rpc/{fn}", json=args)
    r.raise_for_status()
    # PostgREST may answer 204 or an empty body for functions returning void.
    if r.status_code == 204 or not r.content:
        return []
    return r.json()
