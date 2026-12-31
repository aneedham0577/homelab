"""Unified FastMCP Hub service."""
from __future__ import annotations

import getpass
import os
import subprocess
from pathlib import Path

from setup.service import Service


def _ensure_env_var(env: dict, key: str, prompt: str) -> None:
    if (env.get(key) or "").strip():
        return
    entered = input(f"{prompt} (leave blank to skip): ").strip()
    if not entered:
        return
    env_path = Path(".env")
    content = env_path.read_text() if env_path.exists() else ""
    if f"{key}=" not in content:
        sep = "\n" if content and not content.endswith("\n") else ""
        env_path.write_text(f"{content}{sep}{key}={entered}\n")
    env[key] = entered


def _ensure_secret(filename: str, prompt: str) -> None:
    secret_path = Path("./volumes/secrets") / filename
    if secret_path.exists() and secret_path.read_text().strip():
        return
    secret = getpass.getpass(f"{prompt} (leave blank to skip): ").strip()
    if not secret:
        return
    secret_path.parent.mkdir(parents=True, exist_ok=True)
    secret_path.write_text(secret)
    os.chmod(secret_path, 0o600)


class MCPHubService(Service):
    name = "mcp-hub"

    def setup(self, env: dict) -> None:
        super().setup(env)

        # Auto-provision Headscale API key if missing
        headscale_secret = Path("./volumes/secrets/headscale_api_key")
        if not (headscale_secret.exists() and headscale_secret.read_text().strip()):
            res = subprocess.run(
                ["docker", "exec", "headscale", "headscale", "apikeys", "create"],
                capture_output=True,
                text=True,
                check=False,
            )
            key = (
                res.stdout.strip().splitlines()[-1].strip()
                if res.returncode == 0 and res.stdout.strip()
                else ""
            )
            if key:
                headscale_secret.parent.mkdir(parents=True, exist_ok=True)
                headscale_secret.write_text(key)
                os.chmod(headscale_secret, 0o600)

        # Optional external OAuth Client IDs (root .env) & Client Secrets (volumes/secrets/)
        _ensure_env_var(env, "GOOGLE_OAUTH_CLIENT_ID", "Google OAuth Client ID")
        _ensure_secret("google_oauth_client_secret", "Google OAuth Client Secret")

        _ensure_env_var(env, "MS_OAUTH_CLIENT_ID", "Microsoft Entra Client ID")
        _ensure_secret("ms_oauth_client_secret", "Microsoft Entra Client Secret")

        _ensure_env_var(env, "SLACK_OAUTH_CLIENT_ID", "Slack OAuth Client ID")
        _ensure_secret("slack_oauth_client_secret", "Slack OAuth Client Secret")

        _ensure_env_var(env, "SPOTIFY_OAUTH_CLIENT_ID", "Spotify OAuth Client ID")
        _ensure_secret("spotify_oauth_client_secret", "Spotify OAuth Client Secret")

        _ensure_env_var(env, "PLAID_CLIENT_ID", "Plaid Client ID")
        _ensure_secret("plaid_secret", "Plaid Secret")
        _ensure_secret("plaid_wells_fargo_token", "Plaid Wells Fargo Access Token")
        _ensure_secret("plaid_vanguard_token", "Plaid Vanguard Access Token")


service = MCPHubService()
