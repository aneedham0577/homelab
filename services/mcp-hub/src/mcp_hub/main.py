"""Unified FastMCP Hub exposing one combined /mcp/ endpoint plus per-service endpoints."""

from __future__ import annotations

from contextlib import AsyncExitStack, asynccontextmanager

from fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

from mcp_hub.auth import RequireAuthentikGroupMiddleware
from mcp_hub.servers import (
    canvas,
    dockhand,
    finance,
    gotify,
    immich,
    nextcloud,
    pihole,
    sandbox,
)
from mcp_hub.servers.dashboard import RequireBearerMiddleware, build_dashboard_mcp


async def health(_request):
    return JSONResponse({"status": "ok"})


# Unified FastMCP server exposing all homelab tools under one /mcp/ endpoint.
homelab_mcp = FastMCP("homelab")
for _sub in (pihole, gotify, immich, sandbox, dockhand, canvas, nextcloud, finance):
    homelab_mcp.mount(_sub.mcp)

SERVICES = {
    "pihole": pihole.mcp.http_app(path="/"),
    "gotify": RequireAuthentikGroupMiddleware(gotify.mcp.http_app(path="/")),
    "immich": immich.mcp.http_app(path="/"),
    "sandbox": sandbox.mcp.http_app(path="/"),
    "dockhand": dockhand.mcp.http_app(path="/"),
    "canvas": canvas.mcp.http_app(path="/"),
    "nextcloud": nextcloud.mcp.http_app(path="/"),
    "finance": finance.mcp.http_app(path="/"),
}

dashboard_mcp = build_dashboard_mcp()
if dashboard_mcp is not None:
    homelab_mcp.mount(dashboard_mcp)

unified_app = RequireBearerMiddleware(homelab_mcp.http_app(path="/"))

if dashboard_mcp is not None:
    SERVICES["dashboard"] = RequireBearerMiddleware(dashboard_mcp.http_app(path="/"))


@asynccontextmanager
async def combined_lifespan(parent_app):
    async with AsyncExitStack() as stack:
        await stack.enter_async_context(unified_app.lifespan(parent_app))
        for sub_app in SERVICES.values():
            await stack.enter_async_context(sub_app.lifespan(parent_app))
        yield


app = Starlette(
    routes=[
        Route("/health", health),
        *[Mount(f"/mcp/{name}", app=sub_app) for name, sub_app in SERVICES.items()],
        Mount("/mcp", app=unified_app),
    ],
    lifespan=combined_lifespan,
)
