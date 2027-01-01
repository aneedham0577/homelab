import httpx
from fastmcp import FastMCP

from mcp_hub.config import settings
from mcp_hub.credentials import get_user_credentials

mcp = FastMCP("immich")

import hashlib
import hmac
import secrets
import time

_THUMB_SECRET = secrets.token_bytes(32)
_THUMB_KEYS: dict[str, tuple[float, str]] = {}


def _sign_thumb(asset_id: str, exp: int) -> str:
    msg = f"{asset_id}:{exp}".encode("utf-8")
    return hmac.new(_THUMB_SECRET, msg, hashlib.sha256).hexdigest()[:32]


async def stream_thumb(asset_id: str, exp_raw: str, sig: str) -> tuple[bytes, str] | None:
    try:
        exp = int(exp_raw)
    except ValueError:
        return None
    if exp < time.time():
        _THUMB_KEYS.pop(asset_id, None)
        return None
    if not hmac.compare_digest(_sign_thumb(asset_id, exp), sig):
        return None
    key_entry = _THUMB_KEYS.get(asset_id)
    if not key_entry or key_entry[0] < time.time():
        _THUMB_KEYS.pop(asset_id, None)
        return None
    base = settings.immich_url.rstrip("/")
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            f"{base}/api/assets/{asset_id}/thumbnail",
            headers={"x-api-key": key_entry[1]},
            params={"size": "thumbnail"},
        )
        if resp.status_code != 200:
            return None
        return resp.content, resp.headers.get("content-type", "image/jpeg")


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
async def immich_search_smart(query: str, limit: int = 5, include_thumbnails: bool = True) -> list | dict:
    """Semantic CLIP image search in Immich (read-only). When showing results to the user, render each thumbnail inline using Markdown image syntax ![file](thumbnail_url) and link to url."""
    import json
    from mcp.types import TextContent
    from fastmcp.utilities.types import Image

    key = await _api_key()
    if not key:
        return {"error": "IMMICH_API_KEY is not configured."}
    base = settings.immich_url.rstrip("/")
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            f"{base}/api/search/smart",
            headers={"x-api-key": key},
            json={"query": query, "size": min(max(limit, 1), 20)},
        )
        resp.raise_for_status()
        data = resp.json()
        items = (data.get("assets") or {}).get("items") or []
        import os

        immich_sub = os.environ.get("IMMICH_SERVICE_NAME", "photos")
        mcp_sub = os.environ.get("MCP_SERVICE_NAME", "mcp")
        homelab_host = os.environ.get("HOMELAB_HOSTNAME", "")
        public_base = f"https://{immich_sub}.{homelab_host}" if homelab_host else ""
        mcp_base = f"https://{mcp_sub}.{homelab_host}" if homelab_host else ""
        exp = int(time.time()) + 600
        summary = []
        for item in items:
            asset_id = item.get("id")
            entry = {
                "id": asset_id,
                "file": item.get("originalFileName"),
                "date": item.get("localDateTime") or item.get("fileCreatedAt"),
                "type": item.get("type"),
            }
            if public_base and asset_id:
                entry["url"] = f"{public_base}/photos/{asset_id}"
            if mcp_base and asset_id:
                sig = _sign_thumb(asset_id, exp)
                _THUMB_KEYS[asset_id] = (exp, key)
                entry["thumbnail_url"] = f"{mcp_base}/thumb/{asset_id}?exp={exp}&sig={sig}"
            summary.append(entry)
        if not include_thumbnails:
            return {"count": len(summary), "items": summary}
        content: list = [TextContent(type="text", text=json.dumps({"count": len(summary), "items": summary}))]
        for item in items[: min(len(items), 5)]:
            asset_id = item.get("id")
            if not asset_id:
                continue
            try:
                thumb = await client.get(
                    f"{base}/api/assets/{asset_id}/thumbnail",
                    headers={"x-api-key": key},
                    params={"size": "thumbnail"},
                )
                if thumb.status_code == 200 and thumb.content:
                    ctype = thumb.headers.get("content-type", "image/jpeg")
                    fmt = "webp" if "webp" in ctype else "jpeg"
                    content.append(Image(data=thumb.content, format=fmt).to_image_content())
            except Exception:
                pass
        return content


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
