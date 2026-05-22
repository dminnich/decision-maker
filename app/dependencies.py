import hmac as hmac_mod

from fastapi import Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_db
from app.models import User
from app.security import get_user_by_api_key


async def require_api_key(
    authorization: str = Header(..., description="Bearer dm_<key>"),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header format")

    api_key = authorization[7:]
    if not api_key.startswith(settings.api_key_prefix):
        raise HTTPException(status_code=401, detail="Invalid API key format")

    user = await get_user_by_api_key(api_key, db, settings)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired API key")

    return user


async def require_admin(
    authorization: str = Header(..., description="Bearer <admin_token>"),
    settings: Settings = Depends(get_settings),
) -> None:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header format")

    token = authorization[7:]
    if not hmac_mod.compare_digest(token, settings.admin_api_token):
        raise HTTPException(status_code=403, detail="Forbidden")
