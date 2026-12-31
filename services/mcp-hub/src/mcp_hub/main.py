"""Unified FastMCP Hub mounting one Streamable HTTP endpoint per service:
- /mcp/gatus/
- /mcp/pihole/
- /mcp/gotify/
- /mcp/immich/
- /mcp/headscale/
- /mcp/authentik/
- /mcp/sandbox/
"""

from __future__ import annotations

from contextlib import AsyncExitStack, asynccontextmanager
import subprocess
import sys
import tempfile

import httpx
import psutil
from fastmcp import FastMCP
from fastmcp.server.dependencies import get_http_headers
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

from mcp_hub.config import settings

gatus_mcp = FastMCP("gatus")
pihole_mcp = FastMCP("pihole")
gotify_mcp = FastMCP("gotify")
immich_mcp = FastMCP("immich")
headscale_mcp = FastMCP("headscale")
authentik_mcp = FastMCP("authentik")
sandbox_mcp = FastMCP("sandbox")


# --- Gatus ---


@gatus_mcp.tool()
async def gatus_statuses() -> list | dict:
    """Fetch current endpoint health statuses from Gatus (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{settings.gatus_url.rstrip('/')}/api/v1/endpoints/statuses")
        resp.raise_for_status()
        return resp.json()


@gatus_mcp.tool()
async def gatus_unhealthy_endpoints() -> list | dict:
    """Return only failing or degraded endpoints from Gatus (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{settings.gatus_url.rstrip('/')}/api/v1/endpoints/statuses")
        resp.raise_for_status()
        data = resp.json()
    unhealthy = []
    for ep in data if isinstance(data, list) else []:
        results = ep.get("results") or []
        latest = results[-1] if results else None
        if latest is None or not latest.get("success", False):
            unhealthy.append(
                {
                    "name": ep.get("name"),
                    "group": ep.get("group"),
                    "status": latest.get("status") if latest else None,
                    "errors": latest.get("errors") if latest else ["no results"],
                }
            )
    return unhealthy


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


def _pihole_headers() -> dict[str, str]:
    return {"sid": settings.pihole_api_token} if settings.pihole_api_token else {}


@pihole_mcp.tool()
async def pihole_top_blocked(count: int = 10) -> dict:
    """Fetch top blocked domains from Pi-hole (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.pihole_url.rstrip('/')}/api/stats/top_domains",
            params={"blocked": "true", "count": min(max(count, 1), 50)},
            headers=_pihole_headers(),
        )
        resp.raise_for_status()
        return resp.json()


@pihole_mcp.tool()
async def pihole_top_clients(count: int = 10) -> dict:
    """Fetch top DNS clients from Pi-hole (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.pihole_url.rstrip('/')}/api/stats/top_clients",
            params={"count": min(max(count, 1), 50)},
            headers=_pihole_headers(),
        )
        resp.raise_for_status()
        return resp.json()


