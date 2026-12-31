"""Unified FastMCP Hub mounting grouped Streamable HTTP endpoints:
- /mcp/infra     (read-only infrastructure + Gotify alerts)
- /mcp/external  (GitHub read-only, Gmail/Calendar stubs)
- /mcp/personal  (Immich, Headscale, Authentik read-only)
"""

from __future__ import annotations

import httpx
import psutil
from fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

from mcp_hub.config import settings

infra_mcp = FastMCP("homelab-infra")
external_mcp = FastMCP("homelab-external")
personal_mcp = FastMCP("homelab-personal")


# --- Infra (Read-only + Gotify alerts) ---


@infra_mcp.tool()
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


@infra_mcp.tool()
async def gatus_statuses() -> list | dict:
    """Fetch current endpoint health statuses from Gatus (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{settings.gatus_url.rstrip('/')}/api/v1/endpoints/statuses")
        resp.raise_for_status()
        return resp.json()


@infra_mcp.tool()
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


@infra_mcp.tool()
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


@infra_mcp.tool()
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


# --- External (GitHub read-only + Gmail/Calendar status) ---


def _github_headers() -> dict[str, str]:
    headers = {"Accept": "application/vnd.github+json"}
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"
    return headers


@external_mcp.tool()
async def github_list_repos(per_page: int = 20) -> list | dict:
    """List repositories accessible to the configured GitHub token (read-only)."""
    if not settings.github_token:
        return {"error": "GITHUB_TOKEN is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            "https://api.github.com/user/repos",
            params={"sort": "updated", "per_page": min(max(per_page, 1), 50)},
            headers=_github_headers(),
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


@external_mcp.tool()
async def github_list_issues(repo: str, state: str = "open", per_page: int = 20) -> list | dict:
    """List issues for a GitHub repo (e.g. 'owner/repo') (read-only)."""
    if not settings.github_token:
        return {"error": "GITHUB_TOKEN is not configured."}
    target = repo if "/" in repo else f"{settings.github_default_owner}/{repo}"
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"https://api.github.com/repos/{target}/issues",
            params={"state": state, "per_page": min(max(per_page, 1), 50)},
            headers=_github_headers(),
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


# --- Personal & Identity (Read-only) ---


@personal_mcp.tool()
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


@personal_mcp.tool()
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


@personal_mcp.tool()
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


infra_app = infra_mcp.http_app(path="/")
external_app = external_mcp.http_app(path="/")
personal_app = personal_mcp.http_app(path="/")

app = Starlette(
    routes=[
        Route("/health", health),
        Mount("/mcp/infra", app=infra_app),
        Mount("/mcp/external", app=external_app),
        Mount("/mcp/personal", app=personal_app),
    ],
    lifespan=infra_app.lifespan,
)
