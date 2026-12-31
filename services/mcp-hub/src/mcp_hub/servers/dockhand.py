import httpx
from fastmcp import FastMCP

from mcp_hub.config import settings

mcp = FastMCP("dockhand")


def _headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {settings.dockhand_api_token}"} if settings.dockhand_api_token else {}


@mcp.tool()
async def dockhand_list_containers() -> list | dict:
    """List containers from Dockhand (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{settings.dockhand_url.rstrip('/')}/api/containers", headers=_headers())
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def dockhand_list_stacks() -> list | dict:
    """List compose stacks from Dockhand (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{settings.dockhand_url.rstrip('/')}/api/stacks", headers=_headers())
        resp.raise_for_status()
        return resp.json()
