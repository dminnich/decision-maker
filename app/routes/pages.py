from datetime import datetime, timedelta, timezone

import structlog
from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import Settings, get_settings
from app.database import get_db
from app.email_service import send_vote_request_email
from app.templating import templates
from app.models import MagicToken, Participant, Poll, User, ensure_aware
from app.security import generate_api_key, generate_magic_token, hash_token

logger = structlog.get_logger()

router = APIRouter(tags=["pages"])


@router.get("/", response_class=HTMLResponse)
async def landing_page(request: Request):
    return templates.TemplateResponse(request, "landing.html")


@router.get("/auth/signup", response_class=HTMLResponse)
async def signup_page(request: Request):
    return templates.TemplateResponse(request, "signup.html")


@router.post("/auth/signup", response_class=HTMLResponse)
async def signup_submit(
    request: Request,
    email: str = Form(...),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    from app.email_service import check_rate_limit, record_email_sent, send_signup_email
    from app.markdown_parser import EMAIL_REGEX

    if not EMAIL_REGEX.match(email):
        return templates.TemplateResponse(request, "signup.html", {"message": "Please enter a valid email address."})

    if not await check_rate_limit(email, db, settings):
        return templates.TemplateResponse(request, "signup.html", {
            "message": "If this email is valid, a signup link has been sent.",
        })

    token = generate_magic_token()
    token_hash = hash_token(token, settings.secret_key)
    magic = MagicToken(
        token_hash=token_hash,
        purpose="signup",
        email=email,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=settings.magic_link_ttl_hours),
    )
    db.add(magic)
    await record_email_sent(email, db)
    await db.commit()

    verify_url = f"{settings.base_url}/auth/verify/{token}"
    try:
        await send_signup_email(email, verify_url, settings)
    except Exception:
        logger.exception("signup_email_send_failed")

    return templates.TemplateResponse(request, "signup.html", {
        "message": "If this email is valid, a signup link has been sent.",
    })


