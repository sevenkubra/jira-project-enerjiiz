"""data/seed.xlsx demo fatura dosyasını üretir.

Çalıştırma (proje ana klasöründe):
    python generate_seed_xlsx.py

Kurallar:
  * 12 bina, her kategoride (EGITIM, KUTUPHANE, YEMEKHANE, IDARI) 3 bina.
    Kıyaslama puanı aynı kategoride en az 3 bina ister (benchmarking.py).
  * Mevsim etkisi düşük tutulur (±%3). Anomali motoru her faturayı önceki
    6 ayla karşılaştırır; güçlü mevsim etkisi normal ayları da anomali sayar.
  * Kaçak / arıza senaryoları son ayda (2026-11) yer alır; böylece sonraki
    ayların karşılaştırmasını bozmaz.
  * BUILDINGS listesi scripts/seed_demo.py tarafından da kullanılır; bina ve
    sayaç numaraları iki yerde aynı kalır.
"""

import random
from pathlib import Path

import openpyxl

SEED = 42

PERIODS = [
    "2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05",
    "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11",
]

# (bina adı, kategori, alan m², kişi sayısı, sayaç kodu,
#  aylık taban tüketim: (elektrik kWh, su m³, gaz m³))
BUILDINGS = [
    ("İİBF A Blok", "EGITIM", 6200, 1400, "101", (18500.0, 420.0, 3200.0)),
    ("İİBF B Blok", "EGITIM", 5100, 1150, "102", (15200.0, 350.0, 2750.0)),
    ("İİBF Kütüphanesi", "KUTUPHANE", 2400, 350, "103", (11400.0, 160.0, 1450.0)),
    ("İİBF Kantin ve Yemek Alanı", "YEMEKHANE", 1300, 900, "104", (13800.0, 540.0, 2300.0)),
    ("İİBF Dekanlık ve İdari Birimler", "IDARI", 1900, 120, "105", (6900.0, 125.0, 820.0)),
    ("Mühendislik Fakültesi", "EGITIM", 8400, 1900, "106", (31500.0, 640.0, 5300.0)),
    ("Merkez Kütüphane", "KUTUPHANE", 4200, 650, "107", (15800.0, 230.0, 2100.0)),
    ("Mühendislik Kütüphanesi", "KUTUPHANE", 1800, 260, "108", (9900.0, 95.0, 1250.0)),
    ("Merkez Yemekhane", "YEMEKHANE", 2600, 2500, "109", (24500.0, 820.0, 3900.0)),
    ("Mühendislik Kafeteryası", "YEMEKHANE", 1100, 800, "110", (8600.0, 290.0, 1350.0)),
    ("Rektörlük Binası", "IDARI", 3800, 320, "111", (11800.0, 190.0, 1500.0)),
    ("Öğrenci İşleri Binası", "IDARI", 1400, 90, "112", (4300.0, 80.0, 610.0)),
]

RESOURCES = [  # (kaynak, sayaç ön eki, birim fiyat TL)
    ("ELECTRICITY", "ELK", 4.40),
    ("WATER", "SU", 48.00),
    ("GAS", "GAZ", 14.50),
]

# Düşük mevsim etkisi (kış biraz yüksek, yaz biraz düşük)
SEASON_FACTOR = {
    "2025-12": 1.02, "2026-01": 1.03, "2026-02": 1.02, "2026-03": 1.00,
    "2026-04": 0.99, "2026-05": 0.98, "2026-06": 0.98, "2026-07": 0.97,
    "2026-08": 0.97, "2026-09": 0.99, "2026-10": 1.00, "2026-11": 1.01,
}

# Demo senaryoları: (subscriber_no, billing_period): tüketim çarpanı
ANOMALY_OVERRIDES = {
    ("SU-107", "2026-11"): 1.60,   # Merkez Kütüphane: gizli su kaçağı -> CRITICAL
    ("ELK-109", "2026-11"): 1.18,  # Merkez Yemekhane: mesai dışı klima -> yüksek elektrik
    ("SU-105", "2026-11"): 0.30,   # İİBF Dekanlık: arızalı su sayacı -> düşüş yönlü
}

HEADERS = [
    "meter_id", "subscriber_no", "building_name", "resource_type", "billing_period",
    "consumption_amount", "total_cost_tl", "entry_method", "uploaded_by",
]


def iter_meters():
    """(meter_id, bina adı, sayaç no, kaynak, taban tüketim, birim fiyat) üretir."""
    meter_id = 0
    for name, _, _, _, code, bases in BUILDINGS:
        for (resource, prefix, price), base in zip(RESOURCES, bases):
            meter_id += 1
            yield meter_id, name, f"{prefix}-{code}", resource, base, price


def build_seed_excel(output_path: Path) -> None:
    rng = random.Random(SEED)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Invoices"
    ws.append(HEADERS)

    for period in PERIODS:
        for meter_id, building_name, subscriber_no, resource, base, price in iter_meters():
            factor = SEASON_FACTOR[period] * rng.uniform(0.98, 1.02)
            factor *= ANOMALY_OVERRIDES.get((subscriber_no, period), 1.0)
            consumption = round(base * factor, 3)
            # Vergi/dağıtım payı dahil birim maliyet
            total_cost = round(consumption * price * rng.uniform(1.18, 1.20), 2)
            ws.append([meter_id, subscriber_no, building_name, resource, period,
                       consumption, total_cost, "EXCEL", 1])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    print(f"Oluşturuldu: {output_path} ({ws.max_row - 1} fatura satırı)")


if __name__ == "__main__":
    build_seed_excel(Path("data/seed.xlsx"))
