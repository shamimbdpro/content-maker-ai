from datetime import datetime

from fastapi import Cookie, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session, joinedload

from app.security.auth import decode_access_token
from app.core.database import get_db
from app.domain.models import User
from app.domain.roles import SYSTEM_ADMIN_ROLE_ID


def is_system_admin(user: User) -> bool:
    return user.user_role_id == SYSTEM_ADMIN_ROLE_ID


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    access_token: str | None = Cookie(default=None),
) -> User:
    token = access_token or request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    user_id = decode_access_token(token)
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    user = (
        db.query(User)
        .options(joinedload(User.subscription), joinedload(User.role))
        .filter(User.id == user_id, User.is_active.is_(True))
        .first()
    )
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def get_admin_user(user: User = Depends(get_current_user)) -> User:
    if not is_system_admin(user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return user


def get_optional_user(
    request: Request,
    db: Session = Depends(get_db),
    access_token: str | None = Cookie(default=None),
) -> User | None:
    token = access_token or request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    if not token:
        return None
    user_id = decode_access_token(token)
    if not user_id:
        return None
    return (
        db.query(User)
        .options(joinedload(User.subscription), joinedload(User.role))
        .filter(User.id == user_id, User.is_active.is_(True))
        .first()
    )


def set_auth_cookie(response, token: str) -> None:
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        max_age=60 * 60 * 24 * 7,
        samesite="lax",
    )


def clear_auth_cookie(response) -> None:
    response.delete_cookie("access_token")


def utcnow() -> datetime:
    return datetime.utcnow()
