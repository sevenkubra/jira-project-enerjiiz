"""Demo veritabanını (enerji.db) örnek verilerle doldurur.

Ne yapar:
  1. Tabloları oluşturur (yoksa).
  2. Mevcut bina, sayaç, fatura ve anomali kayıtlarını siler (kullanıcılar kalır).
  3. 3 demo kullanıcısını oluşturur veya şifrelerini sıfırlar.
  4. 12 bina (her kategoriden 3), 36 sayaç ve 12 aylık fatura ekler.
  5. Faturaları anomali motorundan (app/services/anomaly.py) geçirir;
     WARNING / CRITICAL çıkanlar için Anomalies kaydı açar.
  6. Bazı anomalileri müdahale notuyla kapatır (kurtarılan TL için).
  7. Bina verimlilik puanlarını (1–100) hesaplayıp kaydeder.

Proje ana klasöründe, sanal ortam aktifken çalıştırın:
    python -m scripts.seed_demo
"""

import random
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import delete, select

from app.database import Base, SessionLocal, engine
from app.models import Anomaly, Building, Invoice, Meter, User
from app.core.security import hash_password
from app.services.anomaly import detect
from app.services.anomaly_service import _calculate_suggested_saved_amount
from app.services.benchmark_service import recalculate_efficiency_scores

SEED = 42

DEMO_USERS = [
    # (ad soyad, e-posta, şifre, rol)
    ("Demo Yönetici", "admin@enerjiiz.com", "Admin1234!", "ADMIN"),
    ("Demo Mühendis", "muhendis@enerjiiz.com", "Muhendis1234!", "ENGINEER"),
    ("Demo Üst Yönetici", "yonetici@enerjiiz.com", "Yonetici1234!", "EXECUTIVE"),
]

PERIODS = [
    "2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05",
    "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11",
]

# (bina adı, kategori, alan m², kişi sayısı, verimsizlik çarpanı, sayaç kodu)
# Çarpan 1.0 = kategori ortalaması; büyük değer = daha verimsiz bina.
BUILDINGS = [
    ("İİBF A Blok", "EGITIM", 6200, 1400, 0.90, "101"),
    ("Mühendislik Fakültesi", "EGITIM", 8400, 1900, 1.25, "102"),
    ("Fen-Edebiyat Fakültesi", "EGITIM", 5600, 1200, 1.00, "103"),
    ("Merkez Kütüphane", "KUTUPHANE", 4200, 650, 1.10, "201"),
    ("İİBF Kütüphanesi", "KUTUPHANE", 1500, 220, 0.85, "202"),
    ("Mühendislik Kütüphanesi", "KUTUPHANE", 1800, 260, 1.30, "203"),
    ("Merkez Yemekhane", "YEMEKHANE", 2600, 2500, 1.00, "301"),
    ("İİBF Kantin ve Yemek Alanı", "YEMEKHANE", 900, 700, 1.20, "302"),
    ("Mühendislik Kafeteryası", "YEMEKHANE", 1100, 800, 0.80, "303"),
    ("Rektörlük Binası", "IDARI", 3800, 320, 1.15, "401"),
    ("İİBF Dekanlık ve İdari Birimler", "IDARI", 1600, 110, 0.95, "402"),
    ("Öğrenci İşleri Binası", "IDARI", 1400, 90, 0.85, "403"),
]

# Kategori bazında aylık m² başına taban tüketim (kWh/m², m³/m², m³/m²)
BASE_INTENSITY = {
    "EGITIM": {"ELECTRICITY": 3.0, "WATER": 0.07, "GAS": 0.50},
    "KUTUPHANE": {"ELECTRICITY": 3.6, "WATER": 0.04, "GAS": 0.45},
    "YEMEKHANE": {"ELECTRICITY": 6.0, "WATER": 0.30, "GAS": 1.20},
    "IDARI": {"ELECTRICITY": 2.4, "WATER": 0.05, "GAS": 0.40},
}

# Birim fiyat (TL / kWh veya m³), vergiler dahil yaklaşık
UNIT_PRICE = {"ELECTRICITY": 4.40, "WATER": 48.00, "GAS": 14.50}
METER_PREFIX = {"ELECTRICITY": "ELK", "WATER": "SU", "GAS": "GAZ"}

# Hafif mevsim etkisi; anomali motoru mevsimsel değişimi sapma saymasın diye düşük tutuldu.
SEASON = {
    "2025-12": 1.02, "2026-01": 1.03, "2026-02": 1.02, "2026-03": 1.00,
    "2026-04": 0.99, "2026-05": 0.98, "2026-06": 0.98, "2026-07": 0.97,
    "2026-08": 0.97, "2026-09": 0.99, "2026-10": 1.00, "2026-11": 1.01,
}

# Demo senaryoları: (sayaç no, dönem) -> tüketim çarpanı
ANOMALY_SCENARIOS = {
    ("SU-101", "2026-04"): 1.85,   # İİBF A Blok: su kaçağı şüphesi (CRITICAL)
    ("ELK-302", "2026-05"): 1.40,  # Kantin: elektrik artışı (CRITICAL)
    ("GAZ-102", "2026-07"): 0.30,  # Mühendislik: gaz sayacı okuma hatası (düşüş)
    ("SU-201", "2026-09"): 1.60,   # Merkez Kütüphane: tesisat sızıntısı
    ("ELK-401", "2026-10"): 1.20,  # Rektörlük: mesai dışı klima (WARNING)
    ("SU-301", "2026-11"): 1.70,   # Merkez Yemekhane: son ay su kaçağı (açık bırakılır)
    ("ELK-203", "2026-11"): 1.35,  # Mühendislik Kütüphanesi: son ay elektrik artışı
}

