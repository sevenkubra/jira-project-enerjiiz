# Skill: FastAPI ve Frontend JSON Sözleşmesi

**Sorumlu:** Yağmur, Kardelen, Kübra

Yağmur'un yazdığı FastAPI uçları ile Kardelen'in yazdığı arayüz bu adreslere, yetkilere ve JSON alanlarına birebir uymalıdır.

## 1. Genel Kurallar
* **Base Prefix:** `/api/v1`
* **Kimlik Doğrulama Başlığı:** `Authorization: Bearer <token>`
* **CORS:** FastAPI içinde `CORSMiddleware` açık tutulur.
* **Hata Yanıtı:** Tüm hatalar FastAPI `HTTPException` ile Türkçe `detail` alanında döner:
  ```json
  { "detail": "Bu tesisat numarasına kayıtlı bina bulunamadı." }
  ```

## 2. Standart Endpoint Listesi

### Kimlik Doğrulama
* `POST /api/v1/auth/login` (Herkes)
  * İstek: `{ "email": "...", "password": "..." }`
  * Yanıt: `{ "access_token": "...", "token_type": "bearer", "user": { "user_id": 1, "full_name": "...", "role": "ADMIN" } }`

### Bina ve Sayaç Yönetimi
* `GET /api/v1/buildings` (Tüm roller) — Binaları ve `efficiency_score` değerlerini listeler.
* `POST /api/v1/buildings` (Sadece `ADMIN`) — Yeni bina ekler.
* `POST /api/v1/meters` (Sadece `ADMIN`) — Binaya yeni tesisat/abone numarası bağlar.

### Fatura Girişi (Excel ve Form)
* `POST /api/v1/invoices/upload` (Sadece `ADMIN`) — `multipart/form-data` ile `.xlsx` veya `.csv` dosyası alır.
  * Yanıt: `{ "processed_count": 12, "anomalies_detected": 2, "errors": [] }`
* `POST /api/v1/invoices` (Sadece `ADMIN`) — Web formundan tekil fatura kaydeder.
  * İstek: `{ "subscriber_no": "8831029", "billing_period": "2026-11", "resource_type": "WATER", "consumption_amount": 1050.0, "total_cost_tl": 43000.0 }`

### Anomali Takibi ve Müdahale
* `GET /api/v1/anomalies` (`ENGINEER`, `ADMIN`, `EXECUTIVE`) — `?status=OPEN` filtresini destekler.
  * Yanıt öğesi:
    ```json
    {
      "anomaly_id": 1,
      "building_name": "İİBF A Blok",
      "resource_type": "WATER",
      "billing_period": "2026-11",
      "deviation_percentage": 160.5,
      "z_score": 3.4,
      "severity": "CRITICAL",
      "status": "OPEN",
      "resolution_note": null,
      "saved_amount_tl": 0
    }
    ```
* `PATCH /api/v1/anomalies/{anomaly_id}/resolve` (`ENGINEER`, `ADMIN`)
  * İstek: `{ "resolution_note": "Zemin kat su borusu kaçağı onarıldı.", "saved_amount_tl": 26500.0 }`

### Üst Yönetim Dashboard (KPI)
* `GET /api/v1/dashboard/summary` (Tüm roller)
  * Yanıt:
    ```json
    {
      "total_buildings": 5,
      "open_anomalies_count": 2,
      "total_saved_tl": 42500.0,
      "average_efficiency_score": 74,
      "buildings_ranking": [
        { "building_name": "Merkez Kütüphane", "efficiency_score": 92, "monthly_cost_tl": 38000.0 }
      ]
    }
    ```