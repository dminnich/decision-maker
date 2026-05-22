import io
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

from app.models import Participant, Poll, User
from app.security import generate_api_key, hash_token

SECRET = "test-secret-key-for-testing-only"


async def _create_user(db_session):
    key = generate_api_key()
    user = User(
        email="pollster@example.com",
        api_key_hash=hash_token(key, SECRET),
        api_key_expires_at=datetime.now(timezone.utc) + timedelta(days=90),
    )
    db_session.add(user)
    await db_session.commit()
    return user, key


VALID_MD = """Question: What color?
Participants:
- alice@example.com
- bob@example.com
Closes in: 1 hour
Results delivery: email
Voting delivery: email
Options:
- Red
- Blue
"""


async def test_create_poll_from_file(client, db_session):
    user, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"debug": "false"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "draft"
    assert data["question"] == "What color?"
    assert "preview_url" in data
    assert data["results_delivery"] == "email"
    assert data["voting_delivery"] == "email"


async def test_create_poll_validation_errors(client, db_session):
    user, key = await _create_user(db_session)
    bad_md = "Question: Test?\nOptions:\n- Only one"
    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        files={"file": ("poll.md", bad_md, "text/markdown")},
    )
    assert resp.status_code == 422


async def test_create_poll_debug_returns_links(client, db_session):
    user, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"debug": "true"},
    )
    assert resp.status_code == 201
    poll_id = resp.json()["poll_id"]

    approve_resp = await client.post(
        f"/api/v1/polls/{poll_id}/approve",
        headers={"Authorization": f"Bearer {key}"},
    )
    assert approve_resp.status_code == 200
    data = approve_resp.json()
    assert data["participants_notified"] == 0
    assert "debug_participant_links" in data
    assert "alice@example.com" in data["debug_participant_links"]


async def test_approve_poll(client, db_session):
    user, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"debug": "true"},
    )
    poll_id = resp.json()["poll_id"]

    approve_resp = await client.post(
        f"/api/v1/polls/{poll_id}/approve",
        headers={"Authorization": f"Bearer {key}"},
    )
    assert approve_resp.status_code == 200
    data = approve_resp.json()
    assert data["status"] == "open"
    assert "closes_at" in data


async def test_approve_already_approved_fails(client, db_session):
    user, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"debug": "true"},
    )
    poll_id = resp.json()["poll_id"]
    await client.post(f"/api/v1/polls/{poll_id}/approve", headers={"Authorization": f"Bearer {key}"})

    resp2 = await client.post(f"/api/v1/polls/{poll_id}/approve", headers={"Authorization": f"Bearer {key}"})
    assert resp2.status_code == 400


async def test_force_close_poll(client, db_session):
    user, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"debug": "true"},
    )
    poll_id = resp.json()["poll_id"]
    await client.post(f"/api/v1/polls/{poll_id}/approve", headers={"Authorization": f"Bearer {key}"})

    close_resp = await client.post(
        f"/api/v1/polls/{poll_id}/close",
        headers={"Authorization": f"Bearer {key}"},
        json={"comment": "Decided in meeting."},
    )
    assert close_resp.status_code == 200
    data = close_resp.json()
    assert data["force_closed"] is True
    assert data["comment"] == "Decided in meeting."


async def test_force_close_requires_comment(client, db_session):
    user, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"debug": "true"},
    )
    poll_id = resp.json()["poll_id"]
    await client.post(f"/api/v1/polls/{poll_id}/approve", headers={"Authorization": f"Bearer {key}"})

    close_resp = await client.post(
        f"/api/v1/polls/{poll_id}/close",
        headers={"Authorization": f"Bearer {key}"},
        json={},
    )
    assert close_resp.status_code == 422


async def test_vote_via_api(client, db_session):
    user, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"debug": "true"},
    )
    poll_id = resp.json()["poll_id"]
    approve_resp = await client.post(
        f"/api/v1/polls/{poll_id}/approve",
        headers={"Authorization": f"Bearer {key}"},
    )
    links = approve_resp.json()["debug_participant_links"]
    alice_url = links["alice@example.com"]
    alice_token = alice_url.split("/")[-1]

    get_resp = await client.get(f"/api/v1/vote/{alice_token}")
    assert get_resp.status_code == 200
    assert get_resp.json()["already_voted"] is False

    vote_resp = await client.post(
        f"/api/v1/vote/{alice_token}",
        json={"option": "Red", "comment": "I like red"},
    )
    assert vote_resp.status_code == 200
    assert vote_resp.json()["voted_for"] == "Red"

    vote_again = await client.post(
        f"/api/v1/vote/{alice_token}",
        json={"option": "Blue"},
    )
    assert vote_again.status_code == 409


