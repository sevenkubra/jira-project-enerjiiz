from typing import Annotated

<<<<<<< HEAD
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
=======
from fastapi import APIRouter, Depends, HTTPException, status
>>>>>>> 30eb0d17d2b1b6ddb8395bffb6feb50fcf25c5d8
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User, UserRole
from app.routers.role_check import require_roles
from app.schemas.invoice import InvoiceCreate, InvoiceRead
from app.services import invoice_service

router = APIRouter(prefix="/api/v1/invoices", tags=["Faturalar"])

AdminUser = Annotated[User, Depends(require_roles(UserRole.ADMIN))]


@router.post(
    "/manual",
    response_model=InvoiceRead,
    status_code=status.HTTP_201_CREATED,
)
def create_manual_invoice(
    data: InvoiceCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: AdminUser,
):
    """Manuel form üzerinden yeni fatura kaydı oluşturur."""
    try:
        return invoice_service.create_manual_invoice(
            db=db,
            data=data,
            uploaded_by=current_user.user_id,
        )
    except ValueError as exc:
        if str(exc) == "METER_NOT_FOUND":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Belirtilen sayaç bulunamadı.",
            ) from exc
        if str(exc) == "DUPLICATE_INVOICE":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Bu sayaç ve dönem (YYYY-MM) için zaten fatura kaydı bulunuyor.",
            ) from exc
        raise
<<<<<<< HEAD
@router.post("/upload")
async def upload_invoices(
    db: Annotated[Session, Depends(get_db)],
    current_user: AdminUser,
    file: UploadFile = File(...),
):
    """Excel veya CSV dosyası üzerinden toplu fatura yükler."""
    return invoice_service.upload_invoices_file(db=db, file=file)
=======
>>>>>>> 30eb0d17d2b1b6ddb8395bffb6feb50fcf25c5d8
