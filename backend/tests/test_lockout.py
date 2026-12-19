from datetime import timedelta

import pytest

from app.models import User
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

def test_blocked_attempts_do_not_extend_the_lock(client, audit_db):
    assert client.post("/auth/register", json=CREDENTIALS).status_code == 201

    # The real failures are outside the window, so they no longer count.
    for _ in range(5):
        audit_db.add(AuditLog(
            event=AuditEvent.login.value,
            email=CREDENTIALS["email"],
            ip="testclient",
            success=False,
            created_at=utc_now() - timedelta(minutes=20)
        ))
    # Recent login_blocked rows must not count as failures, or the lock could never expire.
    for _ in range(6):
        audit_db.add(AuditLog(
            event=AuditEvent.login_blocked.value,
            email=CREDENTIALS["email"],
            ip="testclient",
            success=False
        ))
    audit_db.commit()

    assert client.post("/auth/login", json=CREDENTIALS).status_code == 200

def test_inactive_user_gets_the_same_401(client, audit_db):
    assert client.post("/auth/register", json=CREDENTIALS).status_code == 201
    user = audit_db.query(User).filter_by(email=CREDENTIALS["email"]).one()
    user.is_active = False
    audit_db.commit()

    inactive = client.post("/auth/login", json=CREDENTIALS)  # correct password
    unknown = client.post("/auth/login", json={"email": "ghost@example.com", "password": "strongpass123"})

    assert inactive.status_code == 401
    assert inactive.json() == unknown.json()
    assert inactive.headers["WWW-Authenticate"] == unknown.headers["WWW-Authenticate"]

def test_retry_after_is_within_the_window(client):
    assert client.post("/auth/register", json=CREDENTIALS).status_code == 201
    for _ in range(5):
        assert client.post("/auth/login", json={**CREDENTIALS, "password": "wrongpass123"}).status_code == 401

    response = client.post("/auth/login", json=CREDENTIALS)

    assert response.status_code == 429
    window_seconds = settings.LOGIN_WINDOW_FOR_LOGIN_RETRY_MINUTES * 60
    assert 1 <= int(response.headers["Retry-After"]) <= window_seconds

@pytest.mark.parametrize("minutes_ago, expected_status", [(14, 429), (16, 200)])
def test_lock_expires_only_after_the_window(client, audit_db, minutes_ago, expected_status):
    assert client.post("/auth/register", json=CREDENTIALS).status_code == 201
    for _ in range(5):
        audit_db.add(AuditLog(
            event=AuditEvent.login.value,
            email=CREDENTIALS["email"],
            ip="testclient",
            success=False,
            created_at=utc_now() - timedelta(minutes=minutes_ago)
        ))
    audit_db.commit()

    assert client.post("/auth/login", json=CREDENTIALS).status_code == expected_status

