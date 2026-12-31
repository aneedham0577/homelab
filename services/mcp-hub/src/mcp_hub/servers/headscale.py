from pathlib import Path

import httpx
from fastmcp import FastMCP

from mcp_hub.config import settings

mcp = FastMCP("headscale")


def _api_key() -> str:
    if settings.headscale_api_key:
        return settings.headscale_api_key
    secret_path = Path("/run/secrets/headscale_api_key")
    return secret_path.read_text().strip() if secret_path.exists() else ""


@mcp.tool()
async def headscale_list_nodes() -> dict:
    """List Headscale tailnet nodes and status (read-only)."""
    api_key = _api_key()
    if not api_key:
        return {"error": "HEADSCALE_API_KEY is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.headscale_url.rstrip('/')}/api/v1/node",
            headers={"Authorization": f"Bearer {api_key}"},
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def headscale_list_routes() -> dict:
    """List Headscale subnet routes and exit nodes (read-only)."""
    api_key = _api_key()
    if not api_key:
        return {"error": "HEADSCALE_API_KEY is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.headscale_url.rstrip('/')}/api/v1/routes",
            headers={"Authorization": f"Bearer {api_key}"},
        )
        resp.raise_for_status()
        return resp.json()
