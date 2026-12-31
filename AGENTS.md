# Homelab Agent Guidelines

## Orchestration & Service Lifecycle

- **Always use `./setup.py` when possible** for provisioning, updating, building, restarting, backing up, and restoring services:
  ```bash
  ./setup.py --service <service1> <service2>
  ```
- **Register every new service** in:
  1. `docker-compose.yml` (`include:` list)
  2. `setup/registry.py` (with a matching `services/<name>/setup.py` subclassing `setup.service.Service`)
  - Use `importlib.import_module("services.<name>.setup").service` in `setup/registry.py` for hyphenated service folders.

## Compose, Networking & Auth Conventions

- Attach services to the external `homelab-net` Docker network.
- Expose web services only through **Traefik** using `${<SERVICE>_SERVICE_NAME}.${HOMELAB_HOSTNAME}` and `${TRAEFIK_CERT_RESOLVER}` labels; keep internal-only services off Traefik.
- Gate user-facing apps with **Authentik** OIDC SSO via `services/authentik/blueprints/homelab.yaml` (idempotent blueprints; remember removals from YAML do not auto-delete existing objects in Authentik's DB).
- Trust the homelab CA (`${PROJECT_ROOT}/volumes/certificates/homelab-ca.crt`) and use `extra_hosts` with `${TRAEFIK_IP_ADDRESS}` when a container needs to reach internal HTTPS endpoints.

## Secrets & Environment Variables

- **Do not create per-service `.env` or `.env.example` files.**
- **Non-secret config** (hostnames, Client IDs, feature flags) belongs in the root `.env` and should be prompted for in the service's `setup.py` if missing.
- **Secrets** (API keys, OAuth client secrets, passwords, DB credentials) belong in `volumes/secrets/<name>` (`0600`), mounted via Docker `secrets:` and generated or prompted in `setup.py`.
- Keep sensitive services (e.g. `vaultwarden`) excluded from AI/MCP access.

## Backups & Volumes

- Store persistent service data under `services/<name>/volumes/` and declare directories in `volume_dirs` inside `services/<name>/setup.py` (set `uid`/`gid` when a container runs as non-root).
- Use `.backup_exclude` for caches/ephemeral data; leave stateful data included for `restic` backups.

## Documentation Layout

- `docs/guide/` — Numbered top-level setup guides (`1-prerequisites.md` → `10-roadmap-and-issues.md`).
- `services/<name>/README.md` — Per-service documentation.
- `services/<name>/docs/` — Additional service-specific guides (e.g., per-app integration docs).
- Keep docs, prompts, and configs free of host-specific hardware names and hardcoded IPs/domains (prefer env vars).

## Shared Assets

- Store shared service logos and icons in the root `assets/logos/` directory using clean `<service>.png` / `<service>.svg` filenames.
- Reference them from LibreChat (`/images/homelab/<service>.png`), Dashboard, Authentik, and Gotify instead of duplicating image files across service folders.
