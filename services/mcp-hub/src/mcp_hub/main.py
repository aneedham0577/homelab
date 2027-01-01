"""Unified FastMCP Hub exposing one combined /mcp/ endpoint plus per-service endpoints."""

from __future__ import annotations

from contextlib import AsyncExitStack, asynccontextmanager

from fastmcp import FastMCP
from starlette.applications import Starlette
from starlette.responses import JSONResponse, Response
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


async def thumb(request):
    asset_id = request.path_params["asset_id"]
    exp = request.query_params.get("exp", "")
    sig = request.query_params.get("sig", "")
    hit = await immich.stream_thumb(asset_id, exp, sig)
    if not hit:
        return Response(status_code=404)
    data, ctype = hit
    return Response(content=data, media_type=ctype, headers={"Cache-Control": "private, max-age=600"})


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
        Route("/thumb/{asset_id}", thumb),
        *[Mount(f"/mcp/{name}", app=sub_app) for name, sub_app in SERVICES.items()],
        Mount("/mcp", app=unified_app),
    ],
    lifespan=combined_lifespan,
)
