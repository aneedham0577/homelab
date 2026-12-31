import httpx
from fastmcp import FastMCP

from mcp_hub.config import settings

mcp = FastMCP("pihole")


def _headers() -> dict[str, str]:
    return {"sid": settings.pihole_api_token} if settings.pihole_api_token else {}


@mcp.tool()
async def pihole_summary() -> dict:
    """Fetch DNS summary statistics from Pi-hole (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{settings.pihole_url.rstrip('/')}/api/stats/summary", headers=_headers())
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def pihole_top_blocked(count: int = 10) -> dict:
    """Fetch top blocked domains from Pi-hole (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.pihole_url.rstrip('/')}/api/stats/top_domains",
            params={"blocked": "true", "count": min(max(count, 1), 50)},
            headers=_headers(),
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def pihole_top_clients(count: int = 10) -> dict:
    """Fetch top DNS clients from Pi-hole (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.pihole_url.rstrip('/')}/api/stats/top_clients",
            params={"count": min(max(count, 1), 50)},
            headers=_headers(),
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def pihole_blocking_status() -> dict:
    """Check whether Pi-hole ad blocking is currently enabled (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{settings.pihole_url.rstrip('/')}/api/dns/blocking", headers=_headers())
        resp.raise_for_status()
        return resp.json()
