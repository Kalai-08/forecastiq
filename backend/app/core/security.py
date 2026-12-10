from datetime import datetime, timezone, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError

from app.core.config import settings

_ph = PasswordHasher()

def hash_password(password : str) -> str:
    return _ph.hash(password)

def verify_password(password : str, password_hash : str) -> bool:
    try:
        return _ph.verify(password_hash, password)
    except(VerificationError, InvalidHashError):
        return False

def create_access_token(user_id : int) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub" : str(user_id),
        "iat" : now,
        "exp" : now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    }

    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

def decode_access_token(token : str) -> int | None:
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={
                "require" : ["sub", "iat", "exp"]
            }
        )
        return int(payload.get("sub"))
    except(jwt.PyJWTError, ValueError):
        return None