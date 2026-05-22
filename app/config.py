from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite+aiosqlite:///./decision_maker.db"
    base_url: str = "http://localhost:8000"
    secret_key: str
    api_key_prefix: str = "dm_"

    background_interval_seconds: int = 30
    draft_ttl_hours: int = 24
    magic_link_ttl_hours: int = 24
    api_key_ttl_days: int = 90

    smtp_host: str = "localhost"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True
    smtp_use_ssl: bool = False
    email_from: str = "Decision Maker Tool <noreply@example.com>"
    email_rate_limit_count: int = 3
    email_rate_limit_window_seconds: int = 3600

    admin_api_token: str

    enable_debug_mode: bool = False
    enable_ssrf_protection: bool = True

    git_forge_type: str = "gitlab"
    git_api_url: str = ""
    git_api_token: str = ""
    git_repo: str = ""
    git_branch: str = "main"
    git_results_dir: str = "decisions/"

    log_level: str = "INFO"
    log_output: str = "stdout"


@lru_cache
def get_settings() -> Settings:
    return Settings()
