# SearXNG

Internal-only self-hosted metasearch engine used by **LibreChat**'s built-in `webSearch` (`http://searxng:8080`).

## Notes

- Attached only to `homelab-net` (not exposed via Traefik).
- `search.formats` enables `json` for LibreChat Web Search API calls.
- `volumes/secrets/searxng_secret` (`0600`) is generated automatically by `./setup.py --service searxng`.
