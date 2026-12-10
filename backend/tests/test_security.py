from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import settings
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password

def test_password_is_hashed_and_verified():
    password_hash = hash_password("strongpass123")

    assert password_hash != "strongpass123"
    assert verify_password("strongpass123", password_hash) is True
    assert verify_password("wrongpass", password_hash) is False

def test_invalid_hash_is_rejected():
    assert verify_password("strongpass123", "not-a-hash") is False

def test_token_returns_the_same_user_id():
    assert decode_access_token(create_access_token(42)) == 42

def test_malformed_token_is_rejected():
    assert decode_access_token("not.a.token") is None

def test_expired_token_is_rejected():
    past = datetime.now(timezone.utc) - timedelta(hours=1)
    token = jwt.encode(
        {"sub": "42", "iat": past, "exp": past}, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )
    assert decode_access_token(token) is None

def test_token_signed_with_another_key_is_rejected():
    later = datetime.now(timezone.utc) + timedelta(minutes=5)
    token = jwt.encode(
        {"sub": "42", "iat": datetime.now(timezone.utc), "exp": later},
        "another-secret-key-that-is-long-enough-0123456789",
        algorithm=settings.JWT_ALGORITHM,
    )
    assert decode_access_token(token) is None
