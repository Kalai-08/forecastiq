import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Membership, Role, Shop, User, AuditLog, AuditEvent

def make_user(email: str = "owner@example.com") -> User:
    return User(email=email, password_hash="dummy-hash")

def test_create_user_shop_membership(db_session):
    user = make_user()
    shop = Shop(name="Test Shop")
    db_session.add_all([user, shop])
    db_session.flush()  # sends the INSERTs so that user.id and shop.id exist

    membership = Membership(user_id=user.id, shop_id=shop.id, role=Role.owner)
    db_session.add(membership)
    db_session.commit()

    assert membership.id is not None
    assert membership.role is Role.owner
    # these two values come from the database-side defaults
    assert user.is_active is True
    assert user.is_platform_admin is False

def test_duplicate_email_fails(db_session):
    db_session.add(make_user())
    db_session.commit()

    db_session.add(make_user())
    with pytest.raises(IntegrityError, match="users.email"):
        db_session.commit()

def test_duplicate_membership_fails(db_session):
    user = make_user()
    shop = Shop(name="Test Shop")
    other_shop = Shop(name="Other Shop")
    db_session.add_all([user, shop, other_shop])
    db_session.flush()
    db_session.add(Membership(user_id=user.id, shop_id=shop.id, role=Role.owner))
    db_session.commit()

    # a different shop must still be rejected: one shop per user
    db_session.add(Membership(user_id=user.id, shop_id=other_shop.id, role=Role.viewer))
    with pytest.raises(IntegrityError, match="memberships.user_id"):
        db_session.commit()

def test_email_is_trimmed_and_lowercase():
    user = User(email=" Test@Example.Com ", password_hash="x")
    assert user.email == "test@example.com"

def test_email_is_unique_ignoring_case(db_session):
    db_session.add(User(email="A@x.com", password_hash="x"))
    db_session.commit()

    db_session.add(User(email="a@x.com", password_hash="x"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

def test_audit_log_with_out_user_id_and_shop_id(db_session):
    auditlog = AuditLog(
        event = AuditEvent.login_blocked.value, 
        email = "ghost@example.com", 
        ip="1.2.3.4", 
        success=False
    )

    db_session.add(auditlog)
    db_session.commit()

    assert auditlog.id is not None
    assert auditlog.user_id is None
    assert auditlog.shop_id is None
    assert auditlog.created_at is not None
    assert auditlog.success is False
    assert auditlog.detail is None