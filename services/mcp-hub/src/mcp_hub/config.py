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

    github_token: str = ""
    github_default_owner: str = ""


settings = Settings()
