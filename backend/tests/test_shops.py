from contextlib import contextmanager

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.main import app
from app.models import Shop
from app.models.audit_log import AuditLog

CREDENTIALS = {"email": "owner@example.com", "password": "strongpass123"}

def auth_headers(client):
    client.post("/auth/register", json=CREDENTIALS)
    token = client.post("/auth/login", json=CREDENTIALS).json()["access_token"]
    return { "Authorization": f"Bearer {token}"}

def test_create_shop(client):
    response = client.post("/shops", json={"name": "Shop1"}, headers=auth_headers(client))

    assert response.status_code == 201
    assert response.json() == {"id":1, "name":"Shop1"}

def test_second_shop_returns_409(client):
    headers = auth_headers(client)
    client.post("/shops", json={"name": "Shop2"}, headers=headers)

    response = client.post("/shops", json={"name" : "Shop2"}, headers=headers)
    assert response.status_code == 409

def test_race_past_the_precheck_returns_409_without_orphan_shop(client, monkeypatch):
    headers = auth_headers(client)
    client.post("/shops", json={"name": "First"}, headers=headers)
    # make the pre-check miss, as it would if two requests arrived together
    with monkeypatch.context() as patch:
        patch.setattr(Session, "scalar", lambda *args, **kwargs: None)
        response = client.post("/shops", json={"name": "Second"}, headers=headers)

    assert response.status_code == 409
    with contextmanager(app.dependency_overrides[get_db])() as db:
        assert db.scalars(select(Shop.name)).all() == ["First"]

def test_without_token_returns_401(client):
    assert client.post("/shops", json={"name" : "Shop1"}).status_code == 401

def test_shop_without_name_returns_422(client):
    headers = auth_headers(client)

    assert client.post("/shops", json={"name":""}, headers=headers).status_code == 422
    assert client.post("/shops", json={"name":"   "}, headers=headers).status_code == 422

def test_race_returns_409_on_postgres(pg_client, monkeypatch):
    # SQLite does not enforce foreign keys, so only PostgreSQL catches a stale shop_id in the audit row
    headers = auth_headers(pg_client)
    assert pg_client.post("/shops", json={"name": "First"}, headers=headers).status_code == 201

    with monkeypatch.context() as patch:
        patch.setattr(Session, "scalar", lambda *args, **kwargs: None)
        response = pg_client.post("/shops", json={"name": "Second"}, headers=headers)

    assert response.status_code == 409
    with contextmanager(app.dependency_overrides[get_db])() as db:
        assert db.scalars(select(Shop.name)).all() == ["First"]
        failed = db.scalars(
            select(AuditLog).where(AuditLog.event == "shop_created", AuditLog.success.is_(False))
        ).all()
        assert len(failed) == 1
        assert failed[0].shop_id is None
