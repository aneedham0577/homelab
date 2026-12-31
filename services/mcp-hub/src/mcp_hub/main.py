"""Unified FastMCP Hub mounting one Streamable HTTP endpoint per service:
- /mcp/host/
- /mcp/gatus/
- /mcp/pihole/
- /mcp/gotify/
- /mcp/github/
- /mcp/immich/
- /mcp/headscale/
- /mcp/authentik/
"""

from __future__ import annotations

from contextlib import AsyncExitStack, asynccontextmanager

import httpx
import psutil
from fastmcp import FastMCP
from fastmcp.server.dependencies import get_http_headers
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

from mcp_hub.config import settings

host_mcp = FastMCP("host")
gatus_mcp = FastMCP("gatus")
pihole_mcp = FastMCP("pihole")
gotify_mcp = FastMCP("gotify")
github_mcp = FastMCP("github")
immich_mcp = FastMCP("immich")
headscale_mcp = FastMCP("headscale")
authentik_mcp = FastMCP("authentik")


# --- Host ---


@host_mcp.tool()
def host_stats() -> dict:
    """Return basic CPU, memory, and disk usage for the mcp-hub host."""
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.2),
        "memory_percent": mem.percent,
        "memory_used_gb": round(mem.used / (1024**3), 2),
        "memory_total_gb": round(mem.total / (1024**3), 2),
        "disk_percent": disk.percent,
        "disk_free_gb": round(disk.free / (1024**3), 2),
    }


# --- Gatus ---


@gatus_mcp.tool()
async def gatus_statuses() -> list | dict:
    """Fetch current endpoint health statuses from Gatus (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{settings.gatus_url.rstrip('/')}/api/v1/endpoints/statuses")
        resp.raise_for_status()
        return resp.json()


# --- Pi-hole ---


@pihole_mcp.tool()
async def pihole_summary() -> dict:
    """Fetch DNS summary statistics from Pi-hole (read-only)."""
    headers = {}
    if settings.pihole_api_token:
        headers["sid"] = settings.pihole_api_token
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.pihole_url.rstrip('/')}/api/stats/summary",
            headers=headers,
        )
        resp.raise_for_status()
        return resp.json()


# --- Gotify ---


@gotify_mcp.tool()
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


@gotify_mcp.tool()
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


# --- GitHub ---


def _get_github_token() -> str:
    try:
        headers = get_http_headers()
        auth = headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            return auth[7:].strip()
    except Exception:
        pass
    return settings.github_token


def _github_headers(token: str) -> dict[str, str]:
    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
    }


@github_mcp.tool()
async def github_list_repos(per_page: int = 20) -> list | dict:
    """List repositories accessible to the configured GitHub token (read-only)."""
    token = _get_github_token()
    if not token:
        return {"error": "GitHub is not connected. Authenticate the github MCP server or set GITHUB_TOKEN."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            "https://api.github.com/user/repos",
            params={"sort": "updated", "per_page": min(max(per_page, 1), 50)},
            headers=_github_headers(token),
        )
        resp.raise_for_status()
        return [
            {
                "full_name": r["full_name"],
                "private": r["private"],
                "updated_at": r["updated_at"],
                "html_url": r["html_url"],
            }
            for r in resp.json()
        ]


@github_mcp.tool()
async def github_list_issues(repo: str, state: str = "open", per_page: int = 20) -> list | dict:
    """List issues for a GitHub repo (e.g. 'owner/repo') (read-only)."""
    token = _get_github_token()
    if not token:
        return {"error": "GitHub is not connected. Authenticate the github MCP server or set GITHUB_TOKEN."}
    target = repo if "/" in repo else f"{settings.github_default_owner}/{repo}"
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"https://api.github.com/repos/{target}/issues",
            params={"state": state, "per_page": min(max(per_page, 1), 50)},
            headers=_github_headers(token),
        )
        resp.raise_for_status()
        return [
            {
                "number": i["number"],
                "title": i["title"],
                "state": i["state"],
                "html_url": i["html_url"],
            }
            for i in resp.json()
        ]


# --- Immich ---


@immich_mcp.tool()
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


# --- Headscale ---


@headscale_mcp.tool()
async def headscale_list_nodes() -> dict:
    """List Headscale tailnet nodes and status (read-only)."""
    if not settings.headscale_api_key:
        return {"error": "HEADSCALE_API_KEY is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.headscale_url.rstrip('/')}/api/v1/node",
            headers={"Authorization": f"Bearer {settings.headscale_api_key}"},
        )
        resp.raise_for_status()
        return resp.json()


# --- Authentik ---


@authentik_mcp.tool()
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


async def health(_request):
    return JSONResponse({"status": "ok"})


SERVICES = {
    "host": host_mcp.http_app(path="/"),
    "gatus": gatus_mcp.http_app(path="/"),
    "pihole": pihole_mcp.http_app(path="/"),
    "gotify": gotify_mcp.http_app(path="/"),
    "github": github_mcp.http_app(path="/"),
    "immich": immich_mcp.http_app(path="/"),
    "headscale": headscale_mcp.http_app(path="/"),
    "authentik": authentik_mcp.http_app(path="/"),
}


@asynccontextmanager
async def combined_lifespan(parent_app):
    async with AsyncExitStack() as stack:
        for sub_app in SERVICES.values():
            await stack.enter_async_context(sub_app.lifespan(parent_app))
        yield


app = Starlette(
    routes=[
        Route("/health", health),
        *[Mount(f"/mcp/{name}", app=sub_app) for name, sub_app in SERVICES.items()],
    ],
    lifespan=combined_lifespan,
)
