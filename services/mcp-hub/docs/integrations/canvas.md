# Canvas LMS (Per-User Session Cookie)

Each user supplies their own Canvas URL and `canvas_session` cookie directly in the LibreChat UI (stored encrypted per user in MongoDB via `customUserVars`).

1. Log in to Canvas in your browser (e.g. `https://<school>.instructure.com`).
2. Open DevTools (`F12`) → **Application** (Chrome) or **Storage** (Firefox) → **Cookies** → copy the value of **`canvas_session`**.
3. In LibreChat, open the **`canvas`** MCP server settings and enter:
   - **Canvas Base URL:** `https://<school>.instructure.com`
   - **Canvas Session Cookie:** the `canvas_session` value
4. When your Canvas session expires, just paste the new cookie in LibreChat—no server restart needed.
