import math
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.audit_log import AuditEvent, AuditLog


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _failure_filters(email: str | None, ip: str | None) -> list:
    if email is None and ip is None:
        raise ValueError("Provide email or ip")

    cutoff = utc_now() - timedelta(minutes=settings.LOGIN_WINDOW_FOR_LOGIN_RETRY_MINUTES)
    filters = [
        AuditLog.event == AuditEvent.login.value,
        AuditLog.success.is_(False),
        AuditLog.created_at >= cutoff,
    ]
    if email is not None:
        filters.append(AuditLog.email == email.strip().lower())
    if ip is not None:
        filters.append(AuditLog.ip == ip)
    return filters


def count_recent_failures(db: Session, *, email: str | None = None, ip: str | None = None) -> int:
    stmt = select(func.count()).select_from(AuditLog).where(*_failure_filters(email, ip))
    return db.scalar(stmt) or 0


def _seconds_until_unlocked(db: Session, limit: int, *, email: str | None = None, ip: str | None = None) -> int:
    if count_recent_failures(db, email=email, ip=ip) < limit:
        return 0

    # The limit-th newest failure is the one that must age out of the window to unlock.
    blocking = db.scalar(
        select(AuditLog.created_at)
        .where(*_failure_filters(email, ip))
        .order_by(AuditLog.created_at.desc())
        .offset(limit - 1)
        .limit(1)
    )
    if blocking is None:
        return 0
    if blocking.tzinfo is None:  # SQLite returns naive datetimes (stored as UTC)
        blocking = blocking.replace(tzinfo=timezone.utc)

    unlock_at = blocking + timedelta(minutes=settings.LOGIN_WINDOW_FOR_LOGIN_RETRY_MINUTES)
    return max(1, math.ceil((unlock_at - utc_now()).total_seconds()))


def login_lock_seconds(db: Session, email: str | None, ip: str | None) -> int:
    email_wait = _seconds_until_unlocked(
        db, settings.LOGIN_EMAIL_LIMIT_FOR_FAILURE_ATTEMPTS, email=email
    ) if email else 0
    ip_wait = _seconds_until_unlocked(
        db, settings.LOGIN_IP_LIMIT_FOR_FAILURE_ATTEMPTS, ip=ip
    ) if ip else 0
    return max(email_wait, ip_wait)
