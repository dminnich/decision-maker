from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

from sqlalchemy import select

from app.background import (
    cleanup_delivered_polls,
    cleanup_expired_drafts,
    cleanup_old_rate_limit_records,
    close_expired_polls,
    close_fully_voted_polls,
    deliver_results,
)
from app.config import Settings
from app.models import EmailRateLimit, Participant, Poll, User


async def test_close_expired_polls(db_session):
    poll = Poll(
        question="Expired?", options=["A", "B"], closes_in_seconds=3600,
        status="open", preview_token_hash="h",
        preview_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        approved_at=datetime.now(timezone.utc) - timedelta(hours=2),
        closes_at=datetime.now(timezone.utc) - timedelta(hours=1),
    )
    db_session.add(poll)
    await db_session.commit()

    await close_expired_polls(db_session)
    await db_session.commit()
    await db_session.refresh(poll)
    assert poll.status == "closed"


async def test_close_fully_voted(db_session):
    poll = Poll(
        question="Voted?", options=["A", "B"], closes_in_seconds=3600,
        status="open", preview_token_hash="h",
        preview_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        approved_at=datetime.now(timezone.utc),
        closes_at=datetime.now(timezone.utc) + timedelta(hours=1),
    )
    db_session.add(poll)
    await db_session.commit()

    p1 = Participant(poll_id=poll.id, email="a@ex.com", vote_token_hash="h1",
                     voted_option="A", voted_at=datetime.now(timezone.utc))
    p2 = Participant(poll_id=poll.id, email="b@ex.com", vote_token_hash="h2",
                     voted_option="B", voted_at=datetime.now(timezone.utc))
    db_session.add_all([p1, p2])
    await db_session.commit()

    await close_fully_voted_polls(db_session)
    await db_session.commit()
    await db_session.refresh(poll)
    assert poll.status == "closed"


async def test_close_not_fully_voted(db_session):
    poll = Poll(
        question="Partial?", options=["A", "B"], closes_in_seconds=3600,
        status="open", preview_token_hash="h",
        preview_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        approved_at=datetime.now(timezone.utc),
        closes_at=datetime.now(timezone.utc) + timedelta(hours=1),
    )
    db_session.add(poll)
    await db_session.flush()

    p1 = Participant(poll_id=poll.id, email="a@ex.com", vote_token_hash="h1",
                     voted_option="A", voted_at=datetime.now(timezone.utc))
    p2 = Participant(poll_id=poll.id, email="b@ex.com", vote_token_hash="h2")
    db_session.add_all([p1, p2])
    await db_session.flush()

    await close_fully_voted_polls(db_session)
    await db_session.refresh(poll)
    assert poll.status == "open"


async def test_cleanup_expired_drafts(db_session):
    poll = Poll(
        question="Old draft?", options=["A", "B"], closes_in_seconds=3600,
        status="draft", preview_token_hash="h",
        preview_token_expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
    )
    db_session.add(poll)
    await db_session.flush()
    poll_id = poll.id

    await cleanup_expired_drafts(db_session)
    await db_session.flush()

    result = await db_session.execute(select(Poll).where(Poll.id == poll_id))
    assert result.scalar_one_or_none() is None


async def test_cleanup_delivered_polls_with_grace_period(db_session):
    old_poll = Poll(
        question="Old delivered?", options=["A", "B"], closes_in_seconds=3600,
        status="closed", preview_token_hash="h",
        preview_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        results_delivered=True,
        results_delivered_at=datetime.now(timezone.utc) - timedelta(hours=2),
    )
    recent_poll = Poll(
        question="Recent delivered?", options=["A", "B"], closes_in_seconds=3600,
        status="closed", preview_token_hash="h2",
        preview_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        results_delivered=True,
        results_delivered_at=datetime.now(timezone.utc),
    )
    db_session.add_all([old_poll, recent_poll])
    await db_session.flush()
    old_id = old_poll.id
    recent_id = recent_poll.id

    await cleanup_delivered_polls(db_session)
    await db_session.flush()

    old_result = await db_session.execute(select(Poll).where(Poll.id == old_id))
    assert old_result.scalar_one_or_none() is None

    recent_result = await db_session.execute(select(Poll).where(Poll.id == recent_id))
    assert recent_result.scalar_one_or_none() is not None


async def test_deliver_results_email(db_session):
    settings = Settings(secret_key="test", admin_api_token="test", _env_file=None)
    user = User(email="pollster@ex.com", api_key_hash="h",
                api_key_expires_at=datetime.now(timezone.utc) + timedelta(days=90))
    db_session.add(user)
    await db_session.flush()

    poll = Poll(
        user_id=user.id, question="Deliver me?", options=["A", "B"],
        closes_in_seconds=3600, status="closed",
        preview_token_hash="hdeliver",
        preview_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        closed_at=datetime.now(timezone.utc),
        results_delivery="email", voting_delivery="email",
    )
    db_session.add(poll)
    await db_session.flush()

    p1 = Participant(poll_id=poll.id, email="a@ex.com", vote_token_hash="hd1",
                     voted_option="A", voted_at=datetime.now(timezone.utc))
    db_session.add(p1)
    await db_session.commit()

    with patch("app.email_service.send_results_email", new_callable=AsyncMock) as mock_email, \
         patch("app.markdown_renderer.render_results", return_value="# Results"):
        await deliver_results(db_session, settings)
        await db_session.commit()
        await db_session.refresh(poll)

        assert poll.results_delivered is True
        assert mock_email.call_count == 2


async def test_deliver_results_partial_failure(db_session):
    settings = Settings(secret_key="test", admin_api_token="test", _env_file=None)
    user = User(email="p@ex.com", api_key_hash="h",
                api_key_expires_at=datetime.now(timezone.utc) + timedelta(days=90))
    db_session.add(user)
    await db_session.flush()

    poll = Poll(
        user_id=user.id, question="Fail?", options=["A", "B"],
        closes_in_seconds=3600, status="closed",
        preview_token_hash="hfail",
        preview_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        closed_at=datetime.now(timezone.utc),
        results_delivery="email", voting_delivery="email",
    )
    db_session.add(poll)
    await db_session.flush()
    p1 = Participant(poll_id=poll.id, email="a@ex.com", vote_token_hash="hf1",
                     voted_option="A", voted_at=datetime.now(timezone.utc))
    db_session.add(p1)
    await db_session.commit()

    with patch("app.email_service.send_results_email", new_callable=AsyncMock, side_effect=Exception("SMTP down")), \
         patch("app.markdown_renderer.render_results", return_value="# Results"):
        await deliver_results(db_session, settings)
        await db_session.commit()
        await db_session.refresh(poll)
        assert poll.results_delivered is False


async def test_cleanup_old_rate_limit_records(db_session):
    settings = Settings(
        secret_key="test", admin_api_token="test",
        email_rate_limit_window_seconds=3600, _env_file=None,
    )
    old = EmailRateLimit(email="a@ex.com", sent_at=datetime.now(timezone.utc) - timedelta(hours=2))
    recent = EmailRateLimit(email="b@ex.com", sent_at=datetime.now(timezone.utc))
    db_session.add_all([old, recent])
    await db_session.commit()

    await cleanup_old_rate_limit_records(db_session, settings)
    await db_session.commit()

    result = await db_session.execute(select(EmailRateLimit))
    remaining = result.scalars().all()
    assert len(remaining) == 1
    assert remaining[0].email == "b@ex.com"
