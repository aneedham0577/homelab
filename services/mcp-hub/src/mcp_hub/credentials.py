"""Per-user credential resolver backed by Dashboard's internal /api/integrations/resolve endpoint."""

from __future__ import annotations

import hashlib
import time

import httpx
from fastmcp.server.dependencies import get_http_headers

DASHBOARD_RESOLVE_URL = "http://dashboard:5000/api/integrations/resolve"
_CACHE_TTL_SECONDS = 60.0
_cache: dict[str, tuple[float, dict[str, str]]] = {}


def _bearer() -> str:
    try:
        auth = (get_http_headers(include_all=True).get("authorization") or "").strip()
        if auth.lower().startswith("bearer "):
            return auth
    except Exception:
        pass
    return ""


async def get_user_credentials() -> dict[str, str]:
    """Fetch the signed-in user's integration credentials from Dashboard (cached 60s)."""
    auth = _bearer()
    if not auth:
        return {}
    key = hashlib.sha256(auth.encode("utf-8")).hexdigest()
    now = time.monotonic()
    cached = _cache.get(key)
    if cached and cached[0] > now:
        return cached[1]
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(DASHBOARD_RESOLVE_URL, headers={"Authorization": auth})
            if resp.status_code != 200:
                return {}
            data = resp.json()
            creds = data.get("credentials") if isinstance(data, dict) else {}
            if isinstance(creds, dict):
                normalized = {str(k): str(v) for k, v in creds.items() if v}
                _cache[key] = (now + _CACHE_TTL_SECONDS, normalized)
                return normalized
    except Exception:
        pass
    return {}
