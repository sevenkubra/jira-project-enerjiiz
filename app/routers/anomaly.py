from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.routers.auth import get_current_user
from app.schemas.anomaly import AnomalyCloseRequest, AnomalyResponse
from app.services import anomaly_service

router = APIRouter(prefix="/anomalies", tags=["Anomalies"])


def _require_anomaly_role(current_user: User = Depends(get_current_user)) -> User:
    role_value = getattr(current_user.role, "value", str(current_user.role)).upper()
    if role_value not in {"ADMIN", "ENGINEER"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bu işlem için ENGINEER veya ADMIN yetkisi gereklidir.",
        )
    return current_user


@router.get("", response_model=list[AnomalyResponse])
def get_anomalies(
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(_require_anomaly_role),
):
    return anomaly_service.list_anomalies(db=db, status=status_filter)


@router.post("/{anomaly_id}/close", response_model=AnomalyResponse)
def close_anomaly_endpoint(
    anomaly_id: int,
    payload: AnomalyCloseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(_require_anomaly_role),
):
    try:
        return anomaly_service.close_anomaly(
            db=db,
            anomaly_id=anomaly_id,
            payload=payload,
            closed_by=current_user.user_id,
        )
    except ValueError as exc:
        detail = str(exc)
        code = (
            status.HTTP_404_NOT_FOUND
            if "not found" in detail.lower()
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(status_code=code, detail=detail)