@pihole_mcp.tool()
async def pihole_blocking_status() -> dict:
    """Check whether Pi-hole ad blocking is currently enabled (read-only)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.pihole_url.rstrip('/')}/api/dns/blocking",
            headers=_pihole_headers(),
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


@gotify_mcp.tool()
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


@immich_mcp.tool()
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


@immich_mcp.tool()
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


@immich_mcp.tool()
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


# --- Headscale ---


@headscale_mcp.tool()
async def headscale_list_nodes() -> dict:
    """List Headscale tailnet nodes and status (read-only)."""
    from pathlib import Path

    api_key = settings.headscale_api_key
    secret_path = Path("/run/secrets/headscale_api_key")
    if not api_key and secret_path.exists():
        api_key = secret_path.read_text().strip()
    if not api_key:
        return {"error": "HEADSCALE_API_KEY is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.headscale_url.rstrip('/')}/api/v1/node",
            headers={"Authorization": f"Bearer {api_key}"},
        )
        resp.raise_for_status()
        return resp.json()


@headscale_mcp.tool()
async def headscale_list_routes() -> dict:
    """List Headscale subnet routes and exit nodes (read-only)."""
    from pathlib import Path

    api_key = settings.headscale_api_key
    secret_path = Path("/run/secrets/headscale_api_key")
    if not api_key and secret_path.exists():
        api_key = secret_path.read_text().strip()
    if not api_key:
        return {"error": "HEADSCALE_API_KEY is not configured."}
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.headscale_url.rstrip('/')}/api/v1/routes",
            headers={"Authorization": f"Bearer {api_key}"},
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


# --- Sandbox ---


@sandbox_mcp.tool()
def run_python(code: str, timeout_seconds: int = 10) -> dict:
    """Execute short Python code in an isolated subprocess with a timeout and truncated output."""
    timeout = min(max(timeout_seconds, 1), 30)
    with tempfile.TemporaryDirectory() as tmpdir:
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-c", code],
                cwd=tmpdir,
                capture_output=True,
                text=True,
                timeout=timeout,
                env={"PATH": "/usr/local/bin:/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"},
            )
            return {
                "returncode": proc.returncode,
                "stdout": proc.stdout[:4000],
                "stderr": proc.stderr[:4000],
            }
        except subprocess.TimeoutExpired:
            return {"error": f"Execution timed out after {timeout}s."}


async def health(_request):
    return JSONResponse({"status": "ok"})


SERVICES = {
    "gatus": gatus_mcp.http_app(path="/"),
    "pihole": pihole_mcp.http_app(path="/"),
    "gotify": gotify_mcp.http_app(path="/"),
    "immich": immich_mcp.http_app(path="/"),
    "headscale": headscale_mcp.http_app(path="/"),
    "authentik": authentik_mcp.http_app(path="/"),
    "sandbox": sandbox_mcp.http_app(path="/"),
}


def _build_dashboard_app():
    """Auto-generate an MCP server from Dashboard API's OpenAPI spec."""
    from contextvars import ContextVar

    current_auth: ContextVar[str] = ContextVar("dashboard_auth", default="")
    spec_url = "http://dashboard:5000/api/docs.json"
    try:
        spec = httpx.get(spec_url, timeout=10.0).json()
    except Exception as exc:
        print(f"[mcp-hub] Could not load Dashboard OpenAPI spec from {spec_url}: {exc}")
        return None

    # Skip any OpenAPI operation marked x-mcp-exclude: true.
    if isinstance(spec.get("paths"), dict):
        filtered_paths = {}
        for path, item in spec["paths"].items():
            if not isinstance(item, dict):
                continue
            kept_ops = {
                method: op
                for method, op in item.items()
                if not (isinstance(op, dict) and op.get("x-mcp-exclude") is True)
            }
            if kept_ops:
                filtered_paths[path] = kept_ops
        spec["paths"] = filtered_paths

    class _AuthPassthroughClient(httpx.AsyncClient):
        async def send(self, request, *args, **kwargs):
            auth = current_auth.get()
            if auth:
                request.headers["Authorization"] = auth
            return await super().send(request, *args, **kwargs)

    client = _AuthPassthroughClient(base_url="http://dashboard:5000", timeout=15.0)
    dash_mcp = FastMCP.from_openapi(openapi_spec=spec, client=client, name="dashboard")
    inner_app = dash_mcp.http_app(path="/")

    class _RequireBearerMiddleware:
        def __init__(self, app):
            self.app = app
            self.lifespan = app.lifespan

        async def __call__(self, scope, receive, send):
            if scope["type"] == "http":
                headers = dict(scope.get("headers") or [])
                auth = headers.get(b"authorization", b"").decode()
                if not auth.lower().startswith("bearer "):
                    resp = JSONResponse(
                        {"error": "Authentication required"},
                        status_code=401,
                        headers={"WWW-Authenticate": "Bearer"},
                    )
                    await resp(scope, receive, send)
                    return
                tok = current_auth.set(auth)
                try:
                    await self.app(scope, receive, send)
                finally:
                    current_auth.reset(tok)
                return
            await self.app(scope, receive, send)

    return _RequireBearerMiddleware(inner_app)


dashboard_app = _build_dashboard_app()
if dashboard_app is not None:
    SERVICES["dashboard"] = dashboard_app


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
