from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

from sqlalchemy import select

from app.background import (
    cleanup_delivered_polls,
    cleanup_expired_drafts,
    close_expired_polls,
    close_fully_voted_polls,
)
from app.models import Participant, Poll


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


async def test_cleanup_delivered_polls(db_session):
    poll = Poll(
        question="Delivered?", options=["A", "B"], closes_in_seconds=3600,
        status="closed", preview_token_hash="h",
        preview_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        results_delivered=True, results_delivered_at=datetime.now(timezone.utc),
    )
    db_session.add(poll)
    await db_session.flush()
    poll_id = poll.id

    await cleanup_delivered_polls(db_session)
    await db_session.flush()

    result = await db_session.execute(select(Poll).where(Poll.id == poll_id))
    assert result.scalar_one_or_none() is None
