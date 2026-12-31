import httpx
from fastmcp import FastMCP
from fastmcp.server.dependencies import get_http_headers

mcp = FastMCP("spotify")


def _auth_headers() -> dict[str, str] | None:
    try:
        auth = get_http_headers(include_all=True).get("authorization", "")
        if auth.lower().startswith("bearer "):
            return {"Authorization": auth}
    except Exception:
        pass
    return None


@mcp.tool()
async def spotify_currently_playing() -> dict:
    """Get the user's currently playing track on Spotify (read-only)."""
    headers = _auth_headers()
    if not headers:
        return {"error": "Spotify is not authenticated. Connect Spotify OAuth in LibreChat."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get("https://api.spotify.com/v1/me/player/currently-playing", headers=headers)
        if resp.status_code == 204:
            return {"playing": False}
        if resp.status_code >= 400:
            return {"status": resp.status_code, "error": resp.text}
        data = resp.json()
        item = data.get("item") or {}
        return {
            "playing": data.get("is_playing", False),
            "track": item.get("name"),
            "artists": [a.get("name") for a in item.get("artists") or []],
            "album": (item.get("album") or {}).get("name"),
        }


@mcp.tool()
async def spotify_list_playlists(limit: int = 20) -> list | dict:
    """List the current user's Spotify playlists (read-only)."""
    headers = _auth_headers()
    if not headers:
        return {"error": "Spotify is not authenticated. Connect Spotify OAuth in LibreChat."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            "https://api.spotify.com/v1/me/playlists",
            params={"limit": min(max(limit, 1), 50)},
            headers=headers,
        )
        if resp.status_code >= 400:
            return {"status": resp.status_code, "error": resp.text}
        return [
            {"id": p.get("id"), "name": p.get("name"), "tracks": (p.get("tracks") or {}).get("total")}
            for p in resp.json().get("items") or []
        ]
