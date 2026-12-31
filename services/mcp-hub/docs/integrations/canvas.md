# Canvas LMS

Canvas uses per-user Personal Access Tokens (no OAuth app required for personal use).

1. In Canvas, go to **Account → Settings → Approved Integrations → + New Access Token**.
2. Give it a purpose (e.g. `homelab-mcp`) and optional expiry date.
3. Copy the generated token immediately.
4. Configure per user via LibreChat `customUserVars` (or `CANVAS_BASE_URL` + `CANVAS_ACCESS_TOKEN` for single-user testing).
5. Your Canvas base URL is your school's domain (e.g. `https://<school>.instructure.com`).
