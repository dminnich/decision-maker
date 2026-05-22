import asyncio
from datetime import datetime, timedelta, timezone

import structlog
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import Settings
from app.models import EmailRateLimit, Participant, Poll

logger = structlog.get_logger()


async def _background_loop(settings: Settings) -> None:
    while True:
        try:
            await _run_tasks(settings)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("background_loop_error")
        await asyncio.sleep(settings.background_interval_seconds)


async def _run_tasks(settings: Settings) -> None:
    from app.database import async_session_factory

    if async_session_factory is None:
        return

    tasks = [
        lambda s: close_expired_polls(s),
        lambda s: close_fully_voted_polls(s),
        lambda s: deliver_results(s, settings),
        lambda s: cleanup_expired_drafts(s),
        lambda s: cleanup_delivered_polls(s),
        lambda s: cleanup_old_rate_limit_records(s, settings),
    ]
    for task_fn in tasks:
        try:
            async with async_session_factory() as session:
                await task_fn(session)
                await session.commit()
        except Exception:
            logger.exception("background_task_error")


async def close_expired_polls(session: AsyncSession) -> None:
    now = datetime.now(timezone.utc)
    result = await session.execute(
        select(Poll).where(Poll.status == "open", Poll.closes_at <= now)
    )
    polls = result.scalars().all()
    for poll in polls:
        poll.status = "closed"
        poll.closed_at = now
        logger.info("poll_expired", poll_id=str(poll.id))


async def close_fully_voted_polls(session: AsyncSession) -> None:
    result = await session.execute(
        select(Poll).options(selectinload(Poll.participants)).where(Poll.status == "open")
    )
    polls = result.scalars().all()
    for poll in polls:
        if poll.participants and all(p.voted_at is not None for p in poll.participants):
            poll.status = "closed"
            poll.closed_at = datetime.now(timezone.utc)
            logger.info("poll_fully_voted", poll_id=str(poll.id))


async def deliver_results(session: AsyncSession, settings: Settings) -> None:
    from app.email_service import send_results_email
    from app.git_service import commit_results
    from app.markdown_renderer import render_results, sanitize_filename

    result = await session.execute(
        select(Poll)
        .options(selectinload(Poll.participants), selectinload(Poll.user))
        .where(Poll.status == "closed", Poll.results_delivered == False)
    )
    polls = result.scalars().all()

    for poll in polls:
        try:
            results_md = render_results(poll, poll.participants)
            pollster_email = poll.user.email if poll.user else None
            all_emails = [p.email for p in poll.participants]
            if pollster_email:
                all_emails.append(pollster_email)

            if poll.results_delivery == "git":
                filename = sanitize_filename(poll.question, pollster_email or "unknown")
                try:
                    link = await commit_results(filename, results_md, settings)
                    poll.results_delivered = True
                    poll.results_delivered_at = datetime.now(timezone.utc)
                    logger.info("results_delivered", poll_id=str(poll.id), method="git")
                    for email in all_emails:
                        try:
                            await send_results_email(email, poll.question, results_md, settings, link=link, pollster_email=pollster_email or "unknown")
                        except Exception:
                            logger.exception("results_notification_email_failed", email=email)
                except Exception:
                    logger.exception("git_commit_failed_will_retry", poll_id=str(poll.id), forge=settings.git_forge_type)
            else:
                all_sent = True
                for email in all_emails:
                    try:
                        await send_results_email(email, poll.question, results_md, settings, pollster_email=pollster_email or "unknown")
                    except Exception:
                        logger.exception("results_email_failed", email=email)
                        all_sent = False
                if all_sent:
                    poll.results_delivered = True
                    poll.results_delivered_at = datetime.now(timezone.utc)
                    logger.info("results_delivered", poll_id=str(poll.id), method="email")
                else:
                    logger.warning("results_partially_delivered", poll_id=str(poll.id))
        except Exception:
            logger.exception("deliver_results_failed", poll_id=str(poll.id))


async def cleanup_expired_drafts(session: AsyncSession) -> None:
    now = datetime.now(timezone.utc)
    result = await session.execute(
        select(Poll).where(Poll.status == "draft", Poll.preview_token_expires_at <= now)
    )
    polls = result.scalars().all()
    for poll in polls:
        await session.delete(poll)
        logger.info("draft_expired_cleanup", poll_id=str(poll.id))


async def cleanup_delivered_polls(session: AsyncSession) -> None:
    grace = datetime.now(timezone.utc) - timedelta(hours=1)
    result = await session.execute(
        select(Poll).where(Poll.results_delivered == True, Poll.results_delivered_at <= grace)
    )
    polls = result.scalars().all()
    for poll in polls:
        await session.delete(poll)
        logger.info("delivered_poll_cleanup", poll_id=str(poll.id))


async def cleanup_old_rate_limit_records(session: AsyncSession, settings: Settings) -> None:
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=settings.email_rate_limit_window_seconds)
    await session.execute(
        delete(EmailRateLimit).where(EmailRateLimit.sent_at < cutoff)
    )


async def start_background_loop(settings: Settings) -> asyncio.Task:
    task = asyncio.create_task(_background_loop(settings))
    logger.info("background_loop_started", interval_seconds=settings.background_interval_seconds)
    return task
