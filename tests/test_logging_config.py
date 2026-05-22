import time

from app.logging_config import censor_sensitive, censor_processor, add_timing_processor


def test_censor_api_key():
    assert "dm_***" in censor_sensitive("key is dm_abcdefghij1234")


def test_censor_email():
    assert "***@***.***" in censor_sensitive("contact alice@example.com please")


def test_censor_magic_link_vote():
    result = censor_sensitive("/vote/abcdefghijABCDEFGHIJ1234567890_-extra")
    assert "/vote/" not in result or "/***redacted***" in result


def test_censor_magic_link_preview():
    result = censor_sensitive("/preview/abcdefghijklmnop")
    assert "/***redacted***" in result


def test_censor_token_query_param():
    result = censor_sensitive("callback?token=supersecretvalue123&next=home")
    assert "supersecretvalue123" not in result


def test_censor_preserves_safe_text():
    safe = "Poll 42 closed after 3600 seconds"
    assert censor_sensitive(safe) == safe


def test_censor_processor_censors_all_string_values():
    event = {"event": "signup", "email": "user@example.com", "count": 5}
    result = censor_processor(None, None, event)
    assert result["email"] == "***@***.***"
    assert result["count"] == 5  # non-string untouched


def test_timing_processor_calculates_duration():
    event = {"event": "request", "_start_time": time.monotonic() - 0.1}
    result = add_timing_processor(None, None, event)
    assert "duration_ms" in result
    assert result["duration_ms"] >= 50  # at least 50ms (allow jitter)
    assert "_start_time" not in result


def test_timing_processor_noop_without_start():
    event = {"event": "request"}
    result = add_timing_processor(None, None, event)
    assert "duration_ms" not in result
