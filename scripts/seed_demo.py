"""Demo veritabanını (enerji.db) sunuma hazırlar.

Ne yapar:
  1. Tabloları oluşturur (yoksa).
  2. Mevcut bina, sayaç, fatura ve anomali kayıtlarını siler (kullanıcılar kalır).
  3. 3 demo kullanıcısını oluşturur veya şifrelerini sıfırlar.
  4. data/seed.xlsx dosyasındaki 12 binayı ve 36 sayacı ekler
     (sayaç numaraları Excel'deki subscriber_no değerleriyle birebir aynıdır).
  5. Fatura EKLEMEZ: faturalar sunumda Excel yükleme ekranından yüklenir.
     Yükleme sırasında anomali analizi ve bina puanları otomatik hesaplanır.

Proje ana klasöründe, sanal ortam aktifken çalıştırın:
    python -m scripts.seed_demo                     # sadece bina + sayaç + kullanıcı
    python -m scripts.seed_demo --with-invoices     # data/seed.xlsx'i de yükler (prova için)
"""

import argparse
from decimal import Decimal
from pathlib import Path

from sqlalchemy import delete, select

from app.core.security import hash_password
from app.database import Base, SessionLocal, engine
from app.models import Anomaly, Building, Invoice, Meter, User
from app.services.excel_service import import_buildings_from_excel
from generate_seed_xlsx import BUILDINGS, RESOURCES  # bina ve sayaç kodları Excel ile ortak

DEMO_USERS = [
    # (ad soyad, e-posta, şifre, rol)
    ("Demo Yönetici", "admin@enerjiiz.com", "Admin1234!", "ADMIN"),
    ("Demo Mühendis", "muhendis@enerjiiz.com", "Muhendis1234!", "ENGINEER"),
    ("Demo Üst Yönetici", "yonetici@enerjiiz.com", "Yonetici1234!", "EXECUTIVE"),
]

DEFAULT_EXCEL = Path("data/seed.xlsx")


def reset_data(db) -> None:
    for model in (Anomaly, Invoice, Meter, Building):
        db.execute(delete(model))
    db.commit()


def upsert_users(db) -> None:
    for full_name, email, password, role in DEMO_USERS:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(full_name=full_name, email=email, role=role, password_hash="")
            db.add(user)
        user.full_name = full_name
        user.role = role
        user.password_hash = hash_password(password)
    db.commit()


def seed_buildings_and_meters(db) -> int:
    count = 0
    for name, btype, area, people, code, _ in BUILDINGS:
        building = Building(
            building_name=name, building_type=btype, area_sqm=Decimal(area), occupant_count=people
        )
        db.add(building)
        db.flush()
        for resource, prefix, _ in RESOURCES:
            db.add(Meter(building_id=building.building_id, subscriber_no=f"{prefix}-{code}",
                         resource_type=resource))
            count += 1
    db.commit()
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description="Enerjiİz demo verisini hazırlar.")
    parser.add_argument("--with-invoices", nargs="?", const=DEFAULT_EXCEL, type=Path, metavar="XLSX",
                        help="Faturaları da yükle (varsayılan: data/seed.xlsx)")
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        reset_data(db)
        upsert_users(db)
        meter_count = seed_buildings_and_meters(db)
        print(f"Binalar: {len(BUILDINGS)}, sayaçlar: {meter_count}")

        if args.with_invoices:
            summary = import_buildings_from_excel(db, args.with_invoices.read_bytes())
            anomalies = db.query(Anomaly).count()
            print(f"Faturalar: {summary['inserted_count']} eklendi, "
                  f"{summary['skipped_count']} atlandı; anomaliler: {anomalies}")
        else:
            print("Faturalar yüklenmedi: Excel yükleme ekranından data/seed.xlsx dosyasını yükleyin.")

    print("\nDemo hesapları:")
    for _, email, password, role in DEMO_USERS:
        print(f"  {role:<10} {email:<24} {password}")


if __name__ == "__main__":
    main()
