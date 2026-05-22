from datetime import datetime, timedelta, timezone

from app.models import MagicToken, User
from app.security import generate_api_key, hash_token


async def _create_user(db_session, settings_secret="test-secret-key-for-testing-only"):
    key = generate_api_key()
    user = User(
        email="pollster@example.com",
        api_key_hash=hash_token(key, settings_secret),
        api_key_expires_at=datetime.now(timezone.utc) + timedelta(days=90),
    )
    db_session.add(user)
    await db_session.commit()
    return user, key


async def test_health_endpoint(client):
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"


async def test_signup_returns_generic_message(client):
    resp = await client.post("/api/v1/auth/signup", json={"email": "new@example.com"})
    assert resp.status_code == 200
    assert "signup link" in resp.json()["message"].lower()


async def test_rotate_api_key(client, db_session):
    user, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/auth/rotate",
        headers={"Authorization": f"Bearer {key}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["api_key"].startswith("dm_")
    assert data["api_key"] != key

    resp2 = await client.post(
        "/api/v1/auth/rotate",
        headers={"Authorization": f"Bearer {key}"},
    )
    assert resp2.status_code == 401


async def test_delete_account(client, db_session):
    user, key = await _create_user(db_session)
    resp = await client.delete(
        "/api/v1/auth/account",
        headers={"Authorization": f"Bearer {key}"},
    )
    assert resp.status_code == 200
    assert "deleted" in resp.json()["message"].lower()


async def test_invalid_api_key_rejected(client):
    resp = await client.post(
        "/api/v1/auth/rotate",
        headers={"Authorization": "Bearer dm_invalid_key"},
    )
    assert resp.status_code == 401


async def test_expired_api_key_rejected(client, db_session):
    key = generate_api_key()
    user = User(
        email="expired@example.com",
        api_key_hash=hash_token(key, "test-secret-key-for-testing-only"),
        api_key_expires_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    db_session.add(user)
    await db_session.commit()

    resp = await client.post(
        "/api/v1/auth/rotate",
        headers={"Authorization": f"Bearer {key}"},
    )
    assert resp.status_code == 401


async def test_admin_delete_poll(client, db_session):
    from app.models import Poll
    poll = Poll(
        question="Test?", options=["A", "B"], closes_in_seconds=3600,
        preview_token_hash="h", preview_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    db_session.add(poll)
    await db_session.commit()

    resp = await client.delete(
        f"/api/v1/admin/polls/{poll.id}",
        headers={"Authorization": "Bearer test-admin-token"},
    )
    assert resp.status_code == 200


async def test_admin_wrong_token_rejected(client):
    resp = await client.delete(
        "/api/v1/admin/polls/fake-id",
        headers={"Authorization": "Bearer wrong-token"},
    )
    assert resp.status_code == 403
