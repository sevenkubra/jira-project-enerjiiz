import random
from pathlib import Path
import openpyxl

random.seed(42)

# 12 aylık dönem listesi ('YYYY-MM')
PERIODS = [
    "2025-12", "2026-01", "2026-02", "2026-03",
    "2026-04", "2026-05", "2026-06", "2026-07",
    "2026-08", "2026-09", "2026-10", "2026-11",
]

# İİBF 5 bina ve 15 sayaç (seed_master.sql sırasıyla meter_id 1..15)
METERS = [
    # 1 - İİBF A Blok (EGITIM)
    (1,  1, "İİBF A Blok", "EGITIM", "ELK-101", "ELECTRICITY", 18500.0, 4.40),
    (2,  1, "İİBF A Blok", "EGITIM", "SU-101",  "WATER",        420.0, 48.00),
    (3,  1, "İİBF A Blok", "EGITIM", "GAZ-101", "GAS",         3200.0, 14.50),

    # 2 - İİBF B Blok (EGITIM)
    (4,  2, "İİBF B Blok", "EGITIM", "ELK-102", "ELECTRICITY", 15200.0, 4.40),
    (5,  2, "İİBF B Blok", "EGITIM", "SU-102",  "WATER",        350.0, 48.00),
    (6,  2, "İİBF B Blok", "EGITIM", "GAZ-102", "GAS",         2750.0, 14.50),

    # 3 - İİBF Kütüphanesi (KUTUPHANE)
    (7,  3, "İİBF Kütüphanesi", "KUTUPHANE", "ELK-103", "ELECTRICITY", 11400.0, 4.40),
    (8,  3, "İİBF Kütüphanesi", "KUTUPHANE", "SU-103",  "WATER",        160.0, 48.00),
    (9,  3, "İİBF Kütüphanesi", "KUTUPHANE", "GAZ-103", "GAS",         1450.0, 14.50),

    # 4 - İİBF Kantin ve Yemek Alanı (YEMEKHANE)
    (10, 4, "İİBF Kantin ve Yemek Alanı", "YEMEKHANE", "ELK-104", "ELECTRICITY", 13800.0, 4.40),
    (11, 4, "İİBF Kantin ve Yemek Alanı", "YEMEKHANE", "SU-104",  "WATER",        540.0, 48.00),
    (12, 4, "İİBF Kantin ve Yemek Alanı", "YEMEKHANE", "GAZ-104", "GAS",         2300.0, 14.50),

    # 5 - İİBF Dekanlık ve İdari Birimler (IDARI)
    (13, 5, "İİBF Dekanlık ve İdari Birimler", "IDARI", "ELK-105", "ELECTRICITY", 6900.0, 4.40),
    (14, 5, "İİBF Dekanlık ve İdari Birimler", "IDARI", "SU-105",  "WATER",        125.0, 48.00),
    (15, 5, "İİBF Dekanlık ve İdari Birimler", "IDARI", "GAZ-105", "GAS",          820.0, 14.50),
]

# Mevsimsel çarpanlar (kış ayları daha yüksek, yazın akademik dönem daha sakin)
SEASON_FACTOR = {
    "2025-12": 1.18,
    "2026-01": 1.24,
    "2026-02": 1.16,
    "2026-03": 1.04,
    "2026-04": 0.98,
    "2026-05": 0.95,
    "2026-06": 0.86,
    "2026-07": 0.72,
    "2026-08": 0.70,
    "2026-09": 0.92,
    "2026-10": 1.06,
    "2026-11": 1.14,
}

# Anomali testi için özel sapma senaryoları: (subscriber_no, billing_period): çarpan
ANOMALY_OVERRIDES = {
    ("SU-101",  "2026-04"): 1.85,  # Yüksek su tüketimi (kaçak / sızıntı şüphesi)
    ("ELK-104", "2026-02"): 1.75,  # Yüksek elektrik tüketimi
    ("GAZ-101", "2026-07"): 0.25,  # Düşük tüketim (sayaç / okuma sapması testi)
}


def build_seed_excel(output_path: Path) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Invoices"

    headers = [
        "meter_id",
        "subscriber_no",
        "building_name",
        "resource_type",
        "billing_period",
        "consumption_amount",
        "total_cost_tl",
        "entry_method",
        "uploaded_by",
    ]
    ws.append(headers)

    for period in PERIODS:
        base_factor = SEASON_FACTOR[period]
        for meter_id, _, building_name, _, subscriber_no, resource_type, base_cons, unit_price in METERS:
            jitter = random.uniform(0.93, 1.07)
            override = ANOMALY_OVERRIDES.get((subscriber_no, period), 1.0)

            consumption = round(base_cons * base_factor * jitter * override, 3)
            # Vergi/dağıtım payı dahil yaklaşık birim maliyet etkisi
            total_cost = round(consumption * unit_price * random.uniform(1.15, 1.22), 2)

            ws.append([
                meter_id,
                subscriber_no,
                building_name,
                resource_type,
                period,
                consumption,
                total_cost,
                "EXCEL",
                1,
            ])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    print(f"Oluşturuldu: {output_path} ({ws.max_row - 1} fatura satırı)")


if __name__ == "__main__":
    build_seed_excel(Path("data/seed.xlsx"))