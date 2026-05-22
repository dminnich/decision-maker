from datetime import datetime, timedelta, timezone

from app.models import MagicToken, Participant, Poll, User
from app.security import generate_api_key, generate_magic_token, hash_token

SECRET = "test-secret-key-for-testing-only"


async def test_landing_page(client):
    resp = await client.get("/")
    assert resp.status_code == 200
    assert "Decision Maker" in resp.text


async def test_signup_page(client):
    resp = await client.get("/auth/signup")
    assert resp.status_code == 200
    assert "Pollster" in resp.text or "pollster" in resp.text


async def test_verify_valid_signup_token(client, db_session):
    token = generate_magic_token()
    magic = MagicToken(
        token_hash=hash_token(token, SECRET),
        purpose="signup",
        email="test@example.com",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    db_session.add(magic)
    await db_session.commit()

    resp = await client.get(f"/auth/verify/{token}")
    assert resp.status_code == 200
    assert "dm_" in resp.text


async def test_verify_expired_token(client, db_session):
    token = generate_magic_token()
    magic = MagicToken(
        token_hash=hash_token(token, SECRET),
        purpose="signup",
        email="test@example.com",
        expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
    )
    db_session.add(magic)
    await db_session.commit()

    resp = await client.get(f"/auth/verify/{token}")
    assert resp.status_code == 200
    assert "expired" in resp.text.lower()


async def test_verify_used_token(client, db_session):
    token = generate_magic_token()
    magic = MagicToken(
        token_hash=hash_token(token, SECRET),
        purpose="signup",
        email="test@example.com",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        used=True,
    )
    db_session.add(magic)
    await db_session.commit()

    resp = await client.get(f"/auth/verify/{token}")
    assert resp.status_code == 200
    assert "already been used" in resp.text.lower()


async def test_vote_page_renders(client, db_session):
    user = User(email="p@ex.com", api_key_hash="h", api_key_expires_at=datetime.now(timezone.utc) + timedelta(days=90))
    db_session.add(user)
    await db_session.flush()

    vote_token = generate_magic_token()
    poll = Poll(
        user_id=user.id, question="Test poll?", options=["A", "B"],
        closes_in_seconds=3600, status="open",
        preview_token_hash="ph",
        preview_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        approved_at=datetime.now(timezone.utc),
        closes_at=datetime.now(timezone.utc) + timedelta(hours=1),
    )
    db_session.add(poll)
    await db_session.flush()

    participant = Participant(
        poll_id=poll.id, email="voter@ex.com",
        vote_token_hash=hash_token(vote_token, SECRET),
    )
    db_session.add(participant)
    await db_session.commit()

    resp = await client.get(f"/polls/vote/{vote_token}")
    assert resp.status_code == 200
    assert "Test poll?" in resp.text
    assert "Option A" in resp.text or "A" in resp.text


async def test_vote_submit_web(client, db_session):
    user = User(email="p@ex.com", api_key_hash="h", api_key_expires_at=datetime.now(timezone.utc) + timedelta(days=90))
    db_session.add(user)
    await db_session.flush()

    vote_token = generate_magic_token()
    poll = Poll(
        user_id=user.id, question="Test poll?", options=["A", "B"],
        closes_in_seconds=3600, status="open",
        preview_token_hash="ph",
        preview_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        approved_at=datetime.now(timezone.utc),
        closes_at=datetime.now(timezone.utc) + timedelta(hours=1),
    )
    db_session.add(poll)
    await db_session.flush()

    participant = Participant(
        poll_id=poll.id, email="voter@ex.com",
        vote_token_hash=hash_token(vote_token, SECRET),
    )
    db_session.add(participant)
    await db_session.commit()

    resp = await client.post(
        f"/polls/vote/{vote_token}",
        data={"option": "A", "comment": "My choice"},
    )
    assert resp.status_code == 200
    assert "recorded" in resp.text.lower() or "voted" in resp.text.lower()

    resp2 = await client.get(f"/polls/vote/{vote_token}")
    assert resp2.status_code == 200
    assert "already" in resp2.text.lower() or "previous" in resp2.text.lower() or "closed" in resp2.text.lower()


async def test_poll_preview_page(client, db_session):
    user = User(email="p@ex.com", api_key_hash="h",
                api_key_expires_at=datetime.now(timezone.utc) + timedelta(days=90))
    db_session.add(user)
    await db_session.flush()

    preview_token = generate_magic_token()
    poll = Poll(
        user_id=user.id, question="Preview me?", options=["X", "Y"],
        closes_in_seconds=3600, status="draft",
        preview_token_hash=hash_token(preview_token, SECRET),
        preview_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    db_session.add(poll)
    await db_session.flush()
    p1 = Participant(poll_id=poll.id, email="v@ex.com", vote_token_hash="h")
    db_session.add(p1)
    await db_session.commit()

    resp = await client.get(f"/polls/preview/{preview_token}")
    assert resp.status_code == 200
    assert "Preview me?" in resp.text


async def test_poll_preview_invalid_token(client):
    resp = await client.get("/polls/preview/invalid-token-value")
    assert resp.status_code == 200
    assert "invalid" in resp.text.lower()


async def test_web_approve_poll(client, db_session):
    user = User(email="p@ex.com", api_key_hash="h",
                api_key_expires_at=datetime.now(timezone.utc) + timedelta(days=90))
    db_session.add(user)
    await db_session.flush()

    preview_token = generate_magic_token()
    poll = Poll(
        user_id=user.id, question="Approve web?", options=["X", "Y"],
        closes_in_seconds=3600, status="draft", debug_mode=True,
        preview_token_hash=hash_token(preview_token, SECRET),
        preview_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    db_session.add(poll)
    await db_session.flush()
    p1 = Participant(poll_id=poll.id, email="v@ex.com", vote_token_hash="placeholder")
    db_session.add(p1)
    await db_session.commit()

    resp = await client.post(f"/polls/preview/{preview_token}/approve")
    assert resp.status_code == 200
    await db_session.refresh(poll)
    assert poll.status == "open"


async def test_web_signup_submit(client):
    resp = await client.post("/auth/signup", data={"email": "new@example.com"})
    assert resp.status_code == 200
    assert "sent" in resp.text.lower() or "signup" in resp.text.lower()
