from pathlib import Path
import time

import httpx
from fastmcp import FastMCP

from mcp_hub.config import settings
from mcp_hub.credentials import get_user_credentials

mcp = FastMCP("pihole")

_cached_sid: str = ""
_cached_sid_expires: float = 0.0


async def _read_password() -> str:
    from fastmcp.server.dependencies import get_http_headers

    try:
        user_pw = (get_http_headers(include_all=True).get("x-pihole-admin-password") or "").strip()
        if user_pw:
            return user_pw
    except Exception:
        pass
    creds = await get_user_credentials()
    if creds.get("pihole_admin_password"):
        return creds["pihole_admin_password"]
    p = Path("/run/secrets/pihole_admin_password")
    if p.exists():
        return p.read_text().strip()
    return settings.pihole_api_token


async def _get_sid(client: httpx.AsyncClient, force_refresh: bool = False) -> str:
    global _cached_sid, _cached_sid_expires
    if not force_refresh and _cached_sid and time.monotonic() < _cached_sid_expires:
        return _cached_sid
    password = await _read_password()
    if not password:
        return ""
    resp = await client.post(
        f"{settings.pihole_url.rstrip('/')}/api/auth",
        json={"password": password},
    )
    resp.raise_for_status()
    session = resp.json().get("session") or {}
    sid = session.get("sid") or ""
    validity = int(session.get("validity") or 300)
    if sid:
        _cached_sid = sid
        _cached_sid_expires = time.monotonic() + max(validity - 30, 30)
    return sid


async def _get(path: str, params: dict | None = None) -> dict:
    url = f"{settings.pihole_url.rstrip('/')}{path}"
    async with httpx.AsyncClient(timeout=10.0) as client:
        sid = await _get_sid(client)
        headers = {"sid": sid} if sid else {}
        resp = await client.get(url, params=params, headers=headers)
        if resp.status_code == 401 and await _read_password():
            sid = await _get_sid(client, force_refresh=True)
            headers = {"sid": sid} if sid else {}
            resp = await client.get(url, params=params, headers=headers)
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def pihole_summary() -> dict:
    """Fetch DNS summary statistics from Pi-hole (read-only)."""
    return await _get("/api/stats/summary")


@mcp.tool()
async def pihole_top_blocked(count: int = 10) -> dict:
    """Fetch top blocked domains from Pi-hole (read-only)."""
    return await _get("/api/stats/top_domains", {"blocked": "true", "count": min(max(count, 1), 50)})


@mcp.tool()
async def pihole_top_clients(count: int = 10) -> dict:
    """Fetch top DNS clients from Pi-hole (read-only)."""
    return await _get("/api/stats/top_clients", {"count": min(max(count, 1), 50)})


@mcp.tool()
async def pihole_blocking_status() -> dict:
    """Check whether Pi-hole ad blocking is currently enabled (read-only)."""
    return await _get("/api/dns/blocking")
