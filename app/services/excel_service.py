from fastapi import HTTPException, status
from sqlalchemy.orm import Session


def import_buildings_from_excel(db: Session, file_bytes: bytes):
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Excel içe aktarma servisi henüz tamamlanmadı.",
    )


def export_buildings_to_excel(db: Session):
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Excel dışa aktarma servisi henüz tamamlanmadı.",
    )