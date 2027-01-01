import json
import os
import ssl
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import certifi
import httpx
from fastmcp import FastMCP
from fastmcp.server.dependencies import get_http_headers

from mcp_hub.config import settings

mcp = FastMCP("finance")


def _read_secret(name: str) -> str:
    p = Path("/run/secrets") / name
    return p.read_text().strip() if p.exists() else ""


def _plaid_base() -> str:
    return "https://sandbox.plaid.com" if settings.plaid_env.lower() == "sandbox" else "https://production.plaid.com"


def _ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context(cafile=certifi.where())
    ca_path = Path("/etc/ssl/certs/homelab-ca.crt")
    if ca_path.exists():
        ctx.load_verify_locations(cafile=str(ca_path))
    return ctx


async def _current_username() -> str | None:
    try:
        auth = (get_http_headers(include_all=True).get("authorization") or "").strip()
    except Exception:
        auth = ""
    if not auth.lower().startswith("bearer "):
        return None
    authentik_host = os.environ.get("AUTHENTIK_SERVICE_NAME", "auth")
    homelab_host = os.environ.get("HOMELAB_HOSTNAME", "")
    userinfo_url = f"https://{authentik_host}.{homelab_host}/application/o/userinfo/"
    async with httpx.AsyncClient(timeout=10.0, verify=_ssl_context()) as client:
        resp = await client.get(userinfo_url, headers={"Authorization": auth})
        if resp.status_code != 200:
            return None
        info = resp.json()
        return str(info.get("preferred_username") or info.get("email") or "").strip() or None


def _user_items(username: str) -> list[dict]:
    p = Path("/run/plaid_tokens.json")
    if not p.exists():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        items = data.get(username) if isinstance(data, dict) else []
        return items if isinstance(items, list) else []
    except (OSError, json.JSONDecodeError):
        return []


async def _plaid_post(path: str, payload: dict) -> dict:
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(f"{_plaid_base()}{path}", json=payload)
        resp.raise_for_status()
        return resp.json()


def _date_range(start_date: str, end_date: str) -> tuple[str, str]:
    end = end_date.strip() or date.today().isoformat()
    start = start_date.strip() or (date.today() - timedelta(days=30)).isoformat()
    return start, end


@mcp.tool()
async def finance_get_overview() -> dict:
    """Get account balances and investment holdings for all linked Plaid accounts of the signed-in user."""
    secret = _read_secret("plaid_secret")
    if not settings.plaid_client_id or not secret:
        return {"error": "Plaid credentials are not configured on the server."}
    username = await _current_username()
    if not username:
        return {"error": "Authentik sign-in required to identify your linked Plaid accounts."}
    items = _user_items(username)
    if not items:
        return {"error": f"No Plaid accounts linked for user '{username}'. Link accounts at /plaid on the Dashboard."}
    result: dict = {"user": username, "accounts": {}}
    for item in items:
        label = item.get("institution") or item.get("item_id") or "Linked Account"
        token = item.get("access_token") or ""
        if not token:
            continue
        base_payload = {"client_id": settings.plaid_client_id, "secret": secret, "access_token": token}
        entry: dict = {"balances": await _plaid_post("/accounts/balance/get", base_payload)}
        try:
            entry["holdings"] = await _plaid_post("/investments/holdings/get", base_payload)
        except httpx.HTTPStatusError:
            pass
        result["accounts"][label] = entry
    return result


@mcp.tool()
async def finance_get_transactions(start_date: str = "", end_date: str = "", count: int = 50) -> dict:
    """Get transactions across all linked Plaid accounts over a date range (YYYY-MM-DD; defaults to last 30 days)."""
    secret = _read_secret("plaid_secret")
    if not settings.plaid_client_id or not secret:
        return {"error": "Plaid credentials are not configured on the server."}
    username = await _current_username()
    if not username:
        return {"error": "Authentik sign-in required to identify your linked Plaid accounts."}
    items = _user_items(username)
    if not items:
        return {"error": f"No Plaid accounts linked for user '{username}'. Link accounts at /plaid on the Dashboard."}
    start, end = _date_range(start_date, end_date)
    all_txs: list[dict] = []
    for item in items:
        label = item.get("institution") or item.get("item_id") or "Linked Account"
        token = item.get("access_token") or ""
        if not token:
            continue
        try:
            data = await _plaid_post(
                "/transactions/get",
                {
                    "client_id": settings.plaid_client_id,
                    "secret": secret,
                    "access_token": token,
                    "start_date": start,
                    "end_date": end,
                    "options": {"count": min(max(count, 1), 250)},
                },
            )
            for t in data.get("transactions") or []:
                all_txs.append(
                    {
                        "institution": label,
                        "date": t.get("date"),
                        "name": t.get("merchant_name") or t.get("name"),
                        "amount": t.get("amount"),
                        "category": (t.get("personal_finance_category") or {}).get("primary")
                        or ", ".join(t.get("category") or []),
                        "pending": t.get("pending", False),
                    }
                )
        except httpx.HTTPStatusError:
            pass
    all_txs.sort(key=lambda x: x.get("date") or "", reverse=True)
    return {"user": username, "start_date": start, "end_date": end, "count": len(all_txs), "transactions": all_txs}


@mcp.tool()
async def finance_get_spending_summary(start_date: str = "", end_date: str = "") -> dict:
    """Summarize spending by category and top merchants across all linked Plaid accounts (defaults to last 30 days)."""
    raw = await finance_get_transactions(start_date=start_date, end_date=end_date, count=250)
    if "error" in raw:
        return raw
    by_category: dict[str, float] = defaultdict(float)
    by_merchant: dict[str, float] = defaultdict(float)
    total_spent = 0.0
    total_income = 0.0
    for tx in raw["transactions"]:
        amt = float(tx.get("amount") or 0)
        if amt > 0:
            total_spent += amt
            by_category[tx.get("category") or "Uncategorized"] += amt
            by_merchant[tx.get("name") or "Unknown"] += amt
        else:
            total_income += abs(amt)
    return {
        "user": raw["user"],
        "start_date": raw["start_date"],
        "end_date": raw["end_date"],
        "total_spent": round(total_spent, 2),
        "total_income": round(total_income, 2),
        "net": round(total_income - total_spent, 2),
        "by_category": {k: round(v, 2) for k, v in sorted(by_category.items(), key=lambda x: -x[1])},
        "top_merchants": {k: round(v, 2) for k, v in sorted(by_merchant.items(), key=lambda x: -x[1])[:10]},
    }
