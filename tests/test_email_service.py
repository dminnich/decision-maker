from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

from app.config import Settings
from app.email_service import check_rate_limit, record_email_sent
from app.models import EmailRateLimit


async def test_rate_limit_allows_under_threshold(db_session):
    settings = Settings(
        secret_key="test", admin_api_token="test",
        email_rate_limit_count=3, email_rate_limit_window_seconds=3600,
        _env_file=None,
    )
    assert await check_rate_limit("user@example.com", db_session, settings) is True


async def test_rate_limit_blocks_at_threshold(db_session):
    settings = Settings(
        secret_key="test", admin_api_token="test",
        email_rate_limit_count=3, email_rate_limit_window_seconds=3600,
        _env_file=None,
    )
    for _ in range(3):
        await record_email_sent("user@example.com", db_session)

    assert await check_rate_limit("user@example.com", db_session, settings) is False


async def test_rate_limit_per_email(db_session):
    settings = Settings(
        secret_key="test", admin_api_token="test",
        email_rate_limit_count=3, email_rate_limit_window_seconds=3600,
        _env_file=None,
    )
    for _ in range(3):
        await record_email_sent("a@example.com", db_session)

    assert await check_rate_limit("b@example.com", db_session, settings) is True
