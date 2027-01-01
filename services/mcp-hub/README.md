# MCP Hub

Unified Python (`FastMCP`) service exposing one Streamable HTTP MCP endpoint per homelab or external service on the internal `homelab-net` Docker network.

## Endpoints

| Endpoint | Tools | Access | Config / Secret |
| :--- | :--- | :--- | :--- |
| `/mcp/gatus/` | `gatus_statuses`, `gatus_unhealthy_endpoints` | Read-only | `GATUS_URL` (default `http://gatus:8080`) |
| `/mcp/pihole/` | `pihole_summary`, `pihole_top_blocked`, `pihole_top_clients`, `pihole_blocking_status` | Read-only | `PIHOLE_URL`, `volumes/secrets/pihole_admin_password` |
| `/mcp/gotify/` | `gotify_send_alert`, `gotify_recent_messages`, `gotify_list_apps` | Read + Send Alert | `GOTIFY_URL`, `gotify_app_tokens.json` (`Homelab`), `GOTIFY_CLIENT_TOKEN` (user var) |
| `/mcp/immich/` | `immich_server_stats`, `immich_search_smart`, `immich_list_albums`, `immich_list_people` | Read-only | `IMMICH_URL`, `IMMICH_API_KEY` |
| `/mcp/headscale/` | `headscale_list_nodes`, `headscale_list_routes` | Read-only | `volumes/secrets/headscale_api_key` (auto-created by `setup.py`) |
| `/mcp/authentik/` | `authentik_list_applications` | Read-only | Authentik OAuth Bearer passthrough (`goauthentik.io/api` scope) |
| `/mcp/sandbox/` | `run_python` | Isolated subprocess | None |
| `/mcp/dashboard/` | Auto-generated from `http://dashboard:5000/api/docs.json` (`x-mcp-exclude: true` omitted) | RBAC via Bearer token | Authentik OAuth Bearer passthrough |
| `/mcp/dockhand/` | `dockhand_list_containers`, `dockhand_list_stacks` | Read-only | `DOCKHAND_URL`, `DOCKHAND_API_TOKEN` (user var from `/profile`) |
| `/mcp/canvas/` | `canvas_list_courses`, `canvas_list_assignments`, `canvas_list_files`, `canvas_extract_pdf_text` | Read-only | `CANVAS_BASE_URL`, `CANVAS_ACCESS_TOKEN` |
| `/mcp/nextcloud/` | `nextcloud_list_files`, `nextcloud_search_files`, `nextcloud_read_file` | Read-only | `NEXTCLOUD_URL`, `NEXTCLOUD_USERNAME`, `NEXTCLOUD_APP_PASSWORD` |
| `/mcp/finance/` | `finance_get_overview`, `finance_get_transactions`, `finance_get_spending_summary` | Read-only | `PLAID_CLIENT_ID`, `volumes/secrets/plaid_secret`, Plaid user vars |

Health check: `GET /health` → `{"status": "ok"}`.

## External App & OAuth Setup

See [docs/integrations/README.md](docs/integrations/README.md) for per-app setup guides (GitHub, Google Workspace, Spotify, Canvas, Plaid). Run `./setup.py --service mcp-hub` to interactively configure any optional Client IDs and secrets.

## Notes

- Not exposed via Traefik—only reachable by containers on `homelab-net` (e.g., LibreChat).
- `vaultwarden` is intentionally excluded.
- **Nextcloud (per-user):** Even with Authentik SSO, create an App Password in Nextcloud (**Settings → Security → Devices & sessions → Create new app password**) and paste your username + app password into LibreChat's `nextcloud` MCP settings (`customUserVars`).
- **Dockhand (per-user):** Create a user API token at `https://${DOCKHAND_SERVICE_NAME}.${HOMELAB_HOSTNAME}/profile` and paste it into `DOCKHAND_API_TOKEN` in LibreChat's `dockhand` MCP settings (`customUserVars`).
- **Pi-hole:** Uses the Pi-hole v6 API (`sid` header). Generate an app password under **Settings → Web interface / API** (Expert mode) or authenticate via `POST /api/auth` with `pihole_admin_password`.
