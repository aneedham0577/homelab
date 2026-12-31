import httpx
from fastmcp import FastMCP

from mcp_hub.config import settings

mcp = FastMCP("gatus")


@mcp.tool()
async def gatus_statuses() -> list | dict:
    """Fetch current endpoint health statuses from Gatus (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{settings.gatus_url.rstrip('/')}/api/v1/endpoints/statuses")
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def gatus_unhealthy_endpoints() -> list | dict:
    """Return only failing or degraded endpoints from Gatus (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{settings.gatus_url.rstrip('/')}/api/v1/endpoints/statuses")
        resp.raise_for_status()
        data = resp.json()
    unhealthy = []
    for ep in data if isinstance(data, list) else []:
        results = ep.get("results") or []
        latest = results[-1] if results else None
        if latest is None or not latest.get("success", False):
            unhealthy.append(
                {
                    "name": ep.get("name"),
                    "group": ep.get("group"),
                    "status": latest.get("status") if latest else None,
                    "errors": latest.get("errors") if latest else ["no results"],
                }
            )
    return unhealthy
