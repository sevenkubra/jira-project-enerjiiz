from sqlalchemy import case, func
from sqlalchemy.orm import Session
from app.models.anomaly import Anomaly
from app.models.building import Building
from app.models.invoice import Invoice
from app.models.meter import Meter
from app.schemas.kpi import BuildingKpiItem, KpiOverviewResponse, ResourceKpiItem


def get_kpi_overview(db: Session, billing_period: str | None = None) -> KpiOverviewResponse:
    invoice_query = db.query(
        func.coalesce(func.sum(Invoice.consumption_amount), 0),
        func.coalesce(func.sum(Invoice.total_cost_tl), 0),
    )
    if billing_period:
        invoice_query = invoice_query.filter(Invoice.billing_period == billing_period)

    total_consumption, total_cost_tl = invoice_query.one()

    anomaly_query = db.query(
        func.coalesce(func.sum(Anomaly.saved_amount_tl), 0),
        func.coalesce(
            func.sum(case((func.upper(Anomaly.status) != "CLOSED", 1), else_=0)),
            0,
        ),
        func.coalesce(
            func.sum(case((func.upper(Anomaly.status) == "CLOSED", 1), else_=0)),
            0,
        ),
    )
    if billing_period:
        anomaly_query = anomaly_query.join(Invoice, Anomaly.invoice_id == Invoice.invoice_id).filter(
            Invoice.billing_period == billing_period
        )

    total_saved_amount_tl, open_count, closed_count = anomaly_query.one()

    return KpiOverviewResponse(
        total_consumption=float(total_consumption or 0),
        total_cost_tl=float(total_cost_tl or 0),
        total_saved_amount_tl=float(total_saved_amount_tl or 0),
        open_anomalies_count=int(open_count or 0),
        closed_anomalies_count=int(closed_count or 0),
    )


def get_kpis_by_building(
    db: Session, billing_period: str | None = None
) -> list[BuildingKpiItem]:
    inv_join_cond = Invoice.meter_id == Meter.meter_id
    if billing_period:
        inv_join_cond = inv_join_cond & (Invoice.billing_period == billing_period)

    rows = (
        db.query(
            Building.building_id,
            Building.building_name,
            Building.efficiency_score,
            func.coalesce(func.sum(Invoice.consumption_amount), 0).label("total_consumption"),
            func.coalesce(func.sum(Invoice.total_cost_tl), 0).label("total_cost_tl"),
            func.coalesce(func.sum(Anomaly.saved_amount_tl), 0).label("saved_amount_tl"),
        )
        .outerjoin(Meter, Meter.building_id == Building.building_id)
        .outerjoin(Invoice, inv_join_cond)
        .outerjoin(Anomaly, Anomaly.invoice_id == Invoice.invoice_id)
        .group_by(
            Building.building_id,
            Building.building_name,
            Building.efficiency_score,
        )
        .order_by(Building.building_id.asc())
        .all()
    )

    return [
        BuildingKpiItem(
            building_id=row.building_id,
            building_name=row.building_name,
            total_consumption=float(row.total_consumption or 0),
            total_cost_tl=float(row.total_cost_tl or 0),
            saved_amount_tl=float(row.saved_amount_tl or 0),
            efficiency_score=row.efficiency_score,
        )
        for row in rows
    ]


def get_kpis_by_resource(
    db: Session, billing_period: str | None = None
) -> list[ResourceKpiItem]:
    query = (
        db.query(
            Meter.resource_type,
            func.coalesce(func.sum(Invoice.consumption_amount), 0).label("total_consumption"),
            func.coalesce(func.sum(Invoice.total_cost_tl), 0).label("total_cost_tl"),
        )
        .join(Invoice, Invoice.meter_id == Meter.meter_id)
    )
    if billing_period:
        query = query.filter(Invoice.billing_period == billing_period)

    rows = (
        query.group_by(Meter.resource_type)
        .order_by(Meter.resource_type.asc())
        .all()
    )

    return [
        ResourceKpiItem(
            resource_type=row.resource_type,
            total_consumption=float(row.total_consumption or 0),
            total_cost_tl=float(row.total_cost_tl or 0),
        )
        for row in rows
    ]

def get_kpis_by_period(db: Session) -> list[dict]:
    rows = (
        db.query(
            Invoice.billing_period,
            func.coalesce(func.sum(Invoice.consumption_amount), 0).label("total_consumption"),
            func.coalesce(func.sum(Invoice.total_cost_tl), 0).label("total_cost_tl"),
        )
        .group_by(Invoice.billing_period)
        .order_by(Invoice.billing_period.asc())
        .all()
    )
    return [
        {
            "billing_period": r.billing_period,
            "total_consumption": float(r.total_consumption or 0),
            "total_cost_tl": float(r.total_cost_tl or 0),
        }
        for r in rows
    ]
