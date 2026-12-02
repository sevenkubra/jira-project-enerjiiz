"""3 rolün yetkilerini denemek için test endpoint'leri.

Gerçek endpoint'ler (fatura yükleme, anomali, dashboard) yazıldığında bu dosya silinebilir.
"""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.deps import get_current_user, require_roles
from app.models.user import User, UserRole

router = APIRouter(prefix="/api/v1/role-check", tags=["Rol Testi"])


@router.get("/admin")
def admin_only(user: Annotated[User, Depends(require_roles(UserRole.ADMIN))]):
    """Fatura/Excel yükleme ve bina ekleme yetkisi: sadece ADMIN."""
    return {"message": f"Merhaba {user.full_name}, ADMIN yetkiniz doğrulandı."}


@router.get("/engineer")
def engineer_and_admin(
    user: Annotated[User, Depends(require_roles(UserRole.ENGINEER, UserRole.ADMIN))],
):
    """Anomali inceleme ve kapatma yetkisi: ENGINEER ve ADMIN."""
    return {"message": f"Merhaba {user.full_name}, anomali inceleme yetkiniz var ({user.role})."}


@router.get("/dashboard")
def all_roles(user: Annotated[User, Depends(get_current_user)]):
    """Dashboard okuma yetkisi: tüm roller."""
    return {"message": f"Merhaba {user.full_name}, dashboard'u görüntüleyebilirsiniz ({user.role})."}
