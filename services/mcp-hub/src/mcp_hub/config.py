from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    gotify_url: str = "http://gotify:80"
    gotify_app_token: str = ""
    gotify_client_token: str = ""

    host_api_url: str = "http://host.docker.internal:5001"
    host_api_token_file: str = "/run/secrets/host_api_token"

    gatus_url: str = "http://gatus:8080"

    pihole_url: str = "http://pihole:80"
    pihole_api_token: str = ""

    immich_url: str = "http://immich-server:2283"
    immich_api_key: str = ""

    headscale_url: str = "http://headscale:8080"
    headscale_api_key: str = ""

    authentik_url: str = "http://authentik-server:9000"
    authentik_api_token: str = ""

    dockhand_url: str = "http://dockhand:3000"
    dockhand_api_token: str = ""

    nextcloud_url: str = "http://nextcloud:80"
    nextcloud_username: str = ""
    nextcloud_app_password: str = ""

    canvas_base_url: str = ""
    canvas_access_token: str = ""

    plaid_env: str = "production"
    plaid_client_id: str = ""

    github_token: str = ""
    github_default_owner: str = ""

    traefik_url: str = "http://traefik:8080"
    searxng_url: str = "http://searxng:8080"
    restic_repo: str = ""
    restic_password: str = ""


settings = Settings()
