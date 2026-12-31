from pathlib import Path

import httpx
from fastmcp import FastMCP

from mcp_hub.config import settings

mcp = FastMCP("finance")


def _read_secret(name: str) -> str:
    p = Path("/run/secrets") / name
    return p.read_text().strip() if p.exists() else ""


def _plaid_base() -> str:
    return "https://sandbox.plaid.com" if settings.plaid_env.lower() == "sandbox" else "https://production.plaid.com"


def _access_token(institution: str) -> str:
    from fastmcp.server.dependencies import get_http_headers

    header_name = "x-plaid-vanguard-token" if institution == "vanguard" else "x-plaid-wells-fargo-token"
    try:
        val = (get_http_headers(include_all=True).get(header_name) or "").strip()
        if val:
            return val
    except Exception:
        pass
    token_file = "plaid_vanguard_token" if institution == "vanguard" else "plaid_wells_fargo_token"
    return _read_secret(token_file)


@mcp.tool()
async def finance_get_balances(institution: str = "wells_fargo") -> dict:
    """Get read-only account balances from Plaid ('wells_fargo' or 'vanguard')."""
    secret = _read_secret("plaid_secret")
    access_token = _access_token(institution)
    if not settings.plaid_client_id or not secret or not access_token:
        return {"error": f"Plaid credentials or {institution} access token are not configured."}
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            f"{_plaid_base()}/accounts/balance/get",
            json={"client_id": settings.plaid_client_id, "secret": secret, "access_token": access_token},
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def finance_get_vanguard_holdings() -> dict:
    """Get read-only Vanguard investment holdings from Plaid."""
    secret = _read_secret("plaid_secret")
    access_token = _access_token("vanguard")
    if not settings.plaid_client_id or not secret or not access_token:
        return {"error": "Plaid credentials or vanguard access token are not configured."}
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            f"{_plaid_base()}/investments/holdings/get",
            json={"client_id": settings.plaid_client_id, "secret": secret, "access_token": access_token},
        )
        resp.raise_for_status()
        return resp.json()
