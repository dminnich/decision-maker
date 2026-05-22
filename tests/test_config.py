import pytest

from app.config import Settings


def test_settings_loads_defaults(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("BASE_URL", raising=False)
    monkeypatch.delenv("ENABLE_DEBUG_MODE", raising=False)
    settings = Settings(
        secret_key="test-key",
        admin_api_token="test-admin",
        _env_file=None,
    )
    assert settings.database_url == "sqlite+aiosqlite:///./decision_maker.db"
    assert settings.base_url == "http://localhost:8000"
    assert settings.api_key_prefix == "dm_"
    assert settings.background_interval_seconds == 30
    assert settings.draft_ttl_hours == 24
    assert settings.magic_link_ttl_hours == 24
    assert settings.api_key_ttl_days == 90
    assert settings.email_rate_limit_count == 3
    assert settings.email_rate_limit_window_seconds == 3600
    assert settings.enable_debug_mode is False
    assert settings.git_forge_type == "gitlab"
    assert settings.git_branch == "main"
    assert settings.log_level == "INFO"
    assert settings.log_output == "stdout"


def test_settings_requires_secret_key(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("ADMIN_API_TOKEN", raising=False)
    with pytest.raises(Exception):
        Settings(admin_api_token="test-admin", _env_file=None)


def test_settings_requires_admin_api_token(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("ADMIN_API_TOKEN", raising=False)
    with pytest.raises(Exception):
        Settings(secret_key="test-key", _env_file=None)


def test_settings_from_env(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "env-secret")
    monkeypatch.setenv("ADMIN_API_TOKEN", "env-admin")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:pass@host/db")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("ENABLE_DEBUG_MODE", "true")
    settings = Settings(_env_file=None)
    assert settings.secret_key == "env-secret"
    assert settings.admin_api_token == "env-admin"
    assert settings.database_url == "postgresql+psycopg://user:pass@host/db"
    assert settings.log_level == "DEBUG"
    assert settings.enable_debug_mode is True
