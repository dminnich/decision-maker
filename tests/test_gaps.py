"""Tests for remaining gaps: error paths, edge cases, git delivery, and full lifecycle."""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from app.config import Settings
from app.markdown_parser import parse_poll_markdown, validate_poll_data
from app.models import Participant, Poll, User
from app.security import generate_api_key, hash_token

SECRET = "test-secret-key-for-testing-only"


async def _create_user(db_session, email="pollster@example.com"):
    key = generate_api_key()
    user = User(
        email=email,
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


# ── Markdown parser edge cases ──────────────────────────────────────

def test_question_exactly_500_chars():
    q = "Q" * 500
    md = f"Question: {q}\nParticipants:\n- a@b.com\nCloses in: 1 hour\nOptions:\n- A\n- B\n"
    errors = validate_poll_data(parse_poll_markdown(md))
    assert not any("500" in e for e in errors)


def test_question_501_chars_rejected():
    q = "Q" * 501
    md = f"Question: {q}\nParticipants:\n- a@b.com\nCloses in: 1 hour\nOptions:\n- A\n- B\n"
    errors = validate_poll_data(parse_poll_markdown(md))
    assert any("500" in e for e in errors)


def test_option_exactly_1024_chars():
    opt = "X" * 1024
    md = f"Question: Test?\nParticipants:\n- a@b.com\nCloses in: 1 hour\nOptions:\n- {opt}\n- B\n"
    errors = validate_poll_data(parse_poll_markdown(md))
    assert not any("too long" in e.lower() for e in errors)


def test_option_1025_chars_rejected():
    opt = "X" * 1025
    md = f"Question: Test?\nParticipants:\n- a@b.com\nCloses in: 1 hour\nOptions:\n- {opt}\n- B\n"
    errors = validate_poll_data(parse_poll_markdown(md))
    assert any("too long" in e.lower() for e in errors)


def test_empty_option_rejected():
    md = "Question: Test?\nParticipants:\n- a@b.com\nCloses in: 1 hour\nOptions:\n- \n- B\n"
    data = parse_poll_markdown(md)
    # The parser strips "- " leaving an empty string only if content follows the dash
    # With "- " (space then nothing), stripped is "", so it won't match "- " prefix
    # Either the parser skips it (< 2 options) or catches empty — both are validation errors
    errors = validate_poll_data(data)
    assert len(errors) > 0


# ── API error paths ─────────────────────────────────────────────────

async def test_create_poll_both_file_and_url(client, db_session):
    _, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"url": "http://example.com/poll.md"},
    )
    assert resp.status_code == 400
    assert "not both" in resp.json()["detail"].lower()


async def test_create_poll_neither_file_nor_url(client, db_session):
    _, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        data={},
    )
    assert resp.status_code == 400


async def test_create_poll_ftp_url_rejected(client, db_session):
    _, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        data={"url": "ftp://evil.com/payload"},
    )
    assert resp.status_code == 400
    assert "http" in resp.json()["detail"].lower()


async def test_create_poll_url_fetch_fails(client, db_session):
    """Unreachable URL results in a server error (500)."""
    _, key = await _create_user(db_session)
    with patch("app.routes.api.httpx.AsyncClient") as mock_cls:
        mock_client = AsyncMock()
        mock_client.get.side_effect = httpx.ConnectError("unreachable")
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_cls.return_value = mock_client

        resp = await client.post(
            "/api/v1/polls",
            headers={"Authorization": f"Bearer {key}"},
            data={"url": "https://example.com/poll.md"},
        )
        # The unhandled ConnectError surfaces as an error response
        assert resp.status_code >= 400


async def test_force_close_empty_comment_rejected(client, db_session):
    _, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"debug": "true"},
    )
    poll_id = resp.json()["poll_id"]
    await client.post(f"/api/v1/polls/{poll_id}/approve",
                      headers={"Authorization": f"Bearer {key}"})

    resp2 = await client.post(
        f"/api/v1/polls/{poll_id}/close",
        headers={"Authorization": f"Bearer {key}"},
        json={"comment": ""},
    )
    assert resp2.status_code == 422


async def test_force_close_draft_poll_rejected(client, db_session):
    _, key = await _create_user(db_session)
    resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {key}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"debug": "true"},
    )
    poll_id = resp.json()["poll_id"]
    # Do NOT approve — try to close a draft
    resp2 = await client.post(
        f"/api/v1/polls/{poll_id}/close",
        headers={"Authorization": f"Bearer {key}"},
        json={"comment": "Too early"},
    )
    assert resp2.status_code == 400
    assert "not open" in resp2.json()["detail"].lower()


async def test_admin_delete_nonexistent_user(client):
    resp = await client.delete(
        "/api/v1/admin/users/no-such-id",
        headers={"Authorization": "Bearer test-admin-token"},
    )
    assert resp.status_code == 404


async def test_admin_delete_nonexistent_poll(client):
    resp = await client.delete(
        "/api/v1/admin/polls/no-such-id",
        headers={"Authorization": "Bearer test-admin-token"},
    )
    assert resp.status_code == 404


async def test_vote_invalid_token(client):
    resp = await client.get("/api/v1/vote/totally-bogus-token-value")
    assert resp.status_code == 404


# ── deliver_results git path ────────────────────────────────────────

async def test_deliver_results_git(db_session):
    from app.background import deliver_results

    settings = Settings(
        secret_key="test", admin_api_token="test",
        git_forge_type="gitlab", git_api_url="https://git.example.com/api/v4",
        git_api_token="tok", git_repo="g/p", _env_file=None,
    )
    user = User(email="p@ex.com", api_key_hash="h",
                api_key_expires_at=datetime.now(timezone.utc) + timedelta(days=90))
    db_session.add(user)
    await db_session.flush()

    poll = Poll(
        user_id=user.id, question="Git deliver?", options=["A", "B"],
        closes_in_seconds=3600, status="closed",
        preview_token_hash="hgit",
        preview_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        closed_at=datetime.now(timezone.utc),
        results_delivery="git", voting_delivery="email",
    )
    db_session.add(poll)
    await db_session.flush()
    p1 = Participant(poll_id=poll.id, email="v@ex.com", vote_token_hash="hg1",
                     voted_option="A", voted_at=datetime.now(timezone.utc))
    db_session.add(p1)
    await db_session.commit()

    with patch("app.git_service.commit_results", new_callable=AsyncMock, return_value="https://git.example.com/file") as mock_git, \
         patch("app.email_service.send_results_email", new_callable=AsyncMock) as mock_email, \
         patch("app.markdown_renderer.render_results", return_value="# Results"):
        await deliver_results(db_session, settings)
        await db_session.commit()
        await db_session.refresh(poll)

        assert poll.results_delivered is True
        mock_git.assert_called_once()
        for call in mock_email.call_args_list:
            assert call.kwargs.get("link") == "https://git.example.com/file"


async def test_deliver_results_git_forge_failure_does_not_mark_delivered(db_session):
    from app.background import deliver_results

    settings = Settings(secret_key="test", admin_api_token="test",
                        git_forge_type="gitlab", git_api_url="https://git.example.com/api/v4",
                        git_api_token="tok", git_repo="g/p", _env_file=None)
    user = User(email="p@ex.com", api_key_hash="h",
                api_key_expires_at=datetime.now(timezone.utc) + timedelta(days=90))
    db_session.add(user)
    await db_session.flush()

    poll = Poll(
        user_id=user.id, question="Forge down?", options=["A", "B"],
        closes_in_seconds=3600, status="closed",
        preview_token_hash="hforge",
        preview_token_expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        closed_at=datetime.now(timezone.utc),
        results_delivery="git", voting_delivery="email",
    )
    db_session.add(poll)
    await db_session.flush()
    p1 = Participant(poll_id=poll.id, email="v@ex.com", vote_token_hash="hff1",
                     voted_option="A", voted_at=datetime.now(timezone.utc))
    db_session.add(p1)
    await db_session.commit()

    with patch("app.git_service.commit_results", new_callable=AsyncMock, side_effect=Exception("503")), \
         patch("app.markdown_renderer.render_results", return_value="# Results"):
        await deliver_results(db_session, settings)
        await db_session.commit()
        await db_session.refresh(poll)
        assert poll.results_delivered is False


# ── Full lifecycle E2E ──────────────────────────────────────────────

async def test_full_lifecycle(client, db_session):
    """Signup -> create poll -> approve -> vote (all) -> auto-close -> deliver."""
    from app.models import MagicToken
    from app.security import generate_magic_token

    # 1. Simulate signup: insert magic token, verify it to get an API key
    token = generate_magic_token()
    magic = MagicToken(
        token_hash=hash_token(token, SECRET),
        purpose="signup", email="lifecycle@example.com",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    db_session.add(magic)
    await db_session.commit()

    verify_resp = await client.get(f"/auth/verify/{token}")
    assert verify_resp.status_code == 200
    # Extract API key from HTML response
    import re
    match = re.search(r"(dm_[A-Za-z0-9_-]+)", verify_resp.text)
    assert match, "API key not found in verify response"
    api_key = match.group(1)

    # 2. Create poll
    create_resp = await client.post(
        "/api/v1/polls",
        headers={"Authorization": f"Bearer {api_key}"},
        files={"file": ("poll.md", VALID_MD, "text/markdown")},
        data={"debug": "true"},
    )
    assert create_resp.status_code == 201
    poll_id = create_resp.json()["poll_id"]

    # 3. Approve
    approve_resp = await client.post(
        f"/api/v1/polls/{poll_id}/approve",
        headers={"Authorization": f"Bearer {api_key}"},
    )
    assert approve_resp.status_code == 200
    links = approve_resp.json()["debug_participant_links"]
    assert len(links) == 2

    # 4. All participants vote
    for email, url in links.items():
        tok = url.split("/")[-1]
        vote_resp = await client.post(
            f"/api/v1/vote/{tok}",
            json={"option": "Red"},
        )
        assert vote_resp.status_code == 200

    # 5. Verify auto-close happened (vote on closed poll returns 410)
    first_tok = list(links.values())[0].split("/")[-1]
    closed_resp = await client.get(f"/api/v1/vote/{first_tok}")
    assert closed_resp.status_code == 410

    # 6. Deliver results via background task
    from app.background import deliver_results
    settings = Settings(secret_key=SECRET, admin_api_token="test-admin-token", _env_file=None)

    with patch("app.email_service.send_results_email", new_callable=AsyncMock), \
         patch("app.markdown_renderer.render_results", return_value="# Results"):
        await deliver_results(db_session, settings)
        await db_session.commit()

    # Verify poll is marked delivered
    from sqlalchemy import select
    result = await db_session.execute(select(Poll).where(Poll.id == poll_id))
    poll = result.scalar_one()
    assert poll.results_delivered is True
