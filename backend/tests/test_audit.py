from sqlalchemy import select

from app.models.audit_log import AuditLog

CREDENTIALS = {"email": "test@example.com", "password": "strongpass123"}


def register(client, creds=CREDENTIALS):
    return client.post("/auth/register", json=creds)


def login(client, creds=CREDENTIALS):
    return client.post("/auth/login", json=creds)


def get_logs(audit_db, event=None):
    # Drop cached objects so we always read fresh rows written by the API.
    audit_db.expire_all()
    stmt = select(AuditLog).order_by(AuditLog.id)
    if event:
        stmt = stmt.where(AuditLog.event == event)
    return audit_db.scalars(stmt).all()


def test_register_audit(client, audit_db):
    res = register(client)
    assert res.status_code == 201

    logs = get_logs(audit_db, "register")
    assert len(logs) == 1
    assert logs[0].user_id == res.json()["id"]
    assert logs[0].success is True
    assert logs[0].email == "test@example.com"


def test_failed_login_wrong_password(client, audit_db):
    register(client)
    res = login(client, {**CREDENTIALS, "password": "wrongpass999"})

    assert res.status_code == 401
    assert res.json()["detail"] == "Incorrect email or password"

    logs = get_logs(audit_db, "login")
    assert len(logs) == 1
    assert logs[0].success is False
    assert logs[0].email == "test@example.com"
    assert logs[0].user_id is not None


def test_failed_login_unknown_email(client, audit_db):
    res = login(client, {"email": "nobody@example.com", "password": "whatever123"})

    # Same status and message as the wrong-password case (no user enumeration).
    assert res.status_code == 401
    assert res.json()["detail"] == "Incorrect email or password"

    logs = get_logs(audit_db, "login")
    assert len(logs) == 1
    assert logs[0].success is False
    assert logs[0].user_id is None
    assert logs[0].email == "nobody@example.com"


def test_successful_login_audit(client, audit_db):
    reg = register(client)
    res = login(client)
    assert res.status_code == 200

    logs = get_logs(audit_db, "login")
    assert len(logs) == 1
    assert logs[0].success is True
    assert logs[0].user_id == reg.json()["id"]


def test_shop_created_audit(client, audit_db):
    register(client)
    token = login(client).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.post("/shops", json={"name": "My Shop"}, headers=headers)
    assert res.status_code == 201

    logs = get_logs(audit_db, "shop_created")
    assert len(logs) == 1
    assert logs[0].success is True
    assert logs[0].shop_id == res.json()["id"]


def test_no_password_in_any_audit_row(client, audit_db):
    password = CREDENTIALS["password"]
    wrong = "wrongpass999"

    register(client)
    register(client)  # duplicate -> failed register row
    login(client)  # success
    login(client, {**CREDENTIALS, "password": wrong})  # failure
    token = login(client).json()["access_token"]
    client.post(
        "/shops",
        json={"name": "My Shop"},
        headers={"Authorization": f"Bearer {token}"},
    )

    logs = get_logs(audit_db)
    assert len(logs) >= 5

    for log in logs:
        for col in AuditLog.__table__.columns:
            value = getattr(log, col.name)
            if isinstance(value, str):
                assert password not in value, f"password leaked in {col.name}"
                assert wrong not in value, f"password leaked in {col.name}"


def test_email_is_normalized_in_audit(client, audit_db):
    register(client)
    res = login(client, {"email": "  TEST@Example.COM ", "password": "wrongpass999"})
    assert res.status_code == 401

    logs = get_logs(audit_db, "login")
    assert len(logs) == 1
    assert logs[0].success is False
    assert logs[0].email == "test@example.com"
