from sqlalchemy.orm import Session

from app.models.invoice import EntryMethod, Invoice
from app.models.meter import Meter
from app.schemas.invoice import InvoiceCreate


def create_manual_invoice(db: Session, data: InvoiceCreate, uploaded_by: int) -> Invoice:
    meter = db.query(Meter).filter(Meter.meter_id == data.meter_id).first()
    if meter is None:
        raise ValueError("METER_NOT_FOUND")

    existing = (
        db.query(Invoice)
        .filter(
            Invoice.meter_id == data.meter_id,
            Invoice.billing_period == data.billing_period,
        )
        .first()
    )
    if existing is not None:
        raise ValueError("DUPLICATE_INVOICE")

    invoice = Invoice(
        meter_id=data.meter_id,
        billing_period=data.billing_period,
        consumption_amount=data.consumption_amount,
        total_cost_tl=data.total_cost_tl,
        entry_method=EntryMethod.FORM.value,
        uploaded_by=uploaded_by,
    )
    db.add(invoice)
    db.commit()
    db.refresh(invoice)
    return invoice
<<<<<<< HEAD
def upload_invoices_file(db: Session, file):
    # Dosyayı okuma ve veritabanına kaydetme işlemlerinin yapıldığı kodlar buraya yazılır
    pass
=======
>>>>>>> 30eb0d17d2b1b6ddb8395bffb6feb50fcf25c5d8
