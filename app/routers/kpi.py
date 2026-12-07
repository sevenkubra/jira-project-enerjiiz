from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.kpi import BuildingKpiItem, KpiOverviewResponse, ResourceKpiItem
from app.services import kpi_service

router = APIRouter(prefix="/api/v1/kpi", tags=["KPIs"])


@router.get("/overview", response_model=KpiOverviewResponse)
def kpi_overview(
    billing_period: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return kpi_service.get_kpi_overview(db=db, billing_period=billing_period)


@router.get("/by-building", response_model=list[BuildingKpiItem])
def kpis_by_building(
    billing_period: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return kpi_service.get_kpis_by_building(db=db, billing_period=billing_period)


@router.get("/by-resource", response_model=list[ResourceKpiItem])
def kpis_by_resource(
    billing_period: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return kpi_service.get_kpis_by_resource(db=db, billing_period=billing_period)

@router.get("/by-period")
def kpis_by_period(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return kpi_service.get_kpis_by_period(db=db)
