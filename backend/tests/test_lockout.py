from datetime import timedelta

from app.models.audit_log import AuditLog, AuditEvent
from app.core.ratelimit import utc_now
from app.core.config import settings
from test_audit import get_logs 

CREDENTIALS = {"email":"test@example.com", "password":"strongpass123"}

def test_too_many_failed_attempts_return_429(client):
    assert client.post("/auth/register", json=CREDENTIALS).status_code == 201

    for _ in range(5):
        response = client.post("/auth/login", json={**CREDENTIALS, "password":"wrongpass123"})
        assert response.status_code == 401

    response = client.post("/auth/login", json=CREDENTIALS)
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0

def test_boundary_login_return_200(client):
    assert client.post("/auth/register", json=CREDENTIALS).status_code == 201 

    for _ in range(4):
        response = client.post("/auth/login", json={**CREDENTIALS, "password":"wrongpass123"})
        assert response.status_code == 401 

    response = client.post("/auth/login", json=CREDENTIALS)
    assert response.status_code == 200

def test_too_many_failed_attempts_for_each_email(client):
    assert client.post("/auth/register", json=CREDENTIALS).status_code == 201  
    other = {**CREDENTIALS, "email":"test2@example.com"}
    assert client.post("/auth/register", json=other).status_code == 201 

    for _ in range(5):
        response = client.post("/auth/login", json={**CREDENTIALS, "password":"wrongpass123"})
        assert response.status_code == 401 

    assert client.post("/auth/login", json=CREDENTIALS).status_code == 429
    assert client.post("/auth/login", json=other).status_code == 200

def test_unknown_email_is_locked_too(client):
    ghost = {"email": "ghost@example.com", "password": "strongpass123"}

    for _ in range(5):
        response = client.post("/auth/login", json=ghost)
        assert response.status_code == 401

    response = client.post("/auth/login", json=ghost)
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0

def test_failure_outside_window(client,audit_db):
    assert client.post("/auth/register", json=CREDENTIALS).status_code == 201  

    for _ in range(5):
        audit_db.add(AuditLog(
            event=AuditEvent.login.value,
            email=CREDENTIALS["email"],
            ip="testclient",
            success=False,
            created_at= utc_now() - timedelta(minutes=20)
        ))

    audit_db.commit()
    assert client.post("/auth/login", json=CREDENTIALS).status_code == 200

def test_ip_check(client, monkeypatch):
    monkeypatch.setattr(settings, "LOGIN_IP_LIMIT_FOR_FAILURE_ATTEMPTS", 3)

    assert client.post("/auth/login", json={**CREDENTIALS, "email":"a@example.com"}).status_code == 401
    assert client.post("/auth/login", json={**CREDENTIALS, "email":"b@example.com"}).status_code == 401
    assert client.post("/auth/login", json={**CREDENTIALS, "email":"c@example.com"}).status_code == 401

    assert client.post("/auth/register", json=CREDENTIALS).status_code == 201  
    assert client.post("/auth/login", json=CREDENTIALS).status_code == 429

def test_login_lock_is_not_unlimited(client, audit_db):
    ghost = {"email": "ghost@example.com", "password": "strongpass123"}
     
    for _ in range(5):
        response = client.post("/auth/login", json=ghost)
        assert response.status_code == 401

    for _ in range(2):
        response = client.post("/auth/login", json=ghost)
        assert response.status_code == 429

    assert len(get_logs(audit_db, AuditEvent.login_blocked.value)) == 2
    assert len(get_logs(audit_db, AuditEvent.login.value)) == 5
