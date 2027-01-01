import xml.etree.ElementTree as ET

import httpx
from fastmcp import FastMCP

from mcp_hub.config import settings
from mcp_hub.credentials import get_user_credentials

mcp = FastMCP("nextcloud")

_DAV_NS = {"d": "DAV:"}


async def _auth() -> tuple[str, str] | None:
    from fastmcp.server.dependencies import get_http_headers

    try:
        headers = get_http_headers(include_all=True)
        user = (headers.get("x-nextcloud-username") or "").strip()
        pw = (headers.get("x-nextcloud-app-password") or "").strip()
        if user and pw:
            return (user, pw)
    except Exception:
        pass
    creds = await get_user_credentials()
    c_user = (creds.get("nextcloud_username") or "").strip()
    c_pw = (creds.get("nextcloud_app_password") or "").strip()
    if c_user and c_pw:
        return (c_user, c_pw)
    if not settings.nextcloud_username or not settings.nextcloud_app_password:
        return None
    return (settings.nextcloud_username, settings.nextcloud_app_password)


def _dav_base(username: str) -> str:
    return f"{settings.nextcloud_url.rstrip('/')}/remote.php/dav/files/{username}"


@mcp.tool()
async def nextcloud_list_files(path: str = "") -> list | dict:
    """List files and folders at a path in Nextcloud via WebDAV (read-only)."""
    auth = await _auth()
    if not auth:
        return {"error": "NEXTCLOUD_USERNAME and NEXTCLOUD_APP_PASSWORD are not configured."}
    clean = path.lstrip("/")
    url = f"{_dav_base(auth[0])}/{clean}"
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
    auth = await _auth()
    if not auth:
        return {"error": "NEXTCLOUD_USERNAME and NEXTCLOUD_APP_PASSWORD are not configured."}
    body = f"""<?xml version="1.0" encoding="UTF-8"?>
<d:searchrequest xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns">
  <d:basicsearch>
    <d:select><d:prop><d:displayname/><d:getcontentlength/></d:prop></d:select>
    <d:from><d:scope><d:href>/files/{auth[0]}</d:href><d:depth>infinity</d:depth></d:scope></d:from>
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
    auth = await _auth()
    if not auth:
        return {"error": "NEXTCLOUD_USERNAME and NEXTCLOUD_APP_PASSWORD are not configured."}
    clean_path = path.lstrip("/")
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(f"{_dav_base(auth[0])}/{clean_path}", auth=auth)
        resp.raise_for_status()
    cap = min(max(max_chars, 500), 30000)
    return {"path": clean_path, "truncated": len(resp.text) > cap, "content": resp.text[:cap]}


_CALDAV_NS = {"d": "DAV:", "c": "urn:ietf:params:xml:ns:caldav"}


def _caldav_base(username: str) -> str:
    return f"{settings.nextcloud_url.rstrip('/')}/remote.php/dav/calendars/{username}"


def _parse_ics_summary(raw: str, comp_name: str) -> list[dict]:
    items: list[dict] = []
    block_start = f"BEGIN:{comp_name}"
    block_end = f"END:{comp_name}"
    in_block = False
    cur: dict[str, str] = {}
    for line in raw.splitlines():
        line = line.strip()
        if line == block_start:
            in_block = True
            cur = {}
        elif line == block_end and in_block:
            items.append(cur)
            in_block = False
        elif in_block and ":" in line:
            key, val = line.split(":", 1)
            base_key = key.split(";", 1)[0].upper()
            if base_key in {"SUMMARY", "DTSTART", "DTEND", "DUE", "STATUS", "DESCRIPTION", "LOCATION"}:
                cur[base_key.lower()] = val
    return items


@mcp.tool()
async def nextcloud_list_calendars() -> list[dict] | dict:
    """List calendars available for the user in Nextcloud via CalDAV (read-only)."""
    auth = await _auth()
    if not auth:
        return {"error": "NEXTCLOUD_USERNAME and NEXTCLOUD_APP_PASSWORD are not configured."}
    url = f"{_caldav_base(auth[0])}/"
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.request("PROPFIND", url, auth=auth, headers={"Depth": "1"})
        resp.raise_for_status()
    root = ET.fromstring(resp.text)
    calendars = []
    for elem in root.findall("d:response", _CALDAV_NS):
        href = elem.findtext("d:href", default="", namespaces=_CALDAV_NS)
        name = elem.findtext(".//d:displayname", default="", namespaces=_CALDAV_NS)
        is_cal = elem.find(".//c:calendar", _CALDAV_NS) is not None
        if is_cal or name:
            calendars.append({"name": name, "href": href})
    return calendars


@mcp.tool()
async def nextcloud_list_events(calendar: str = "personal", days_ahead: int = 14) -> list[dict] | dict:
    """List upcoming calendar events from Nextcloud via CalDAV (read-only)."""
    from datetime import datetime, timedelta, timezone

    auth = await _auth()
    if not auth:
        return {"error": "NEXTCLOUD_USERNAME and NEXTCLOUD_APP_PASSWORD are not configured."}
    now = datetime.now(timezone.utc)
    end = now + timedelta(days=min(max(days_ahead, 1), 365))
    start_s = now.strftime("%Y%m%dT%H%M%SZ")
    end_s = end.strftime("%Y%m%dT%H%M%SZ")
    body = f"""<?xml version="1.0" encoding="utf-8"?>
<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <d:prop><d:getetag/><c:calendar-data/></d:prop>
  <c:filter>
    <c:comp-filter name="VCALENDAR">
      <c:comp-filter name="VEVENT">
        <c:time-range start="{start_s}" end="{end_s}"/>
      </c:comp-filter>
    </c:comp-filter>
  </c:filter>
</c:calendar-query>"""
    url = f"{_caldav_base(auth[0])}/{calendar.strip('/')}/"
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.request(
            "REPORT",
            url,
            auth=auth,
            content=body,
            headers={"Depth": "1", "Content-Type": "application/xml"},
        )
        resp.raise_for_status()
    root = ET.fromstring(resp.text)
    events: list[dict] = []
    for cal_data in root.findall(".//c:calendar-data", _CALDAV_NS):
        if cal_data.text:
            events.extend(_parse_ics_summary(cal_data.text, "VEVENT"))
    return events


@mcp.tool()
async def nextcloud_list_tasks(calendar: str = "personal") -> list[dict] | dict:
    """List tasks (VTODO items) from a Nextcloud CalDAV calendar (read-only)."""
    auth = await _auth()
    if not auth:
        return {"error": "NEXTCLOUD_USERNAME and NEXTCLOUD_APP_PASSWORD are not configured."}
    body = """<?xml version="1.0" encoding="utf-8"?>
<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav">
  <d:prop><d:getetag/><c:calendar-data/></d:prop>
  <c:filter>
    <c:comp-filter name="VCALENDAR">
      <c:comp-filter name="VTODO"/>
    </c:comp-filter>
  </c:filter>
</c:calendar-query>"""
    url = f"{_caldav_base(auth[0])}/{calendar.strip('/')}/"
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.request(
            "REPORT",
            url,
            auth=auth,
            content=body,
            headers={"Depth": "1", "Content-Type": "application/xml"},
        )
        resp.raise_for_status()
    root = ET.fromstring(resp.text)
    tasks: list[dict] = []
    for cal_data in root.findall(".//c:calendar-data", _CALDAV_NS):
        if cal_data.text:
            tasks.extend(_parse_ics_summary(cal_data.text, "VTODO"))
    return tasks
