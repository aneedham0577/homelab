import io

import httpx
from fastmcp import FastMCP
from pypdf import PdfReader

from mcp_hub.config import settings
from mcp_hub.credentials import get_user_credentials

mcp = FastMCP("canvas")


async def _auth() -> tuple[str, dict[str, str]] | None:
    from fastmcp.server.dependencies import get_http_headers

    base = settings.canvas_base_url.rstrip("/")
    try:
        headers = get_http_headers(include_all=True)
        user_base = (headers.get("x-canvas-base-url") or "").strip().rstrip("/")
        if user_base:
            base = user_base
        user_cookie = (headers.get("x-canvas-session") or "").strip()
        if base and user_cookie:
            cookie_hdr = user_cookie if "=" in user_cookie else f"canvas_session={user_cookie}"
            return base, {"Cookie": cookie_hdr}
    except Exception:
        pass
    creds = await get_user_credentials()
    cred_base = (creds.get("canvas_base_url") or base).strip().rstrip("/")
    cred_cookie = (creds.get("canvas_session_cookie") or "").strip()
    if cred_base and cred_cookie:
        cookie_hdr = cred_cookie if "=" in cred_cookie else f"canvas_session={cred_cookie}"
        return cred_base, {"Cookie": cookie_hdr}
    if base and settings.canvas_access_token:
        return base, {"Authorization": f"Bearer {settings.canvas_access_token}"}
    return None


@mcp.tool()
async def canvas_list_courses(enrollment_state: str = "active") -> list | dict:
    """List Canvas courses for the configured user (read-only)."""
    auth = await _auth()
    if not auth:
        return {"error": "CANVAS_BASE_URL and CANVAS_ACCESS_TOKEN are not configured."}
    base, headers = auth
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            f"{base}/api/v1/courses",
            params={"enrollment_state": enrollment_state, "per_page": 50},
            headers=headers,
        )
        resp.raise_for_status()
        return [{"id": c.get("id"), "name": c.get("name"), "course_code": c.get("course_code")} for c in resp.json()]


@mcp.tool()
async def canvas_list_assignments(course_id: int, bucket: str = "upcoming") -> list | dict:
    """List assignments for a Canvas course (read-only)."""
    auth = await _auth()
    if not auth:
        return {"error": "CANVAS_BASE_URL and CANVAS_ACCESS_TOKEN are not configured."}
    base, headers = auth
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            f"{base}/api/v1/courses/{course_id}/assignments",
            params={"bucket": bucket, "per_page": 50},
            headers=headers,
        )
        resp.raise_for_status()
        return [
            {
                "id": a.get("id"),
                "name": a.get("name"),
                "due_at": a.get("due_at"),
                "points_possible": a.get("points_possible"),
            }
            for a in resp.json()
        ]


@mcp.tool()
async def canvas_list_files(course_id: int, search_term: str = "") -> list | dict:
    """List or search files (PDFs, notes, syllabi) in a Canvas course (read-only)."""
    auth = await _auth()
    if not auth:
        return {"error": "CANVAS_BASE_URL and CANVAS_ACCESS_TOKEN are not configured."}
    base, headers = auth
    params: dict = {"per_page": 50}
    if search_term:
        params["search_term"] = search_term
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(f"{base}/api/v1/courses/{course_id}/files", params=params, headers=headers)
        resp.raise_for_status()
        return [
            {
                "id": f.get("id"),
                "display_name": f.get("display_name"),
                "content_type": f.get("content-type"),
                "size": f.get("size"),
            }
            for f in resp.json()
        ]


@mcp.tool()
async def canvas_extract_pdf_text(file_id: int, max_chars: int = 8000) -> dict:
    """Download a Canvas PDF file in memory and extract its text for study guides (read-only)."""
    auth = await _auth()
    if not auth:
        return {"error": "CANVAS_BASE_URL and CANVAS_ACCESS_TOKEN are not configured."}
    base, headers = auth
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        meta = await client.get(f"{base}/api/v1/files/{file_id}", headers=headers)
        meta.raise_for_status()
        url = meta.json().get("url")
        if not url:
            return {"error": "No download URL returned for file."}
        pdf_resp = await client.get(url)
        pdf_resp.raise_for_status()
    reader = PdfReader(io.BytesIO(pdf_resp.content))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    cap = min(max(max_chars, 500), 30000)
    return {"pages": len(reader.pages), "truncated": len(text) > cap, "text": text[:cap]}


@mcp.tool()
async def canvas_get_grades(enrollment_state: str = "active") -> list | dict:
    """Get current scores and grades across Canvas courses (read-only)."""
    auth = await _auth()
    if not auth:
        return {"error": "CANVAS_BASE_URL and CANVAS_ACCESS_TOKEN are not configured."}
    base, headers = auth
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            f"{base}/api/v1/courses",
            params={"enrollment_state": enrollment_state, "include[]": "total_scores", "per_page": 50},
            headers=headers,
        )
        resp.raise_for_status()
        results = []
        for c in resp.json():
            if not isinstance(c, dict) or not c.get("name"):
                continue
            enrollments = c.get("enrollments") or []
            grade_info = enrollments[0] if enrollments else {}
            results.append(
                {
                    "course_id": c.get("id"),
                    "name": c.get("name"),
                    "current_score": grade_info.get("computed_current_score"),
                    "current_grade": grade_info.get("computed_current_grade"),
                    "final_score": grade_info.get("computed_final_score"),
                    "final_grade": grade_info.get("computed_final_grade"),
                }
            )
        return results
