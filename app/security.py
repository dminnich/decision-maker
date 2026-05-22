import hashlib
import hmac
import secrets

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings


def generate_api_key(prefix: str = "dm_") -> str:
    return prefix + secrets.token_urlsafe(32)


def generate_magic_token() -> str:
    return secrets.token_urlsafe(48)


def hash_token(value: str, secret_key: str) -> str:
    return hmac.new(
        secret_key.encode(), value.encode(), hashlib.sha256
    ).hexdigest()


def verify_token(value: str, stored_hash: str, secret_key: str) -> bool:
    computed = hash_token(value, secret_key)
    return hmac.compare_digest(computed, stored_hash)


async def get_user_by_api_key(
    api_key: str, db: AsyncSession, settings: Settings
):
    from app.models import User
    from datetime import datetime, timezone

    key_hash = hash_token(api_key, settings.secret_key)
    result = await db.execute(
        select(User).where(User.api_key_hash == key_hash)
    )
    user = result.scalar_one_or_none()
    if user is None:
        return None
    expires = user.api_key_expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        return None
    return user
