from datetime import datetime, timedelta, timezone

import httpx
import structlog
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import Settings, get_settings
from app.database import get_db
from app.dependencies import require_admin, require_api_key
from app.email_service import check_rate_limit, record_email_sent, send_signup_email, send_vote_request_email
from app.markdown_parser import parse_poll_markdown, validate_poll_data
from app.models import MagicToken, Participant, Poll, User, ensure_aware
from app.schemas import (
    AccountDeleteResponse,
    AdminDeleteResponse,
    HealthResponse,
    PollApproveResponse,
    PollCloseRequest,
    PollCloseResponse,
    PollCreateResponse,
    RotateResponse,
    SignupRequest,
    SignupResponse,
    VotePollResponse,
    VoteSubmitRequest,
    VoteSubmitResponse,
)
from app.security import generate_api_key, generate_magic_token, hash_token

logger = structlog.get_logger()

router = APIRouter(prefix="/api/v1", tags=["api"])


@router.get("/health", response_model=HealthResponse)
async def health_check(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "error"
    status = "healthy" if db_status == "connected" else "unhealthy"
    return HealthResponse(status=status, database=db_status, version="1.0.0")


@router.post("/auth/signup", response_model=SignupResponse)
async def signup(
    body: SignupRequest,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    logger.info("signup_request", email=body.email)

    if not await check_rate_limit(body.email, db, settings):
        logger.info("signup_rate_limited", email=body.email)
        return SignupResponse(message="If this email is valid, a signup link has been sent.")

    token = generate_magic_token()
    token_hash = hash_token(token, settings.secret_key)

    magic = MagicToken(
        token_hash=token_hash,
        purpose="signup",
        email=body.email,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=settings.magic_link_ttl_hours),
    )
    db.add(magic)
    await record_email_sent(body.email, db)
    await db.commit()

    verify_url = f"{settings.base_url}/auth/verify/{token}"
    try:
        await send_signup_email(body.email, verify_url, settings)
    except Exception:
        logger.exception("signup_email_send_failed")

    return SignupResponse(message="If this email is valid, a signup link has been sent.")


@router.post("/auth/rotate", response_model=RotateResponse)
async def rotate_api_key(
    user: User = Depends(require_api_key),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    new_key = generate_api_key(settings.api_key_prefix)
    user.api_key_hash = hash_token(new_key, settings.secret_key)
    user.api_key_expires_at = datetime.now(timezone.utc) + timedelta(days=settings.api_key_ttl_days)
    await db.commit()
    logger.info("api_key_rotated", user_id=str(user.id))
    return RotateResponse(
        api_key=new_key,
        expires_at=user.api_key_expires_at,
        message="Previous API key has been invalidated. New key expires in 90 days.",
    )


@router.delete("/auth/account", response_model=AccountDeleteResponse)
async def delete_account(
    user: User = Depends(require_api_key),
    db: AsyncSession = Depends(get_db),
):
    logger.info("account_deleted", user_id=str(user.id))
    await db.delete(user)
    await db.commit()
    return AccountDeleteResponse(message="Account deleted. Existing polls and votes are not affected.")


@router.delete("/admin/users/{user_id}", response_model=AdminDeleteResponse)
async def admin_delete_user(
    user_id: str,
    _: None = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    await db.delete(user)
    await db.commit()
    logger.info("admin_user_deleted", user_id=user_id)
    return AdminDeleteResponse(message="User removed.")


@router.delete("/admin/polls/{poll_id}", response_model=AdminDeleteResponse)
async def admin_delete_poll(
    poll_id: str,
    _: None = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Poll).where(Poll.id == poll_id))
    poll = result.scalar_one_or_none()
    if not poll:
        raise HTTPException(status_code=404, detail="Poll not found")
    await db.delete(poll)
    await db.commit()
    logger.info("admin_poll_deleted", poll_id=poll_id)
    return AdminDeleteResponse(message="Poll removed.")


@router.post("/polls", response_model=PollCreateResponse, status_code=201)
async def create_poll(
    user: User = Depends(require_api_key),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    file: UploadFile | None = File(None),
    url: str | None = Form(None),
    debug: bool = Form(False),
):
    if debug and not settings.enable_debug_mode:
        raise HTTPException(status_code=403, detail="Debug mode is not enabled on this server")

    if file and url:
        raise HTTPException(status_code=400, detail="Provide either file or url, not both")
    if not file and not url:
        raise HTTPException(status_code=400, detail="Provide either file or url")

    if file:
        MAX_UPLOAD_BYTES = 1_048_576
        raw = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(raw) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=400, detail="File too large (max 1MB)")
        content = raw.decode("utf-8")
    else:
        from urllib.parse import urlparse
        from app.security import validate_url_target
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            raise HTTPException(status_code=400, detail="Only http/https URLs are supported")
        if settings.enable_ssrf_protection:
            try:
                validate_url_target(parsed.hostname)
            except ValueError as e:
                raise HTTPException(status_code=400, detail=str(e))
        try:
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                content = resp.text
        except httpx.HTTPError as e:
            raise HTTPException(status_code=400, detail=f"Failed to fetch URL: {type(e).__name__}")

    data = parse_poll_markdown(content)
    errors = validate_poll_data(data)
    if errors:
        raise HTTPException(status_code=422, detail=errors)

    preview_token = generate_magic_token()
    preview_hash = hash_token(preview_token, settings.secret_key)
    now = datetime.now(timezone.utc)

    poll = Poll(
        user_id=user.id,
        question=data.question,
        options=data.options,
        closes_in_seconds=data.closes_in_seconds,
        preview_token_hash=preview_hash,
        preview_token_expires_at=now + timedelta(hours=settings.draft_ttl_hours),
        results_delivery=data.results_delivery,
        voting_delivery=data.voting_delivery,
        debug_mode=debug,
    )
    db.add(poll)
    await db.flush()

    for email in data.participants:
        participant = Participant(
            poll_id=poll.id,
            email=email,
            vote_token_hash="",
        )
        db.add(participant)

    await db.commit()
    await db.refresh(poll)

    logger.info("poll_created", poll_id=str(poll.id), question=data.question)

    return PollCreateResponse(
        poll_id=str(poll.id),
        status=poll.status,
        question=poll.question,
        options=poll.options,
        participants=data.participants,
        closes_in=data.closes_in,
        results_delivery=poll.results_delivery,
        voting_delivery=poll.voting_delivery,
        preview_url=f"{settings.base_url}/polls/preview/{preview_token}",
        draft_expires_at=poll.preview_token_expires_at,
    )


@router.post("/polls/{poll_id}/approve", response_model=PollApproveResponse)
async def approve_poll(
    poll_id: str,
    user: User = Depends(require_api_key),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    result = await db.execute(
        select(Poll).options(selectinload(Poll.participants)).where(Poll.id == poll_id)
    )
    poll = result.scalar_one_or_none()

    if not poll:
        raise HTTPException(status_code=404, detail="Poll not found")
    if poll.user_id != user.id:
        raise HTTPException(status_code=403, detail="You can only approve your own polls")
    if poll.status != "draft":
        raise HTTPException(status_code=400, detail=f"Poll is already {poll.status}")
    if ensure_aware(poll.preview_token_expires_at) < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Draft has expired")

    now = datetime.now(timezone.utc)
    poll.status = "open"
    poll.approved_at = now
    poll.closes_at = now + timedelta(seconds=poll.closes_in_seconds)

    debug_links = {}
    for participant in poll.participants:
        vote_token = generate_magic_token()
        participant.vote_token_hash = hash_token(vote_token, settings.secret_key)
        vote_url = f"{settings.base_url}/polls/vote/{vote_token}"

        if poll.debug_mode:
            debug_links[participant.email] = vote_url
        else:
            try:
                await send_vote_request_email(participant.email, poll.question, vote_url, settings)
                participant.email_sent = True
            except Exception:
                logger.exception("vote_email_failed", email=participant.email)

    await db.commit()
    logger.info("poll_approved", poll_id=str(poll.id))

    notified = 0 if poll.debug_mode else sum(1 for p in poll.participants if p.email_sent)

    response = PollApproveResponse(
        poll_id=str(poll.id),
        status=poll.status,
        approved_at=poll.approved_at,
        closes_at=poll.closes_at,
        participants_notified=notified,
    )
    if poll.debug_mode and debug_links:
        response.debug_participant_links = debug_links
    return response


@router.post("/polls/{poll_id}/close", response_model=PollCloseResponse)
async def force_close_poll(
    poll_id: str,
    body: PollCloseRequest,
    user: User = Depends(require_api_key),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Poll).where(Poll.id == poll_id))
    poll = result.scalar_one_or_none()

    if not poll:
        raise HTTPException(status_code=404, detail="Poll not found")
    if poll.user_id != user.id:
        raise HTTPException(status_code=403, detail="You can only close your own polls")
    if poll.status != "open":
        raise HTTPException(status_code=400, detail=f"Poll is not open (status: {poll.status})")

    poll.status = "closed"
    poll.closed_at = datetime.now(timezone.utc)
    poll.force_close_comment = body.comment
    await db.commit()

    logger.info("poll_force_closed", poll_id=str(poll.id), comment=body.comment)

    return PollCloseResponse(
        poll_id=str(poll.id),
        status=poll.status,
        closed_at=poll.closed_at,
        force_closed=True,
        comment=body.comment,
    )


@router.get("/vote/{token}", response_model=VotePollResponse)
async def view_poll_api(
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
        raise HTTPException(status_code=404, detail="Invalid token")

    poll = participant.poll
    if poll.status in ("closed", "delivered"):
        raise HTTPException(status_code=410, detail="Poll has closed")

    pollster_email = poll.user.email if poll.user else "Unknown"

    return VotePollResponse(
        poll_question=poll.question,
        pollster=pollster_email,
        options=poll.options,
        closes_at=poll.closes_at,
        already_voted=participant.voted_at is not None,
        voted_for=participant.voted_option,
        comment=participant.comment,
    )


@router.post("/vote/{token}", response_model=VoteSubmitResponse)
async def submit_vote_api(
    token: str,
    body: VoteSubmitRequest,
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
        raise HTTPException(status_code=404, detail="Invalid token")

    poll = participant.poll
    if poll.status in ("closed", "delivered"):
        raise HTTPException(status_code=410, detail="Poll has closed")
    if participant.voted_at is not None:
        raise HTTPException(status_code=409, detail="You have already voted")
    if body.option not in poll.options:
        raise HTTPException(status_code=400, detail=f"Invalid option. Must be one of: {poll.options}")

    participant.voted_option = body.option
    participant.comment = body.comment
    participant.voted_at = datetime.now(timezone.utc)

    all_voted = all(p.voted_at is not None for p in poll.participants)
    if all_voted:
        poll.status = "closed"
        poll.closed_at = datetime.now(timezone.utc)
        logger.info("poll_auto_closed", poll_id=str(poll.id))

    await db.commit()
    logger.info("vote_cast", poll_id=str(poll.id), email=participant.email)

    return VoteSubmitResponse(
        message="Vote recorded.",
        poll_question=poll.question,
        voted_for=body.option,
    )
