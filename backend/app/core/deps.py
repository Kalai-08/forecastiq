from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models import User, Membership
from app.models.membership import Role

# auto_error=False: a missing header reaches our code, so every failure returns the same 401
_bearer = HTTPBearer(auto_error=False)

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    user_id = decode_access_token(credentials.credentials) if credentials else None
    user = db.get(User, user_id) if user_id is not None else None

    if user is None or not user.is_active:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

def get_current_membership(db : Session = Depends(get_db), current_user : User = Depends(get_current_user)) -> Membership:
    membership = db.scalar(select(Membership).where(Membership.user_id == current_user.id))

    if not membership:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            detail="You don't belong to any shop...!"
        )

    return membership

def require_shop_roles(*roles: Role):
    if len(roles) == 0:
        raise ValueError("At least one role is required")

    def dependency(membership = Depends(get_current_membership)) -> Membership:
        if membership.role not in roles:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                detail= "Unauthorized role"
            )
        return membership
    return dependency