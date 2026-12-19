from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.core.ratelimit import login_lock_seconds
from app.models import User
from app.models.audit_log import AuditEvent
from app.core.audit_log import log_event
from app.schemas import LoginRequest, TokenOut, UserCreate, UserOut

_DUMMY_HASH = hash_password("dummy_password_for_timing")

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, request: Request, db: Session = Depends(get_db)):
    duplicate = HTTPException(status.HTTP_409_CONFLICT, detail="This email is already registered")

    if db.scalar(select(User).where(User.email == payload.email)):
        log_event(
            db=db,
            event=AuditEvent.register,
            request=request,
            email=payload.email,
            success=False,
            detail="Email is already registered"
        )
        raise duplicate

    user = User(email=payload.email, password_hash=hash_password(payload.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        log_event(
            db=db,
            event=AuditEvent.register,
            request=request,
            email=payload.email,
            success=False,
            detail="Email is already registered (race)"
        )
        raise duplicate
    
    log_event(
        db=db,
        event=AuditEvent.register,
        request=request,
        user_id=user.id,
        email=payload.email,
        detail="Successfully registered"
    )
    db.refresh(user)
    return user

@router.post("/login", response_model=TokenOut)
def login(payload: LoginRequest, request : Request, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email))
    stored_hash = user.password_hash if user else _DUMMY_HASH

    seconds = login_lock_seconds(db, email=payload.email, ip=request.client.host if request.client else None)
    if seconds > 0:
        log_event(
            db=db,
            event=AuditEvent.login_blocked,
            request=request,
            email=payload.email,
            success=False,
            detail="Too many failed attempts"
        )

        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed attempts. Try again later.",
            headers={"Retry-After": str(seconds)},
        )
    
    password_ok = verify_password(payload.password, stored_hash)

    if user is None or not password_ok or not user.is_active:
        log_event(
            db,
            event=AuditEvent.login,
            request=request,
            user_id = user.id if user else None,
            email=payload.email,
            success=False,
            detail="login failed"
        )
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    log_event(
        db,
        event=AuditEvent.login,
        request=request,
        user_id=user.id,
        email=payload.email,
        detail="login successful"
    )
    return TokenOut(access_token=create_access_token(user.id))

@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user
