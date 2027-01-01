"""Setup hook for the internal SearXNG metasearch service."""
from __future__ import annotations

import secrets
from pathlib import Path

from setup.service import Service


class SearxngService(Service):
    name = "searxng"
    volume_dirs = [
        ("services/searxng/volumes/cache", 977, 977),
    ]

    def setup(self, env: dict[str, str]) -> None:
        secret_path = Path("volumes/secrets/searxng_secret")
        if not secret_path.exists():
            secret_path.parent.mkdir(parents=True, exist_ok=True)
            secret_path.write_text(secrets.token_hex(32) + "\n", encoding="utf-8")
            secret_path.chmod(0o600)


service = SearxngService()
