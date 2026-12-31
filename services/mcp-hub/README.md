# MCP Hub

Unified Python (`FastMCP`) service exposing one Streamable HTTP MCP endpoint per homelab or external service on the internal `homelab-net` Docker network.

## Endpoints

| Endpoint | Tools | Access | Required Env Var(s) |
| :--- | :--- | :--- | :--- |
| `/mcp/gatus/` | `gatus_statuses` | Read-only | `GATUS_URL` (default `http://gatus:8080`) |
| `/mcp/pihole/` | `pihole_summary` | Read-only | `PIHOLE_URL`, `PIHOLE_API_TOKEN` |
| `/mcp/gotify/` | `gotify_send_alert`, `gotify_recent_messages` | Read + Send Alert | `GOTIFY_URL`, `GOTIFY_APP_TOKEN`, `GOTIFY_CLIENT_TOKEN` |
| `/mcp/immich/` | `immich_server_stats` | Read-only | `IMMICH_URL`, `IMMICH_API_KEY` |
| `/mcp/headscale/` | `headscale_list_nodes` | Read-only | `HEADSCALE_URL`, `HEADSCALE_API_KEY` |
| `/mcp/authentik/` | `authentik_list_applications` | Read-only | `AUTHENTIK_URL`, `AUTHENTIK_API_TOKEN` |
| `/mcp/sandbox/` | `run_python` | Isolated subprocess | None |
| `/mcp/dashboard/` | Auto-generated from `http://dashboard:5000/api/docs.json` | RBAC via Bearer token | Authentik Bearer token passthrough |

Health check: `GET /health` → `{"status": "ok"}`.

## Notes

- Not exposed via Traefik—only reachable by containers on `homelab-net` (e.g., LibreChat).
- `vaultwarden` is intentionally excluded.
