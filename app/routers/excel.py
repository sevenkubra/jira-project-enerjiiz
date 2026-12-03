from typing import Annotated
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from app.core.deps import require_roles
from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.excel import ExcelUploadSummary
from app.services import excel_service as es

router = APIRouter(prefix="/excel", tags=["Excel"])

EditorOrAdmin = Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.ENGINEER))]


@router.post("/invoices/upload", response_model=ExcelUploadSummary, status_code=status.HTTP_200_OK)
async def upload_invoices_excel(
    file: Annotated[UploadFile, File(...)],
    db: Annotated[Session, Depends(get_db)],
    current_user: EditorOrAdmin,
):
    filename = (file.filename or "").lower()
    if not filename.endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Yalnızca .xlsx formatında Excel dosyaları kabul edilir.",
        )

    content = await file.read()
    try:
        return es.process_invoices_excel(
            db=db,
            file_bytes=content,
            uploaded_by=current_user.user_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
