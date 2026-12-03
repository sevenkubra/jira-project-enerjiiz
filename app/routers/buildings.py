from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_roles
from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.building import BuildingCreate, BuildingRead, BuildingUpdate
from app.services.building_service import (
    create_building,
    delete_building,
    get_building_by_id,
    list_buildings,
    update_building,
)

router = APIRouter(prefix="/buildings", tags=["Buildings"])

EditorOrAdmin = Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.ENGINEER))]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("", response_model=BuildingRead, status_code=status.HTTP_201_CREATED)
def create_building_endpoint(
    data: BuildingCreate,
    db: Annotated[Session, Depends(get_db)],
    _: EditorOrAdmin,
):
    try:
        return create_building(db, data)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bina verisi veritabanı kısıtlarına uymuyor.",
        ) from exc


@router.get("", response_model=list[BuildingRead])
def list_buildings_endpoint(
    db: Annotated[Session, Depends(get_db)],
    _: CurrentUser,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
):
     return list_buildings(db, skip=skip, limit=limit)
    


@router.get("/{building_id}", response_model=BuildingRead)
def get_building_endpoint(
    building_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: CurrentUser,
):
    building = get_building_by_id(db, building_id)
    if not building:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bina bulunamadı.")
    return building


@router.put("/{building_id}", response_model=BuildingRead)
@router.patch("/{building_id}", response_model=BuildingRead)
def update_building_endpoint(
    building_id: int,
    data: BuildingUpdate,
    db: Annotated[Session, Depends(get_db)],
    _: EditorOrAdmin,
):
    building = get_building_by_id(db, building_id)
    if not building:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bina bulunamadı.")
    try:
        return update_building(db, building, data)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Güncellenen bina verisi veritabanı kısıtlarına uymuyor.",
        ) from exc


@router.delete("/{building_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_building_endpoint(
    building_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: EditorOrAdmin,
):
    building = get_building_by_id(db, building_id)
    if not building:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bina bulunamadı.")
    try:
        delete_building(db, building)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu binaya bağlı sayaç/fatura kayıtları olduğu için silinemedi.",
        ) from exc
    return None