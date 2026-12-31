import httpx
from fastmcp import FastMCP
from fastmcp.server.dependencies import get_http_headers

mcp = FastMCP("image-gen")


def _api_key() -> str:
    try:
        return (get_http_headers(include_all=True).get("x-openrouter-api-key") or "").strip()
    except Exception:
        return ""


@mcp.tool()
async def generate_image(
    prompt: str,
    model: str = "google/gemini-2.5-flash-image-preview",
) -> dict:
    """Generate an image via OpenRouter using the caller's personal OpenRouter API key."""
    key = _api_key()
    if not key:
        return {"error": "OpenRouter API key not set. Configure it in the image-gen MCP server settings."}
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "modalities": ["image", "text"],
            },
        )
        if resp.status_code >= 400:
            return {"status": resp.status_code, "error": resp.text[:2000]}
        data = resp.json()
    msg = ((data.get("choices") or [{}])[0]).get("message") or {}
    return {
        "text": msg.get("content", ""),
        "images": msg.get("images") or [],
    }
