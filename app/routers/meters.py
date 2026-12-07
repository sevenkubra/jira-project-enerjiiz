from typing import Annotated
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.deps import get_current_user, require_roles
from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.meter import BulkMeterUploadResponse, MeterCreate, MeterRead, MeterUpdate
from app.services import building_service as bs
from app.services import meter_service as ms

router = APIRouter(prefix="/meters", tags=["Meters"])

EditorOrAdmin = Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.ENGINEER))]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("", response_model=MeterRead, status_code=status.HTTP_201_CREATED)
def create_meter(
    data: MeterCreate,
    db: Annotated[Session, Depends(get_db)],
    _: EditorOrAdmin,
):
    building = bs.get_building_by_id(db, data.building_id)
    if not building:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"building_id={data.building_id} ile kayıtlı bina bulunamadı.",
        )

    existing = ms.get_meter_by_subscriber_and_resource(
        db, data.subscriber_no, data.resource_type
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu abone/tesisat numarası ve kaynak tipi kombinasyonuyla kayıtlı sayaç zaten var.",
        )

    try:
        return ms.create_meter(db, data)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Sayaç kaydedilirken veritabanı kısıt ihlali oluştu.",
        ) from exc


@router.get("", response_model=list[MeterRead])
def list_meters(
    db: Annotated[Session, Depends(get_db)],
    _: CurrentUser,
    building_id: int | None = Query(default=None, gt=0),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
):
    return ms.list_meters(db, building_id=building_id, skip=skip, limit=limit)


@router.get("/{meter_id}", response_model=MeterRead)
def get_meter(
    meter_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: CurrentUser,
):
    meter = ms.get_meter_by_id(db, meter_id)
    if not meter:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sayaç bulunamadı.")
    return meter


@router.put("/{meter_id}", response_model=MeterRead)
@router.patch("/{meter_id}", response_model=MeterRead)
def update_meter(
    meter_id: int,
    data: MeterUpdate,
    db: Annotated[Session, Depends(get_db)],
    _: EditorOrAdmin,
):
    meter = ms.get_meter_by_id(db, meter_id)
    if not meter:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sayaç bulunamadı.")

    target_building_id = data.building_id if data.building_id is not None else meter.building_id
    if not bs.get_building_by_id(db, target_building_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"building_id={target_building_id} ile kayıtlı bina bulunamadı.",
        )

    target_sub_no = data.subscriber_no.strip() if data.subscriber_no is not None else meter.subscriber_no
    target_res = data.resource_type.value if data.resource_type is not None else meter.resource_type
    duplicate = ms.get_meter_by_subscriber_and_resource(db, target_sub_no, target_res)
    if duplicate and duplicate.meter_id != meter.meter_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu abone/tesisat numarası ve kaynak tipi kombinasyonu başka bir sayaçta kullanılıyor.",
        )

    try:
        return ms.update_meter(db, meter, data)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Sayaç güncellenirken veritabanı kısıt ihlali oluştu.",
        ) from exc


@router.delete("/{meter_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_meter(
    meter_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: EditorOrAdmin,
):
    meter = ms.get_meter_by_id(db, meter_id)
    if not meter:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sayaç bulunamadı.")
    try:
        ms.delete_meter(db, meter)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu sayaca bağlı fatura/anomali kayıtları olduğu için silinemedi.",
        ) from exc
    return None
@router.post(
    "/bulk-upload",
    response_model=BulkMeterUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def bulk_upload_meters(
    db: Annotated[Session, Depends(get_db)],
    _: EditorOrAdmin,
    file: UploadFile = File(...),
):
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lutfen gecerli bir .xlsx Excel dosyasi yukleyin.",
        )

    content = await file.read()
    try:
        return ms.bulk_create_meters_from_excel(db, content)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc