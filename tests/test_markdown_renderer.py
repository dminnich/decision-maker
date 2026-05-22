from datetime import datetime, timezone
from types import SimpleNamespace

from app.markdown_renderer import render_results, sanitize_filename


def _make_poll(**kwargs):
    defaults = {
        "question": "What color?",
        "user": SimpleNamespace(email="pollster@example.com"),
        "opened_at": datetime(2026, 5, 17, 10, 0, tzinfo=timezone.utc),
        "approved_at": datetime(2026, 5, 17, 10, 5, tzinfo=timezone.utc),
        "closed_at": datetime(2026, 5, 18, 10, 5, tzinfo=timezone.utc),
        "force_close_comment": None,
        "options": ["Red", "Blue", "Green"],
        "results_delivery": "email",
        "voting_delivery": "email",
    }
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


def _make_participant(email, voted_option=None, comment=None, voted_at=None):
    return SimpleNamespace(
        email=email,
        voted_option=voted_option,
        comment=comment,
        voted_at=voted_at,
    )


def test_render_clear_winner():
    poll = _make_poll()
    participants = [
        _make_participant("a@ex.com", "Red", "I like red", datetime(2026, 5, 17, 11, 0, tzinfo=timezone.utc)),
        _make_participant("b@ex.com", "Red", None, datetime(2026, 5, 17, 12, 0, tzinfo=timezone.utc)),
        _make_participant("c@ex.com", "Blue", "Blue is nice", datetime(2026, 5, 17, 13, 0, tzinfo=timezone.utc)),
    ]
    result = render_results(poll, participants)
    assert "Winner: Red" in result
    assert "| Red | 2 |" in result
    assert "| Blue | 1 |" in result
    assert "| Green | 0 |" in result


def test_render_tie():
    poll = _make_poll()
    participants = [
        _make_participant("a@ex.com", "Red", None, datetime(2026, 5, 17, 11, 0, tzinfo=timezone.utc)),
        _make_participant("b@ex.com", "Blue", None, datetime(2026, 5, 17, 12, 0, tzinfo=timezone.utc)),
    ]
    result = render_results(poll, participants)
    assert "Tie" in result
    assert "outside discussions" in result


def test_render_force_close():
    poll = _make_poll(force_close_comment="We decided in a meeting instead.")
    participants = [
        _make_participant("a@ex.com", "Red", None, datetime(2026, 5, 17, 11, 0, tzinfo=timezone.utc)),
        _make_participant("b@ex.com"),
    ]
    result = render_results(poll, participants)
    assert "closed by the pollster" in result
    assert "We decided in a meeting instead." in result


def test_render_no_votes():
    poll = _make_poll()
    participants = [
        _make_participant("a@ex.com"),
        _make_participant("b@ex.com"),
    ]
    result = render_results(poll, participants)
    assert "No votes were cast" in result


def test_render_shows_non_voters():
    poll = _make_poll()
    participants = [
        _make_participant("a@ex.com", "Red", None, datetime(2026, 5, 17, 11, 0, tzinfo=timezone.utc)),
        _make_participant("b@ex.com"),
    ]
    result = render_results(poll, participants)
    assert "| b@ex.com | No |" in result


def test_render_deleted_user():
    poll = _make_poll(user=None)
    participants = [_make_participant("a@ex.com", "Red", None, datetime(2026, 5, 17, 11, 0, tzinfo=timezone.utc))]
    result = render_results(poll, participants)
    assert "account deleted" in result


def test_sanitize_filename():
    fn = sanitize_filename("What color should we use?", "alice@example.com")
    assert fn.endswith(".md")
    assert "alice_at_example.com" in fn
    assert "--" in fn
    assert "What_color" in fn
    assert " " not in fn
    assert "?" not in fn


def test_sanitize_filename_special_chars():
    fn = sanitize_filename("Will we use C++ or C#?!@", "bob.smith@example.com")
    assert "?" not in fn
    assert "!" not in fn
    assert "bob.smith_at_example.com" in fn
    assert "--" in fn
