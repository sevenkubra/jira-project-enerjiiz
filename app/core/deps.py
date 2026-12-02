"""JWT ile giriş yapan kullanıcıyı bulan ve rol kontrolü yapan dependency'ler.

Kullanım (skills/backend-mssql.md rol kuralları):
    Sadece ADMIN:            Depends(require_roles(UserRole.ADMIN))
    ENGINEER ve ADMIN:       Depends(require_roles(UserRole.ENGINEER, UserRole.ADMIN))
    Tüm roller (giriş şart): Depends(get_current_user)
"""

from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database import get_db
from app.models.user import User, UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Oturum geçersiz veya süresi dolmuş. Lütfen tekrar giriş yapın.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise credentials_error

    user = db.get(User, user_id)
    if user is None:
        raise credentials_error
    return user


def require_roles(*allowed_roles: UserRole):
    """Sadece verilen rollerdeki kullanıcıların geçmesine izin veren dependency üretir."""

    def role_checker(current_user: Annotated[User, Depends(get_current_user)]) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bu işlem için yetkiniz yok.",
            )
        return current_user

    return role_checker
