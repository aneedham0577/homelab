import httpx
from fastmcp import FastMCP
from fastmcp.server.dependencies import get_http_headers

from mcp_hub.config import settings

mcp = FastMCP("authentik")


def _auth_header() -> str:
    try:
        auth = (get_http_headers(include_all=True).get("authorization") or "").strip()
        if auth.lower().startswith("bearer "):
            return auth
    except Exception:
        pass
    if settings.authentik_api_token:
        return f"Bearer {settings.authentik_api_token}"
    return ""


@mcp.tool()
async def authentik_list_applications(page_size: int = 25) -> dict:
    """List Authentik applications (read-only)."""
    auth = _auth_header()
    if not auth:
        return {"error": "No Authentik Bearer token or AUTHENTIK_API_TOKEN available."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.authentik_url.rstrip('/')}/api/v3/core/applications/",
            params={"page_size": min(max(page_size, 1), 100)},
            headers={"Authorization": auth},
        )
        resp.raise_for_status()
        return resp.json()
