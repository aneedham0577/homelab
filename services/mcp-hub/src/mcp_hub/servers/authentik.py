import httpx
from fastmcp import FastMCP

from mcp_hub.config import settings

mcp = FastMCP("authentik")


@mcp.tool()
async def authentik_list_applications(page_size: int = 25) -> dict:
    """List Authentik applications (read-only)."""
    if not settings.authentik_api_token:
        return {"error": "AUTHENTIK_API_TOKEN is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.authentik_url.rstrip('/')}/api/v3/core/applications/",
            params={"page_size": min(max(page_size, 1), 100)},
            headers={"Authorization": f"Bearer {settings.authentik_api_token}"},
        )
        resp.raise_for_status()
        return resp.json()
