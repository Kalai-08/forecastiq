from fastapi import Request
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog, AuditEvent

def log_event(
        db: Session, 
        event : AuditEvent, 
        request:Request | None = None,
        *,
        user_id : int | None = None,
        shop_id : int | None = None,
        email: str | None = None,
        success: bool = True,
        detail: str | None =None
) -> None:
    if email is not None:
        email = email.strip().lower()

    ip = request.client.host if request and request.client else None

    log = AuditLog(
        event= event.value,
        user_id = user_id,
        shop_id = shop_id,
        email=email,
        ip=ip,
        success=success,
        detail=detail[:200] if detail else None
    )

    db.add(log)
    db.commit()