"""Reusable Authentik Bearer-token RBAC middleware for admin-only MCP servers."""

from __future__ import annotations

import os
import time
from typing import Callable

import httpx
from starlette.responses import JSONResponse

_CACHE_TTL_S = 60.0
_token_cache: dict[str, tuple[float, list[str]]] = {}


def _authentik_userinfo_url() -> str | None:
    auth_svc = os.environ.get("AUTHENTIK_SERVICE_NAME", "").strip()
    domain = os.environ.get("HOMELAB_HOSTNAME", "").strip()
    if auth_svc and domain:
        return f"https://{auth_svc}.{domain}/application/o/userinfo/"
    return None


async def _fetch_groups(bearer: str) -> list[str] | None:
    now = time.monotonic()
    cached = _token_cache.get(bearer)
    if cached and cached[0] > now:
        return cached[1]
    url = _authentik_userinfo_url()
    if not url:
        return None
    try:
        import ssl
        import certifi

        ctx = ssl.create_default_context(cafile=certifi.where())
        ca = os.environ.get("SSL_CERT_FILE", "/etc/ssl/certs/homelab-ca.crt")
        if os.path.exists(ca):
            ctx.load_verify_locations(cafile=ca)
        async with httpx.AsyncClient(timeout=10.0, verify=ctx) as client:
            resp = await client.get(url, headers={"Authorization": f"Bearer {bearer}"})
        if resp.status_code != 200:
            print(f"[auth] userinfo returned {resp.status_code}")
            return None
        data = resp.json()
        groups = data.get("groups") if isinstance(data.get("groups"), list) else []
        _token_cache[bearer] = (now + _CACHE_TTL_S, groups)
        return groups
    except Exception as exc:
        print(f"[auth] userinfo fetch failed: {exc}")
        return None


class RequireAuthentikGroupMiddleware:
    """Rejects requests without a valid Authentik Bearer token in `required_group`."""

    def __init__(self, app: Callable, required_group: str = "homelab-admins"):
        self.app = app
        self.lifespan = app.lifespan
        self.required_group = required_group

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
            bearer = auth[7:].strip()
            groups = await _fetch_groups(bearer)
            if groups is None:
                resp = JSONResponse(
                    {"error": "Invalid or expired token"},
                    status_code=401,
                    headers={"WWW-Authenticate": "Bearer"},
                )
                await resp(scope, receive, send)
                return
            if self.required_group and self.required_group not in groups:
                resp = JSONResponse(
                    {"error": f"Forbidden: requires {self.required_group} group"},
                    status_code=403,
                )
                await resp(scope, receive, send)
                return
        await self.app(scope, receive, send)
