from datetime import datetime, timedelta, timezone

from app.models import EmailRateLimit, MagicToken, Participant, Poll, User, utcnow


async def test_create_user(db_session):
    user = User(
        email="test@example.com",
        api_key_hash="fakehash",
        api_key_expires_at=utcnow() + timedelta(days=90),
    )
    db_session.add(user)
    await db_session.flush()
    assert user.id is not None
    assert user.email == "test@example.com"


async def test_create_poll_with_participants(db_session):
    user = User(email="pollster@example.com", api_key_hash="hash", api_key_expires_at=utcnow() + timedelta(days=90))
    db_session.add(user)
    await db_session.flush()

    poll = Poll(
        user_id=user.id,
        question="What color?",
        options=["Red", "Blue"],
        closes_in_seconds=3600,
        preview_token_hash="previewhash",
        preview_token_expires_at=utcnow() + timedelta(hours=24),
        results_delivery="email",
        voting_delivery="email",
    )
    db_session.add(poll)
    await db_session.flush()

    p1 = Participant(poll_id=poll.id, email="a@example.com", vote_token_hash="hash1")
    p2 = Participant(poll_id=poll.id, email="b@example.com", vote_token_hash="hash2")
    db_session.add_all([p1, p2])
    await db_session.flush()

    assert poll.status == "draft"
    assert len(poll.options) == 2


async def test_poll_survives_user_deletion(db_session):
    user = User(email="gone@example.com", api_key_hash="hash", api_key_expires_at=utcnow() + timedelta(days=90))
    db_session.add(user)
    await db_session.flush()

    poll = Poll(
        user_id=user.id,
        question="Test?",
        options=["A", "B"],
        closes_in_seconds=3600,
        preview_token_hash="hash",
        preview_token_expires_at=utcnow() + timedelta(hours=24),
    )
    db_session.add(poll)
    await db_session.flush()

    await db_session.delete(user)
    await db_session.flush()
    await db_session.refresh(poll)
    assert poll.user_id is None


async def test_cascade_delete_participants(db_session):
    poll = Poll(
        question="Test?",
        options=["A", "B"],
        closes_in_seconds=3600,
        preview_token_hash="hash",
        preview_token_expires_at=utcnow() + timedelta(hours=24),
    )
    db_session.add(poll)
    await db_session.flush()

    p = Participant(poll_id=poll.id, email="x@example.com", vote_token_hash="h")
    db_session.add(p)
    await db_session.flush()

    await db_session.delete(poll)
    await db_session.flush()


async def test_magic_token(db_session):
    token = MagicToken(
        token_hash="testhash",
        purpose="signup",
        email="new@example.com",
        expires_at=utcnow() + timedelta(hours=24),
    )
    db_session.add(token)
    await db_session.flush()
    assert token.used is False


async def test_email_rate_limit(db_session):
    entry = EmailRateLimit(email="user@example.com")
    db_session.add(entry)
    await db_session.flush()
    assert entry.sent_at is not None
