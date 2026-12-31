"""Unified FastMCP Hub service."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from setup.service import Service


class MCPHubService(Service):
    name = "mcp-hub"

    def setup(self, env: dict) -> None:
        super().setup(env)
        secret_path = Path("./volumes/secrets/headscale_api_key")
        if secret_path.exists() and secret_path.read_text().strip():
            return
        res = subprocess.run(
            ["docker", "exec", "headscale", "headscale", "apikeys", "create"],
            capture_output=True,
            text=True,
            check=False,
        )
        key = res.stdout.strip().splitlines()[-1].strip() if res.returncode == 0 and res.stdout.strip() else ""
        if key:
            secret_path.parent.mkdir(parents=True, exist_ok=True)
            secret_path.write_text(key)
            os.chmod(secret_path, 0o600)


service = MCPHubService()
