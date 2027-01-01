from contextvars import ContextVar

import httpx
from fastmcp import FastMCP
from starlette.responses import JSONResponse

current_auth: ContextVar[str] = ContextVar("dashboard_auth", default="")


def build_dashboard_mcp() -> FastMCP | None:
    """Auto-generate a FastMCP instance from Dashboard API's OpenAPI spec."""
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
    return FastMCP.from_openapi(openapi_spec=spec, client=client, name="dashboard")


class RequireBearerMiddleware:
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


def build_dashboard_app():
    dash_mcp = build_dashboard_mcp()
    if dash_mcp is None:
        return None
    return RequireBearerMiddleware(dash_mcp.http_app(path="/"))
