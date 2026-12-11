from app.core.database import get_db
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
