# Roadmap, Known Issues, and Limitations

This document tracks planned feature additions, proposed service expansions, known issues, and architectural limitations across the homelab infrastructure.

---

## 🗺️ Service Roadmap

### High Priority / Planned
* **Jellyfin**: Self-hosted media server for local video and audio streaming (`media.home.aneedham.com`).
* **Paperless-ngx**: Document management system for archiving, OCR indexing, and organizing personal documents (`paperless.home.aneedham.com`).
* **Gitea / Forgejo**: Lightweight self-hosted Git service (`git.home.aneedham.com`).
* **Headplane**: Web-based administration dashboard for the Headscale VPN controller (`headplane.home.aneedham.com`).
* ~~**MCP (Model Context Protocol) Servers**~~: **Done** — Deployed **LibreChat** (`ai.home.aneedham.com`) with the unified FastMCP hub (`services/mcp-hub`) and official remote MCP servers (GitHub, Gmail, Google Maps).

---

## 🛠️ Optimizations & Architectural Improvements

* **PostgreSQL & Redis Container Consolidation**: Evaluate consolidating multiple container-specific PostgreSQL databases (Authentik, Immich, Nextcloud) into a shared multi-database cluster or single optimized database service to reduce memory consumption.
* **Rework Notifications / Alerts (Apprise Consolidation)**:
  * **Current flow**: `services/alerts/setup.py` creates individual Gotify applications/tokens per service, caches them in `services/alerts/volumes/config/gotify_app_tokens.json`, and the custom `services/alerts` gateway parses incoming webhooks to route each alert to the matching app token.
  * **Target flow**: Replace the custom gateway with **Apprise** (`caronc/apprise`) forwarding webhooks to a single **Homelab** Gotify application (plus optional Slack, Discord, or email targets configured via Apprise URLs).
  * **Migration steps**:
    1. Deploy `apprise` (or replace `services/alerts`) with a single `gotify://` target URL pointing at the `Homelab` app token (plus any future channels).
    2. Point Gatus, Dashboard, `host-api`, and `restic`/systemd hooks to Apprise's webhook endpoint.
    3. Remove per-service Gotify app provisioning and `gotify_app_tokens.json` from `services/alerts/setup.py`.
    4. Replace `gotify_send_alert` with a generic `notify` / Apprise tool, keeping Gotify read-only tools (`gotify_recent_messages`, `gotify_list_apps`) separate.
* **Secrets & Credential Encryption at Rest**:
  * **Static infra secrets (`volumes/secrets/`)**: Encrypt with **SOPS + `age`** (zero extra containers, values encrypted while key names stay readable, managed by `setup.py`).
  * **Per-user Dashboard credentials (`plaid_tokens.json`, `user_integrations.json`)**: Migrate into Dashboard's **SQLite DB** with **AES-256-GCM** encrypted values (since `mcp-hub` fetches them via Dashboard's internal API instead of mounting JSON files directly), covered by the existing SQLite backup hook.
* **Post-Quantum Cryptography (PQC) Hardening**:
  * **SSH**: Enforce hybrid PQC key exchange (`sntrup761x25519-sha512` / `mlkem768x25519-sha256` on OpenSSH 9.9+) in `sshd_config`.
  * **HTTPS / TLS (Traefik)**: Enable TLS 1.3 with hybrid PQC key exchange (`X25519MLKEM768`) as supported by the Traefik/Go build, and keep `age`/SOPS backups ready for hybrid PQC recipients (`age` ML-KEM).
  * **Headscale / WireGuard**: Configure symmetric pre-shared keys (PSKs) on Tailnet peers (WireGuard PSKs add post-quantum resistance to the handshake).
  * **Vaultwarden & RustDesk**: Symmetric at-rest encryption (AES-256 / Argon2id) is already quantum-resistant; track upstream PQC key-exchange support as it lands.

---

## 📱 Mobile & Application Deployments

* **Puzzle++ APK Build**: Package and publish the C++ Qt `puzzle-plus-plus` suite into a standalone Android APK for mobile devices using Qt for Android tooling.

---

## 🐛 Known Issues & Limitations

* **Host API Package Audit**: Pacman package updates check requires `sudo pacman -Sy` privileges executed by the `homelab-host-api` service.

---

## 📚 Documentation Index
1. [Prerequisites & Workstation Setup](./1-prerequisites.md)
2. [Storage Configuration](./2-storage.md)
3. [Network & DNS Configuration](./3-network-and-dns.md)
4. [Post-Setup Verification Checklist](./4-checklist.md)
5. [Service Management & Docker Compose](./5-services.md)
6. [Development & Git Hooks](./6-development.md)
7. [Troubleshooting & Maintenance](./7-troubleshooting.md)
8. [Services Catalog](./8-services.md)
9. [Screenshots Gallery](./9-screenshots.md)
10. **[Roadmap & Known Issues](./10-roadmap-and-issues.md)**
