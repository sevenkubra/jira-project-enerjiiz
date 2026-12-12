from datetime import datetime, timezone
from decimal import Decimal
from io import BytesIO
import openpyxl
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.models.anomaly import Anomaly
from app.models.invoice import Invoice
from app.models.meter import Meter
from app.models.user import User
from app.services.anomaly import detect
from app.services.benchmark_service import recalculate_efficiency_scores


def import_buildings_from_excel(db: Session, file_bytes: bytes):
    wb = openpyxl.load_workbook(BytesIO(file_bytes), data_only=True)
    ws = wb["Invoices"] if "Invoices" in wb.sheetnames else wb.active

    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return {"inserted_count": 0, "skipped_count": 0, "total_rows": 0, "errors": []}

    headers = [str(h).strip() if h is not None else "" for h in rows[0]]
    idx = {name: i for i, name in enumerate(headers) if name}

    default_user = db.query(User).first()
    fallback_user_id = default_user.user_id if default_user else 1

    inserted_count = 0
    skipped_count = 0
    errors = []

    for row_num, row in enumerate(rows[1:], start=2):
        if not row or all(v is None for v in row):
            continue

        raw_sub = (
            row[idx["subscriber_no"]]
            if "subscriber_no" in idx and row[idx["subscriber_no"]] is not None
            else (row[idx["meter_id"]] if "meter_id" in idx else None)
        )
        raw_res_type = (
            row[idx["resource_type"]]
            if "resource_type" in idx and row[idx["resource_type"]] is not None
            else None
        )
        billing_period = (
            str(row[idx["billing_period"]]).strip()
            if "billing_period" in idx and row[idx["billing_period"]] is not None
            else ""
        )
        consumption_raw = row[idx["consumption_amount"]] if "consumption_amount" in idx else None
        cost_raw = row[idx["total_cost_tl"]] if "total_cost_tl" in idx else None
        entry_method = (
            str(row[idx["entry_method"]]).strip()
            if "entry_method" in idx and row[idx["entry_method"]] is not None
            else "EXCEL"
        )
        uploaded_by_raw = row[idx["uploaded_by"]] if "uploaded_by" in idx else None

        if raw_sub is None or not billing_period or consumption_raw is None or cost_raw is None:
            skipped_count += 1
            continue

        subscriber_val = str(raw_sub).strip()
        meter_query = db.query(Meter).filter(Meter.subscriber_no == subscriber_val)
        if raw_res_type:
            res_filtered = meter_query.filter(Meter.resource_type == str(raw_res_type).strip()).first()
            meter = res_filtered or meter_query.first()
        else:
            meter = meter_query.first()

        if not meter:
            skipped_count += 1
            errors.append({"row": row_num, "reason": f"Sayaç bulunamadı ({subscriber_val})"})
            continue

        existing = (
            db.query(Invoice)
            .filter(Invoice.meter_id == meter.meter_id, Invoice.billing_period == billing_period)
            .first()
        )
        if existing:
            skipped_count += 1
            continue

        uploaded_by = (
            int(uploaded_by_raw)
            if uploaded_by_raw is not None and str(uploaded_by_raw).strip().isdigit()
            else fallback_user_id
        )

        prev_rows = (
            db.query(Invoice.consumption_amount)
            .filter(Invoice.meter_id == meter.meter_id, Invoice.billing_period < billing_period)
            .order_by(Invoice.billing_period.asc())
            .all()
        )
        history = [float(r[0]) for r in prev_rows if r[0] is not None]

        invoice = Invoice(
            meter_id=meter.meter_id,
            billing_period=billing_period,
            consumption_amount=Decimal(str(consumption_raw)),
            total_cost_tl=Decimal(str(cost_raw)),
            entry_method=entry_method,
            uploaded_by=uploaded_by,
        )
        db.add(invoice)
        db.flush()

        res = detect(float(invoice.consumption_amount), history)
        if res.is_anomaly:
            db.add(Anomaly(invoice_id=invoice.invoice_id, status="OPEN", created_at=datetime.now(timezone.utc)))

        inserted_count += 1

    db.commit()
    if inserted_count:
        # Yeni faturalar bina verimlilik puanlarını (1–100) değiştirir.
        recalculate_efficiency_scores(db)
    return {
        "inserted_count": inserted_count,
        "skipped_count": skipped_count,
        "total_rows": max(0, len(rows) - 1),
        "errors": errors,
    }


def export_buildings_to_excel(db: Session):
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Excel dışa aktarma servisi henüz tamamlanmadı.",
    )
