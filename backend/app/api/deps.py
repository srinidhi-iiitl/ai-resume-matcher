from typing import Optional
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import AuthenticationError
from app.core.security import decode_access_token
from app.db.models import RevokedToken, User
from app.db.session import get_db

_bearer = HTTPBearer(auto_error=False)


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Return authenticated User when a valid, non-revoked Bearer token is sent, else None."""
    if not credentials or credentials.scheme.lower() != "bearer":
        return None
    payload = decode_access_token(credentials.credentials)
    if not payload or "sub" not in payload:
        return None

    jti = payload.get("jti")
    if jti and db.query(RevokedToken.jti).filter(RevokedToken.jti == jti).first() is not None:
        return None

    user = db.query(User).filter(User.id == payload["sub"]).first()
    if user is None:
        return None

    # Invalidate tokens issued prior to a password change
    token_ver = int(payload.get("tv", 0))
    if token_ver != int(getattr(user, "token_version", 0)):
        return None

    return user


def get_current_user(
    user: Optional[User] = Depends(get_optional_user),
) -> User:
    if user is None:
        raise AuthenticationError("Authentication required. Please sign in to access this resource.")
    return user
