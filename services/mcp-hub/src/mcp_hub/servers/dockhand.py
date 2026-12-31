import httpx
from fastmcp import FastMCP

from mcp_hub.config import settings

mcp = FastMCP("dockhand")


def _headers() -> dict[str, str]:
    from pathlib import Path
    from fastmcp.server.dependencies import get_http_headers

    try:
        user_token = (get_http_headers(include_all=True).get("x-dockhand-api-token") or "").strip()
        if user_token:
            return {"Authorization": f"Bearer {user_token}"}
    except Exception:
        pass
    token = settings.dockhand_api_token
    p = Path("/run/secrets/dockhand_api_token")
    if not token and p.exists():
        token = p.read_text().strip()
    return {"Authorization": f"Bearer {token}"} if token else {}


@mcp.tool()
async def dockhand_list_environments() -> list | dict:
    """List Dockhand environments (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{settings.dockhand_url.rstrip('/')}/api/environments", headers=_headers())
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def dockhand_list_containers(env: int = 1) -> list | dict:
    """List containers from Dockhand for the given environment ID (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.dockhand_url.rstrip('/')}/api/containers",
            params={"env": env},
            headers=_headers(),
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def dockhand_list_stacks(env: int = 1) -> list | dict:
    """List compose stacks from Dockhand for the given environment ID (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.dockhand_url.rstrip('/')}/api/stacks",
            params={"env": env},
            headers=_headers(),
        )
        resp.raise_for_status()
        return resp.json()
