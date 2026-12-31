"""LibreChat AI agent UI service."""
from __future__ import annotations

import getpass
import os
from pathlib import Path

from setup.service import Service, VolumeDir


class LibreChatService(Service):
    name = "librechat"
    volume_dirs = [
        VolumeDir("./services/librechat/volumes/mongo", mode=0o755),
        VolumeDir("./services/librechat/volumes/images", mode=0o755, uid=1000, gid=1000),
        VolumeDir("./services/librechat/volumes/uploads", mode=0o755, uid=1000, gid=1000),
        VolumeDir("./services/librechat/volumes/logs", mode=0o755, uid=1000, gid=1000),
    ]

    def setup(self, env: dict) -> None:
        super().setup(env)

        client_id = (env.get("GITHUB_OAUTH_CLIENT_ID") or "").strip()
        if not client_id:
            entered = input("GitHub App Client ID (leave blank to skip): ").strip()
            if entered:
                env_path = Path(".env")
                content = env_path.read_text() if env_path.exists() else ""
                if "GITHUB_OAUTH_CLIENT_ID=" not in content:
                    sep = "\n" if content and not content.endswith("\n") else ""
                    env_path.write_text(f"{content}{sep}GITHUB_OAUTH_CLIENT_ID={entered}\n")
                env["GITHUB_OAUTH_CLIENT_ID"] = entered

        secret_path = Path("./volumes/secrets/github_oauth_client_secret")
        if not secret_path.exists():
            secret = getpass.getpass("GitHub App Client Secret (leave blank to skip): ").strip()
            if secret:
                secret_path.parent.mkdir(parents=True, exist_ok=True)
                secret_path.write_text(secret)
                os.chmod(secret_path, 0o600)


service = LibreChatService()
