from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.user import UserCreate, UserRead
from app.services import user_service

router = APIRouter(prefix="/api/v1/users", tags=["Kullanıcılar"])

AdminOnly = Annotated[User, Depends(require_roles(UserRole.ADMIN))]


@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(data: UserCreate, db: Annotated[Session, Depends(get_db)], _: AdminOnly):
    """Yeni kullanıcı ekler. Sadece ADMIN."""
    if user_service.get_user_by_email(db, data.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu e-posta adresiyle kayıtlı bir kullanıcı zaten var.",
        )
    return user_service.create_user(db, data)


@router.get("", response_model=list[UserRead])
def list_users(db: Annotated[Session, Depends(get_db)], _: AdminOnly):
    """Tüm kullanıcıları listeler. Sadece ADMIN."""
    return user_service.list_users(db)
