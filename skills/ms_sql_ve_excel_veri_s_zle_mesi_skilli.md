# Skill: MS SQL Veritabanı ve Excel Veri Sözleşmesi

**Sorumlu:** Kübra, Ilgın, Yağmur

Veritabanı sorguları, ORM modelleri ve Excel yükleme servisleri bu sözleşmeye birebir uymalıdır. Tablo veya kolon adı değişikliği sadece Kübra'nın onayıyla yapılır.

## 1. MS SQL Ana Tabloları (5 Tablo)

1. **`Users`**
   * `user_id` (`INT`, PK, `IDENTITY`)
   * `full_name` (`NVARCHAR(100)`)
   * `email` (`NVARCHAR(150)`, `UNIQUE`)
   * `password_hash` (`NVARCHAR(255)`)
   * `role` (`VARCHAR(20)` — Yalnızca: `ADMIN`, `ENGINEER`, `EXECUTIVE`)
   * `created_at` (`DATETIME2`, `DEFAULT GETDATE()`)

2. **`Buildings`**
   * `building_id` (`INT`, PK, `IDENTITY`)
   * `building_name` (`NVARCHAR(150)`)
   * `building_type` (`NVARCHAR(50)` — Yalnızca: `EGITIM`, `KUTUPHANE`, `YEMEKHANE`, `IDARI`)
   * `area_sqm` (`DECIMAL(10,2)`)
   * `occupant_count` (`INT`)
   * `efficiency_score` (`INT`, 1–100 arası, `NULL` olabilir)

3. **`Meters`**
   * `meter_id` (`INT`, PK, `IDENTITY`)
   * `building_id` (`INT`, FK $\rightarrow$ `Buildings.building_id`)
   * `subscriber_no` (`VARCHAR(50)`, `UNIQUE` — Tesisat / Abone No)
   * `resource_type` (`VARCHAR(20)` — Yalnızca: `ELECTRICITY`, `WATER`, `GAS`)

4. **`Invoices`**
   * `invoice_id` (`INT`, PK, `IDENTITY`)
   * `meter_id` (`INT`, FK $\rightarrow$ `Meters.meter_id`)
   * `billing_period` (`CHAR(7)` — Format: `YYYY-MM`)
   * `consumption_amount` (`DECIMAL(12,2)`)
   * `total_cost_tl` (`DECIMAL(12,2)`)
   * `entry_method` (`VARCHAR(10)` — Yalnızca: `EXCEL`, `FORM`)
   * `uploaded_by` (`INT`, FK $\rightarrow$ `Users.user_id`)
   * `created_at` (`DATETIME2`, `DEFAULT GETDATE()`)
   * **Benzersizlik Kuralı:** `(meter_id, billing_period)` ikilisi `UNIQUE` olmalıdır (mükerrer fatura engeli).

5. **`Anomalies`**
   * `anomaly_id` (`INT`, PK, `IDENTITY`)
   * `invoice_id` (`INT`, FK $\rightarrow$ `Invoices.invoice_id`)
   * `deviation_percentage` (`DECIMAL(6,2)`)
   * `z_score` (`DECIMAL(6,2)`)
   * `severity` (`VARCHAR(20)` — Yalnızca: `WARNING`, `CRITICAL`)
   * `status` (`VARCHAR(20)` — Yalnızca: `OPEN`, `RESOLVED`, `DEFAULT 'OPEN'`)
   * `resolution_note` (`NVARCHAR(500)`, `NULL`)
   * `saved_amount_tl` (`DECIMAL(12,2)`, `DEFAULT 0`)
   * `resolved_by` (`INT`, FK $\rightarrow$ `Users.user_id`, `NULL`)
   * `resolved_at` (`DATETIME2`, `NULL`)

## 2. Standart Excel / CSV Yükleme Şeması (`seed.xlsx` ve Canlı Yükleme)
Sisteme yüklenecek tüm Excel ve CSV dosyalarındaki sütun başlıkları birebir şu 5 isimde olmalıdır:
`subscriber_no`, `billing_period`, `resource_type`, `consumption_amount`, `total_cost_tl`

* `resource_type` değerleri yalnızca `ELECTRICITY`, `WATER`, `GAS` olabilir.
* Sistemde kayıtlı olmayan bir `subscriber_no` gelirse o satır `errors` listesine eklenir, diğer geçerli satırlar işlenmeye devam eder.