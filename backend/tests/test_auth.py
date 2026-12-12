from datetime import datetime, timedelta, timezone

import jwt
import pytest
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.core.database import get_db
from app.core.security import verify_password
from app.main import app
from app.models import User

CREDENTIALS = {"email": "owner@example.com", "password": "strongpass123"}

def register(client, **changes):
    return client.post("/auth/register", json=CREDENTIALS | changes)

def login(client, **changes):
    return client.post("/auth/login", json=CREDENTIALS | changes)

def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}

def test_register_returns_201_without_password(client):
    response = register(client)

    assert response.status_code == 201
    assert response.json() == {"id": 1, "email": "owner@example.com", "is_active": True}

def test_duplicate_email_returns_409_ignoring_case(client):
    register(client)
    assert register(client, email="  OWNER@Example.com ").status_code == 409

def test_weak_password_or_invalid_email_returns_422(client):
    assert register(client, password="short").status_code == 422
    assert register(client, email="not-an-email").status_code == 422

def test_login_then_me(client):
    register(client)
    response = login(client, email="OWNER@example.com")
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"

    me = client.get("/auth/me", headers=bearer(response.json()["access_token"]))
    assert me.status_code == 200
    assert me.json()["email"] == "owner@example.com"

def test_wrong_password_or_unknown_email_returns_401(client):
    register(client)
    wrong_password = login(client, password="wrongpass123")
    unknown_email = login(client, email="nobody@example.com")

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()

def test_me_without_a_valid_token_returns_401(client):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers=bearer("not.a.token")).status_code == 401

def test_inactive_user_is_rejected(client):
    register(client)
    token = login(client).json()["access_token"]

    db = next(app.dependency_overrides[get_db]())
    db.get(User, 1).is_active = False
    db.commit()
    db.close()

    assert login(client).status_code == 401
    assert client.get("/auth/me", headers=bearer(token)).status_code == 401

def test_stored_password_is_an_argon2_hash(client):
    register(client)

    db = next(app.dependency_overrides[get_db]())
    stored = db.get(User, 1).password_hash
    db.close()

    assert stored.startswith("$argon2id$")
    assert CREDENTIALS["password"] not in stored

@pytest.mark.parametrize(
    "body",
    [
        {"email": "owner@example.com", "password": "Sh0rtPw"},  # too short
        {"password": "Sh0rtPw"},  
    ],
)
def test_validation_error_never_repeats_the_password(client, body):
    response = client.post("/auth/register", json=body)

    assert response.status_code == 422
    assert "Sh0rtPw" not in response.text

def test_tampered_token_is_rejected_by_me(client):
    register(client)
    header, payload, signature = login(client).json()["access_token"].split(".")
    changed = ("A" if signature[0] != "A" else "B") + signature[1:]

    response = client.get("/auth/me", headers=bearer(f"{header}.{payload}.{changed}"))

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"

def test_expired_token_is_rejected_by_me(client):
    register(client)
    past = datetime.now(timezone.utc) - timedelta(minutes=1)
    # correct key and an existing user, so expiry is the only reason to refuse it
    token = jwt.encode({"sub": "1", "iat": past, "exp": past}, settings.SECRET_KEY, algorithm="HS256")

    response = client.get("/auth/me", headers=bearer(token))

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"

def test_unknown_email_still_verifies_a_password_hash(client, monkeypatch):
    checked_hashes = []

    def spy(password: str, password_hash: str) -> bool:
        checked_hashes.append(password_hash)
        return verify_password(password, password_hash)

    monkeypatch.setattr("app.routes.auth.verify_password", spy)

    assert login(client, email="nobody@example.com").status_code == 401
    assert len(checked_hashes) == 1
    assert checked_hashes[0].startswith("$argon2id$")

@pytest.mark.parametrize(
    "changes",
    [
        {"SECRET_KEY": "a" * 32},
        {"SECRET_KEY": "change-me" * 4},
        {"SECRET_KEY": "too-short"},
        {"JWT_ALGORITHM": "none"},
    ],
)
def test_unsafe_settings_are_rejected(changes):
    values = {"SECRET_KEY": settings.SECRET_KEY} | changes

    with pytest.raises(ValidationError):
        Settings(_env_file=None, **values)
