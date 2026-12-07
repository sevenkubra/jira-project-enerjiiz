from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.anomaly import Anomaly
from app.models.invoice import Invoice
from app.schemas.anomaly import AnomalyCloseRequest, AnomalyResponse


def _calculate_suggested_saved_amount(db: Session, invoice: Invoice | None) -> Decimal | None:
    if invoice is None:
        return None

    stmt = (
        select(Invoice.total_cost_tl)
        .where(
            Invoice.meter_id == invoice.meter_id,
            Invoice.invoice_id != invoice.invoice_id,
        )
        .order_by(Invoice.invoice_id.desc())
        .limit(6)
    )
    previous_costs = [Decimal(str(val)) for val in db.scalars(stmt).all() if val is not None]
    if not previous_costs:
        return None

    six_month_avg = sum(previous_costs, Decimal("0.00")) / Decimal(len(previous_costs))
    current_cost = Decimal(str(invoice.total_cost_tl))
    diff = current_cost - six_month_avg

    if diff <= Decimal("0.00"):
        return Decimal("0.00")

    return diff.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _to_anomaly_response(db: Session, anomaly: Anomaly) -> AnomalyResponse:
    invoice = anomaly.invoice or db.get(Invoice, anomaly.invoice_id)
    suggested = _calculate_suggested_saved_amount(db, invoice)

    return AnomalyResponse(
        anomaly_id=anomaly.anomaly_id,
        invoice_id=anomaly.invoice_id,
        status=anomaly.status,
        intervention_note=anomaly.intervention_note,
        saved_amount_tl=anomaly.saved_amount_tl,
        suggested_saved_amount_tl=suggested,
        closed_at=anomaly.closed_at,
        closed_by=anomaly.closed_by,
        created_at=anomaly.created_at,
    )


def list_anomalies(db: Session, status: str | None = None) -> list[AnomalyResponse]:
    stmt = select(Anomaly).order_by(Anomaly.created_at.desc(), Anomaly.anomaly_id.desc())
    if status:
        stmt = stmt.where(Anomaly.status == status.upper())

    anomalies = db.scalars(stmt).all()
    return [_to_anomaly_response(db, item) for item in anomalies]


def close_anomaly(
    db: Session,
    anomaly_id: int,
    payload: AnomalyCloseRequest,
    closed_by: int,
) -> AnomalyResponse:
    anomaly = db.get(Anomaly, anomaly_id)
    if anomaly is None:
        raise ValueError("Anomaly not found")

    if anomaly.status == "CLOSED":
        raise ValueError("Anomaly is already closed")

    invoice = anomaly.invoice or db.get(Invoice, anomaly.invoice_id)
    suggested = _calculate_suggested_saved_amount(db, invoice)

    final_saved_amount = (
        payload.saved_amount_tl
        if payload.saved_amount_tl is not None
        else (suggested if suggested is not None else Decimal("0.00"))
    )

    anomaly.status = "CLOSED"
    anomaly.intervention_note = payload.intervention_note.strip()
    anomaly.saved_amount_tl = final_saved_amount
    anomaly.closed_at = datetime.now(timezone.utc).replace(tzinfo=None)
    anomaly.closed_by = closed_by

    db.add(anomaly)
    db.commit()
    db.refresh(anomaly)

    return _to_anomaly_response(db, anomaly)