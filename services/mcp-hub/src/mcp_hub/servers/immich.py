import httpx
from fastmcp import FastMCP

from mcp_hub.config import settings

mcp = FastMCP("immich")


@mcp.tool()
async def immich_server_stats() -> dict:
    """Fetch photo/video/storage statistics from Immich (read-only)."""
    if not settings.immich_api_key:
        return {"error": "IMMICH_API_KEY is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.immich_url.rstrip('/')}/api/server/statistics",
            headers={"x-api-key": settings.immich_api_key},
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def immich_search_smart(query: str, limit: int = 10) -> dict:
    """Semantic CLIP image search in Immich (read-only, e.g. 'dog in the snow')."""
    if not settings.immich_api_key:
        return {"error": "IMMICH_API_KEY is not configured."}
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            f"{settings.immich_url.rstrip('/')}/api/search/smart",
            headers={"x-api-key": settings.immich_api_key},
            json={"query": query, "size": min(max(limit, 1), 50)},
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def immich_list_albums() -> list | dict:
    """List albums in Immich (read-only)."""
    if not settings.immich_api_key:
        return {"error": "IMMICH_API_KEY is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.immich_url.rstrip('/')}/api/albums",
            headers={"x-api-key": settings.immich_api_key},
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def immich_list_people() -> dict:
    """List recognized people/faces in Immich (read-only)."""
    if not settings.immich_api_key:
        return {"error": "IMMICH_API_KEY is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.immich_url.rstrip('/')}/api/people",
            headers={"x-api-key": settings.immich_api_key},
        )
        resp.raise_for_status()
        return resp.json()