async def test_vote_invalid_option(client, db_session):
    user, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"debug": "true"},
    )
    poll_id = resp.json()["poll_id"]
    approve_resp = await client.post(
        f"/api/v1/polls/{poll_id}/approve",
        headers={"Authorization": f"Bearer {key}"},
    )
    links = approve_resp.json()["debug_participant_links"]
    token = links["alice@example.com"].split("/")[-1]

    resp = await client.post(f"/api/v1/vote/{token}", json={"option": "Purple"})
    assert resp.status_code == 400


async def test_all_votes_auto_closes(client, db_session):
    user, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"debug": "true"},
    )
    poll_id = resp.json()["poll_id"]
    approve_resp = await client.post(
        f"/api/v1/polls/{poll_id}/approve",
        headers={"Authorization": f"Bearer {key}"},
    )
    links = approve_resp.json()["debug_participant_links"]

    for email, url in links.items():
        token = url.split("/")[-1]
        await client.post(f"/api/v1/vote/{token}", json={"option": "Red"})

    get_resp = await client.get(
        f"/api/v1/vote/{list(links.values())[0].split('/')[-1]}"
    )
    assert get_resp.status_code == 410


async def test_debug_mode_disabled_returns_403(client, db_session, monkeypatch):
    monkeypatch.setenv("ENABLE_DEBUG_MODE", "false")
    user, key = await _create_user(db_session)

    from app.config import Settings
    original_get_settings = __import__("app.config", fromlist=["get_settings"]).get_settings

    def override_settings():
        s = Settings(_env_file=None)
        return s

    from app.main import app
    from app.config import get_settings
    app.dependency_overrides[get_settings] = override_settings

    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"debug": "true"},
    )
    assert resp.status_code == 403

    app.dependency_overrides.pop(get_settings, None)


async def _create_user_with_email(db_session, email):
    key = generate_api_key()
    user = User(
        email=email,
        api_key_hash=hash_token(key, SECRET),
        api_key_expires_at=datetime.now(timezone.utc) + timedelta(days=90),
    )
    db_session.add(user)
    await db_session.commit()
    return user, key


async def test_another_user_cannot_approve(client, db_session):
    user_a, key_a = await _create_user_with_email(db_session, "a@example.com")
    user_b, key_b = await _create_user_with_email(db_session, "b@example.com")

    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key_a}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"debug": "true"},
    )
    poll_id = resp.json()["poll_id"]

    resp2 = await client.post(
        f"/api/v1/polls/{poll_id}/approve",
        headers={"Authorization": f"Bearer {key_b}"},
    )
    assert resp2.status_code == 403


async def test_another_user_cannot_force_close(client, db_session):
    user_a, key_a = await _create_user_with_email(db_session, "c@example.com")
    user_b, key_b = await _create_user_with_email(db_session, "d@example.com")

    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key_a}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"debug": "true"},
    )
    poll_id = resp.json()["poll_id"]
    await client.post(f"/api/v1/polls/{poll_id}/approve",
                      headers={"Authorization": f"Bearer {key_a}"})

    resp2 = await client.post(
        f"/api/v1/polls/{poll_id}/close",
        headers={"Authorization": f"Bearer {key_b}"},
        json={"comment": "Hijack!"},
    )
    assert resp2.status_code == 403


async def test_vote_on_closed_poll_returns_410(client, db_session):
    user, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"debug": "true"},
    )
    poll_id = resp.json()["poll_id"]
    approve_resp = await client.post(
        f"/api/v1/polls/{poll_id}/approve",
        headers={"Authorization": f"Bearer {key}"},
    )
    links = approve_resp.json()["debug_participant_links"]
    token = list(links.values())[0].split("/")[-1]

    await client.post(
        f"/api/v1/polls/{poll_id}/close",
        headers={"Authorization": f"Bearer {key}"},
        json={"comment": "Done early"},
    )

    get_resp = await client.get(f"/api/v1/vote/{token}")
    assert get_resp.status_code == 410

    post_resp = await client.post(f"/api/v1/vote/{token}", json={"option": "Red"})
    assert post_resp.status_code == 410


async def test_approve_nonexistent_poll_404(client, db_session):
    user, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/polls/nonexistent-id/approve",
        headers={"Authorization": f"Bearer {key}"},
    )
    assert resp.status_code == 404