# Kapatılacak anomaliler: (sayaç no, dönem) -> müdahale notu
CLOSED_SCENARIOS = {
    ("SU-101", "2026-04"): "Bodrum kattaki ana su hattında kaçak bulundu, boru değiştirildi.",
    ("ELK-302", "2026-05"): "Arızalı endüstriyel buzdolabı kompresörü değiştirildi.",
    ("GAZ-102", "2026-07"): "Sayaç okuma hatası; dağıtım şirketine düzeltme talebi iletildi.",
}


def reset_data(db) -> None:
    for model in (Anomaly, Invoice, Meter, Building):
        db.execute(delete(model))
    db.commit()


def upsert_users(db) -> dict[str, User]:
    users = {}
    for full_name, email, password, role in DEMO_USERS:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(full_name=full_name, email=email, role=role, password_hash="")
            db.add(user)
        user.full_name = full_name
        user.role = role
        user.password_hash = hash_password(password)
        users[role] = user
    db.commit()
    return users


def seed_buildings_and_meters(db, rng: random.Random) -> list[tuple[Meter, float]]:
    """Bina ve sayaçları ekler. Dönüş: (sayaç, aylık taban tüketim) listesi."""
    meters = []
    for name, btype, area, people, factor, code in BUILDINGS:
        building = Building(
            building_name=name,
            building_type=btype,
            area_sqm=Decimal(area),
            occupant_count=people,
        )
        db.add(building)
        db.flush()
        for resource, intensity in BASE_INTENSITY[btype].items():
            meter = Meter(
                building_id=building.building_id,
                subscriber_no=f"{METER_PREFIX[resource]}-{code}",
                resource_type=resource,
            )
            db.add(meter)
            db.flush()
            # Her kaynakta binanın verimi biraz farklı olsun (puanlar 1/51/100'e sıkışmasın)
            meters.append((meter, area * intensity * factor * rng.uniform(0.85, 1.15)))
    db.commit()
    return meters


def seed_invoices(db, meters, admin: User, rng: random.Random) -> list[Anomaly]:
    anomalies = []
    for meter, base in meters:
        history: list[float] = []
        for period in PERIODS:
            factor = SEASON[period] * rng.uniform(0.98, 1.02)
            factor *= ANOMALY_SCENARIOS.get((meter.subscriber_no, period), 1.0)
            consumption = round(base * factor, 2)
            cost = round(consumption * UNIT_PRICE[meter.resource_type] * rng.uniform(1.00, 1.02), 2)

            invoice = Invoice(
                meter_id=meter.meter_id,
                billing_period=period,
                consumption_amount=Decimal(str(consumption)),
                total_cost_tl=Decimal(str(cost)),
                entry_method="EXCEL",
                uploaded_by=admin.user_id,
                created_at=datetime.fromisoformat(f"{period}-28T10:00:00"),
            )
            db.add(invoice)
            db.flush()

            if detect(consumption, history).is_anomaly:
                anomaly = Anomaly(
                    invoice_id=invoice.invoice_id,
                    status="OPEN",
                    created_at=invoice.created_at + timedelta(minutes=5),
                )
                db.add(anomaly)
                anomalies.append(anomaly)
            # Kapatılan (düzeltilen) senaryo dönemleri sonraki ayların karşılaştırmasına
            # katılmaz; yoksa tek bir kaçak ayı sonraki normal ayları da "sapma" gösterir.
            if (meter.subscriber_no, period) not in CLOSED_SCENARIOS:
                history.append(consumption)
    db.commit()
    return anomalies


def close_demo_anomalies(db, engineer: User) -> int:
    closed = 0
    for anomaly in db.scalars(select(Anomaly)).all():
        invoice = db.get(Invoice, anomaly.invoice_id)
        meter = db.get(Meter, invoice.meter_id)
        note = CLOSED_SCENARIOS.get((meter.subscriber_no, invoice.billing_period))
        if note is None:
            continue
        anomaly.status = "CLOSED"
        anomaly.intervention_note = note
        anomaly.saved_amount_tl = _calculate_suggested_saved_amount(db, invoice) or Decimal("0.00")
        anomaly.closed_at = invoice.created_at + timedelta(days=3)
        anomaly.closed_by = engineer.user_id
        closed += 1
    db.commit()
    return closed


def main() -> None:
    Base.metadata.create_all(bind=engine)
    rng = random.Random(SEED)

    with SessionLocal() as db:
        reset_data(db)
        users = upsert_users(db)
        meters = seed_buildings_and_meters(db, rng)
        anomalies = seed_invoices(db, meters, users["ADMIN"], rng)
        closed = close_demo_anomalies(db, users["ENGINEER"])
        scores = recalculate_efficiency_scores(db)

        print(f"Binalar: {len(BUILDINGS)}, sayaçlar: {len(meters)}, "
              f"faturalar: {len(meters) * len(PERIODS)}")
        print(f"Anomaliler: {len(anomalies)} (kapatılan: {closed}, açık: {len(anomalies) - closed})")
        print("Verimlilik puanları:")
        for name, *_ in BUILDINGS:
            b = db.scalar(select(Building).where(Building.building_name == name))
            print(f"  {scores.get(b.building_id)!s:>4}  {name}")
        print("\nDemo hesapları:")
        for _, email, password, role in DEMO_USERS:
            print(f"  {role:<10} {email:<24} {password}")


if __name__ == "__main__":
    main()
