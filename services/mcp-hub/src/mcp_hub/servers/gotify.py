import httpx
from fastmcp import FastMCP

from mcp_hub.config import settings

mcp = FastMCP("gotify")


@mcp.tool()
async def gotify_send_alert(title: str, message: str, priority: int = 5) -> dict:
    """Send an alert notification via Gotify."""
    if not settings.gotify_app_token:
        return {"error": "GOTIFY_APP_TOKEN is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            f"{settings.gotify_url.rstrip('/')}/message",
            params={"token": settings.gotify_app_token},
            json={"title": title, "message": message, "priority": priority},
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def gotify_recent_messages(limit: int = 10) -> dict:
    """List recent Gotify messages (read-only)."""
    if not settings.gotify_client_token:
        return {"error": "GOTIFY_CLIENT_TOKEN is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.gotify_url.rstrip('/')}/message",
            params={"limit": min(max(limit, 1), 50)},
            headers={"X-Gotify-Key": settings.gotify_client_token},
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def gotify_list_apps() -> list | dict:
    """List configured Gotify notification applications (read-only)."""
    if not settings.gotify_client_token:
        return {"error": "GOTIFY_CLIENT_TOKEN is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.gotify_url.rstrip('/')}/application",
            headers={"X-Gotify-Key": settings.gotify_client_token},
        )
        resp.raise_for_status()
        return resp.json()
