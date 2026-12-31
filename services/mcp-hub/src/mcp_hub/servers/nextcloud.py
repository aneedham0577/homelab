import xml.etree.ElementTree as ET

import httpx
from fastmcp import FastMCP

from mcp_hub.config import settings

mcp = FastMCP("nextcloud")

_DAV_NS = {"d": "DAV:"}


def _auth() -> tuple[str, str] | None:
    from fastmcp.server.dependencies import get_http_headers

    try:
        headers = get_http_headers(include_all=True)
        user = (headers.get("x-nextcloud-username") or "").strip()
        pw = (headers.get("x-nextcloud-app-password") or "").strip()
        if user and pw:
            return (user, pw)
    except Exception:
        pass
    if not settings.nextcloud_username or not settings.nextcloud_app_password:
        return None
    return (settings.nextcloud_username, settings.nextcloud_app_password)


def _dav_base(username: str) -> str:
    return f"{settings.nextcloud_url.rstrip('/')}/remote.php/dav/files/{username}"


@mcp.tool()
async def nextcloud_list_files(path: str = "") -> list | dict:
    """List files and folders at a path in Nextcloud via WebDAV (read-only)."""
    auth = _auth()
    if not auth:
        return {"error": "NEXTCLOUD_USERNAME and NEXTCLOUD_APP_PASSWORD are not configured."}
    clean = path.lstrip("/")
    url = f"{_dav_base()}/{clean}"
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.request("PROPFIND", url, auth=auth, headers={"Depth": "1"})
        resp.raise_for_status()
    root = ET.fromstring(resp.text)
    items = []
    for elem in root.findall("d:response", _DAV_NS):
        href = elem.findtext("d:href", default="", namespaces=_DAV_NS)
        is_dir = elem.find(".//d:collection", _DAV_NS) is not None
        size = elem.findtext(".//d:getcontentlength", default="0", namespaces=_DAV_NS)
        items.append({"href": href, "is_dir": is_dir, "size": int(size) if size.isdigit() else 0})
    return items


@mcp.tool()
async def nextcloud_search_files(query: str, max_results: int = 25) -> list | dict:
    """Search filenames in Nextcloud via WebDAV SEARCH (read-only)."""
    auth = _auth()
    if not auth:
        return {"error": "NEXTCLOUD_USERNAME and NEXTCLOUD_APP_PASSWORD are not configured."}
    body = f"""<?xml version="1.0" encoding="UTF-8"?>
<d:searchrequest xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns">
  <d:basicsearch>
    <d:select><d:prop><d:displayname/><d:getcontentlength/></d:prop></d:select>
    <d:from><d:scope><d:href>/files/{settings.nextcloud_username}</d:href><d:depth>infinity</d:depth></d:scope></d:from>
    <d:where><d:like><d:prop><d:displayname/></d:prop><d:literal>%{query}%</d:literal></d:like></d:where>
    <d:limit><d:nresults>{min(max(max_results, 1), 100)}</d:nresults></d:limit>
  </d:basicsearch>
</d:searchrequest>"""
    url = f"{settings.nextcloud_url.rstrip('/')}/remote.php/dav"
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.request(
            "SEARCH",
            url,
            auth=auth,
            content=body,
            headers={"Content-Type": "text/xml"},
        )
        resp.raise_for_status()
    root = ET.fromstring(resp.text)
    return [
        {
            "href": elem.findtext("d:href", default="", namespaces=_DAV_NS),
            "name": elem.findtext(".//d:displayname", default="", namespaces=_DAV_NS),
        }
        for elem in root.findall("d:response", _DAV_NS)
    ]


@mcp.tool()
async def nextcloud_read_file(path: str, max_chars: int = 8000) -> dict:
    """Read a text/markdown file (e.g. Obsidian note) from Nextcloud via WebDAV (read-only)."""
    auth = _auth()
    if not auth:
        return {"error": "NEXTCLOUD_USERNAME and NEXTCLOUD_APP_PASSWORD are not configured."}
    clean_path = path.lstrip("/")
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(f"{_dav_base()}/{clean_path}", auth=auth)
        resp.raise_for_status()
    cap = min(max(max_chars, 500), 30000)
    return {"path": clean_path, "truncated": len(resp.text) > cap, "content": resp.text[:cap]}
