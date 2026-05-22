from app.security import generate_api_key, generate_magic_token, hash_token, verify_token


def test_generate_api_key_has_prefix():
    key = generate_api_key()
    assert key.startswith("dm_")
    assert len(key) > 10


def test_generate_api_key_custom_prefix():
    key = generate_api_key(prefix="test_")
    assert key.startswith("test_")


def test_generate_magic_token_length():
    token = generate_magic_token()
    assert len(token) >= 40


def test_hash_and_verify():
    secret = "test-secret"
    value = "dm_some_api_key_value"
    hashed = hash_token(value, secret)
    assert verify_token(value, hashed, secret)
    assert not verify_token("wrong_value", hashed, secret)


def test_hash_is_deterministic():
    secret = "test-secret"
    value = "dm_test123"
    assert hash_token(value, secret) == hash_token(value, secret)


def test_different_secrets_produce_different_hashes():
    value = "dm_test123"
    h1 = hash_token(value, "secret1")
    h2 = hash_token(value, "secret2")
    assert h1 != h2
