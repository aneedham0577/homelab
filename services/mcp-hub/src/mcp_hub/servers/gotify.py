from pathlib import Path

import httpx
from fastmcp import FastMCP
from fastmcp.server.dependencies import get_http_headers

from mcp_hub.config import settings
from mcp_hub.credentials import get_user_credentials

mcp = FastMCP("gotify")


def _app_token() -> str:
    if settings.gotify_app_token:
        return settings.gotify_app_token
    tokens_path = Path("/run/gotify_app_tokens.json")
    if tokens_path.exists():
        import json

        try:
            data = json.loads(tokens_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return str(data.get("Homelab") or data.get("general") or "").strip()
        except (OSError, json.JSONDecodeError):
            pass
    p = Path("/run/secrets/gotify_app_token")
    return p.read_text().strip() if p.exists() else ""


async def _client_token() -> str:
    try:
        tok = (get_http_headers(include_all=True).get("x-gotify-client-token") or "").strip()
        if tok:
            return tok
    except Exception:
        pass
    creds = await get_user_credentials()
    if creds.get("gotify_client_token"):
        return creds["gotify_client_token"]
    return settings.gotify_client_token


@mcp.tool()
async def gotify_send_alert(title: str, message: str, priority: int = 5) -> dict:
    """Send an alert notification via Gotify."""
    app_token = _app_token()
    if not app_token:
        return {"error": "gotify_app_token secret is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            f"{settings.gotify_url.rstrip('/')}/message",
            params={"token": app_token},
            json={"title": title, "message": message, "priority": priority},
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def gotify_recent_messages(limit: int = 10) -> dict:
    """List recent Gotify messages (read-only)."""
    client_token = await _client_token()
    if not client_token:
        return {"error": "GOTIFY_CLIENT_TOKEN is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.gotify_url.rstrip('/')}/message",
            params={"limit": min(max(limit, 1), 50)},
            headers={"X-Gotify-Key": client_token},
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def gotify_list_apps() -> list | dict:
    """List configured Gotify notification applications (read-only)."""
    client_token = await _client_token()
    if not client_token:
        return {"error": "GOTIFY_CLIENT_TOKEN is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.gotify_url.rstrip('/')}/application",
            headers={"X-Gotify-Key": client_token},
        )
        resp.raise_for_status()
        return resp.json()