@router.get("/auth/verify/{token}", response_class=HTMLResponse)
async def verify_signup(
    request: Request,
    token: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    token_hash = hash_token(token, settings.secret_key)
    result = await db.execute(
        select(MagicToken).where(MagicToken.token_hash == token_hash)
    )
    magic = result.scalar_one_or_none()

    if not magic:
        return templates.TemplateResponse(request, "api_key_reveal.html", {"error": "Invalid link."})
    if magic.used:
        return templates.TemplateResponse(request, "api_key_reveal.html", {"error": "This link has already been used."})
    if ensure_aware(magic.expires_at) < datetime.now(timezone.utc):
        return templates.TemplateResponse(request, "api_key_reveal.html", {"error": "This link has expired."})

    magic.used = True

    existing = await db.execute(select(User).where(User.email == magic.email))
    user = existing.scalar_one_or_none()

    new_key = generate_api_key(settings.api_key_prefix)
    key_hash = hash_token(new_key, settings.secret_key)
    expires_at = datetime.now(timezone.utc) + timedelta(days=settings.api_key_ttl_days)

    if user:
        user.api_key_hash = key_hash
        user.api_key_expires_at = expires_at
    else:
        user = User(email=magic.email, api_key_hash=key_hash, api_key_expires_at=expires_at)
        db.add(user)

    await db.commit()
    logger.info("api_key_issued", email=magic.email, purpose=magic.purpose)

    return templates.TemplateResponse(request, "api_key_reveal.html", {
        "api_key": new_key,
        "expires_at": expires_at.strftime("%Y-%m-%d %H:%M UTC"),
        "base_url": settings.base_url,
    })


@router.get("/polls/preview/{token}", response_class=HTMLResponse)
async def poll_preview(
    request: Request,
    token: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    token_hash = hash_token(token, settings.secret_key)
    result = await db.execute(
        select(Poll)
        .options(selectinload(Poll.participants), selectinload(Poll.user))
        .where(Poll.preview_token_hash == token_hash)
    )
    poll = result.scalar_one_or_none()

    if not poll:
        return templates.TemplateResponse(request, "poll_preview.html", {"error": "Invalid preview link."})
    if ensure_aware(poll.preview_token_expires_at) < datetime.now(timezone.utc):
        return templates.TemplateResponse(request, "poll_preview.html", {"error": "This draft has expired."})
    if poll.status != "draft":
        return templates.TemplateResponse(request, "poll_preview.html", {"error": f"This poll has already been {poll.status}."})

    return templates.TemplateResponse(request, "poll_preview.html", {
        "poll": poll,
        "token": token,
        "base_url": settings.base_url,
    })


@router.post("/polls/preview/{token}/approve", response_class=HTMLResponse)
async def approve_poll_web(
    request: Request,
    token: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    token_hash = hash_token(token, settings.secret_key)
    result = await db.execute(
        select(Poll)
        .options(selectinload(Poll.participants), selectinload(Poll.user))
        .where(Poll.preview_token_hash == token_hash)
    )
    poll = result.scalar_one_or_none()

    if not poll or poll.status != "draft":
        return templates.TemplateResponse(request, "poll_preview.html", {"error": "Cannot approve this poll."})
    if ensure_aware(poll.preview_token_expires_at) < datetime.now(timezone.utc):
        return templates.TemplateResponse(request, "poll_preview.html", {"error": "This draft has expired."})

    now = datetime.now(timezone.utc)
    poll.status = "open"
    poll.approved_at = now
    poll.closes_at = now + timedelta(seconds=poll.closes_in_seconds)

    for participant in poll.participants:
        vote_token = generate_magic_token()
        participant.vote_token_hash = hash_token(vote_token, settings.secret_key)
        vote_url = f"{settings.base_url}/polls/vote/{vote_token}"

        if not poll.debug_mode:
            try:
                await send_vote_request_email(participant.email, poll.question, vote_url, settings)
                participant.email_sent = True
            except Exception:
                logger.exception("vote_email_failed", email=participant.email)

    await db.commit()
    logger.info("poll_approved_via_web", poll_id=str(poll.id))

    return templates.TemplateResponse(request, "poll_preview.html", {
        "approved": True,
        "poll": poll,
    })


@router.get("/polls/vote/{token}", response_class=HTMLResponse)
async def vote_page(
    request: Request,
    token: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    token_hash = hash_token(token, settings.secret_key)
    result = await db.execute(
        select(Participant)
        .options(selectinload(Participant.poll).selectinload(Poll.user))
        .where(Participant.vote_token_hash == token_hash)
    )
    participant = result.scalar_one_or_none()

    if not participant:
        return templates.TemplateResponse(request, "poll_closed.html", {"message": "Invalid voting link."})

    poll = participant.poll

    if poll.status in ("closed", "delivered"):
        return templates.TemplateResponse(request, "poll_closed.html", {"message": "This poll has closed. Results will be sent to you."})

    if participant.voted_at is not None:
        return templates.TemplateResponse(request, "already_voted.html", {"question": poll.question})

    pollster_email = poll.user.email if poll.user else "Unknown"

    return templates.TemplateResponse(request, "vote.html", {
        "poll": poll,
        "pollster": pollster_email,
        "token": token,
    })


@router.post("/polls/vote/{token}", response_class=HTMLResponse)
async def submit_vote_web(
    request: Request,
    token: str,
    option: str = Form(...),
    comment: str = Form(""),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    token_hash = hash_token(token, settings.secret_key)
    result = await db.execute(
        select(Participant)
        .options(selectinload(Participant.poll).selectinload(Poll.participants))
        .where(Participant.vote_token_hash == token_hash)
    )
    participant = result.scalar_one_or_none()

    if not participant:
        return templates.TemplateResponse(request, "poll_closed.html", {"message": "Invalid voting link."})

    poll = participant.poll

    if poll.status in ("closed", "delivered"):
        return templates.TemplateResponse(request, "poll_closed.html", {"message": "This poll has closed."})

    if participant.voted_at is not None:
        return templates.TemplateResponse(request, "already_voted.html", {"question": poll.question})

    if option not in poll.options:
        return templates.TemplateResponse(request, "vote.html", {
            "poll": poll, "token": token,
            "error": "Invalid option selected.",
            "pollster": poll.user.email if poll.user else "Unknown",
        })

    participant.voted_option = option
    participant.comment = comment[:2000] if comment else None
    participant.voted_at = datetime.now(timezone.utc)

    all_voted = all(p.voted_at is not None for p in poll.participants)
    if all_voted:
        poll.status = "closed"
        poll.closed_at = datetime.now(timezone.utc)
        logger.info("poll_auto_closed", poll_id=str(poll.id))

    await db.commit()
    logger.info("vote_cast_web", poll_id=str(poll.id), email=participant.email)

    return templates.TemplateResponse(request, "already_voted.html", {
        "question": poll.question, "just_voted": True,
    })
