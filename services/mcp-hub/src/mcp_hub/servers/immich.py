import httpx
from fastmcp import FastMCP

from mcp_hub.config import settings
from mcp_hub.credentials import get_user_credentials

mcp = FastMCP("immich")


async def _api_key() -> str:
    from pathlib import Path
    from fastmcp.server.dependencies import get_http_headers

    try:
        user_key = (get_http_headers(include_all=True).get("x-immich-api-key") or "").strip()
        if user_key:
            return user_key
    except Exception:
        pass
    creds = await get_user_credentials()
    if creds.get("immich_api_key"):
        return creds["immich_api_key"]
    if settings.immich_api_key:
        return settings.immich_api_key
    p = Path("/run/secrets/immich_api_key")
    return p.read_text().strip() if p.exists() else ""


@mcp.tool()
async def immich_server_stats() -> dict:
    """Fetch photo/video/storage statistics from Immich (read-only)."""
    key = await _api_key()
    if not key:
        return {"error": "IMMICH_API_KEY is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.immich_url.rstrip('/')}/api/server/statistics",
            headers={"x-api-key": key},
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def immich_search_smart(query: str, limit: int = 10) -> dict:
    """Semantic CLIP image search in Immich (read-only, e.g. 'dog in the snow')."""
    key = await _api_key()
    if not key:
        return {"error": "IMMICH_API_KEY is not configured."}
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            f"{settings.immich_url.rstrip('/')}/api/search/smart",
            headers={"x-api-key": key},
            json={"query": query, "size": min(max(limit, 1), 50)},
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def immich_list_albums() -> list | dict:
    """List albums in Immich (read-only)."""
    key = await _api_key()
    if not key:
        return {"error": "IMMICH_API_KEY is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.immich_url.rstrip('/')}/api/albums",
            headers={"x-api-key": key},
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def immich_list_people() -> dict:
    """List recognized people/faces in Immich (read-only)."""
    key = await _api_key()
    if not key:
        return {"error": "IMMICH_API_KEY is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.immich_url.rstrip('/')}/api/people",
            headers={"x-api-key": key},
        )
        resp.raise_for_status()
        return resp.json()
