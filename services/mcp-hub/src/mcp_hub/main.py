"""Unified FastMCP Hub mounting one Streamable HTTP endpoint per service."""

from __future__ import annotations

from contextlib import AsyncExitStack, asynccontextmanager

from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

from mcp_hub.auth import RequireAuthentikGroupMiddleware
from mcp_hub.servers import (
    authentik,
    canvas,
    dockhand,
    finance,
    gatus,
    gotify,
    headscale,
    image_gen,
    immich,
    nextcloud,
    pihole,
    sandbox,
    spotify,
)
from mcp_hub.servers.dashboard import build_dashboard_app


async def health(_request):
    return JSONResponse({"status": "ok"})


SERVICES = {
    "gatus": RequireAuthentikGroupMiddleware(gatus.mcp.http_app(path="/")),
    "pihole": RequireAuthentikGroupMiddleware(pihole.mcp.http_app(path="/")),
    "gotify": RequireAuthentikGroupMiddleware(gotify.mcp.http_app(path="/")),
    "immich": immich.mcp.http_app(path="/"),
    "headscale": RequireAuthentikGroupMiddleware(headscale.mcp.http_app(path="/")),
    "authentik": RequireAuthentikGroupMiddleware(authentik.mcp.http_app(path="/")),
    "sandbox": sandbox.mcp.http_app(path="/"),
    "dockhand": RequireAuthentikGroupMiddleware(dockhand.mcp.http_app(path="/")),
    "canvas": canvas.mcp.http_app(path="/"),
    "nextcloud": nextcloud.mcp.http_app(path="/"),
    "finance": finance.mcp.http_app(path="/"),
    "image-gen": image_gen.mcp.http_app(path="/"),
    "spotify": spotify.mcp.http_app(path="/"),
}

dashboard_app = build_dashboard_app()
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
