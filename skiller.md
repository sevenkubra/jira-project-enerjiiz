# Enerjiİz — Proje Geliştirme Standartları ve Teknik Sözleşmeler

Bu doküman; **Enerjiİz** projesindeki tüm ekip üyelerinin (**Kübra**, **Yağmur**, **Ilgın**, **Kardelen**) ortak uyması gereken Git/Jira iş akışını, veritabanı şemasını, API JSON sözleşmesini, analiz algoritmalarını ve frontend arayüz standartlarını tek çatı altında toplar.

---

## İçindekiler
1. [Git, GitHub ve Jira Çalışma Kuralları](#1-git-github-ve-jira-çalışma-kuralları)
2. [MS SQL Veritabanı ve Excel Veri Sözleşmesi](#2-ms-sql-veritabanı-ve-excel-veri-sözleşmesi)
3. [FastAPI ve Frontend JSON Sözleşmesi](#3-fastapi-ve-frontend-json-sözleşmesi)
4. [Anomali Tespiti ve 1–100 Benchmarking Algoritması](#4-anomali-tespiti-ve-1100-benchmarking-algoritması)
5. [Mobil Uyumlu (Responsive) Frontend Standardı](#5-mobil-uyumlu-responsive-frontend-standardı)

---

## 1. Git, GitHub ve Jira Çalışma Kuralları

**Sorumlu:** Tüm Ekip (Kübra, Yağmur, Ilgın, Kardelen)

### 1.1. Temel Kurallar
* `main` dalına doğrudan `git push` yapmak yasaktır.
* Her yeni göreve başlamadan önce mutlaka güncel kod çekilir:
  ```bash
  git checkout main && git pull origin main
  ```

### 1.2. Branch (Dal) İsimlendirme
Her Jira görevi için görev koduyla yeni dal açılır:
* **Yeni özellik:** `feat/EIZ-<numara>-kisa-aciklama` (ör. `feat/EIZ-6-seed-excel`)
* **Hata düzeltme:** `fix/EIZ-<numara>-kisa-aciklama`
* **Dokümantasyon:** `docs/EIZ-<numara>-kisa-aciklama`

### 1.3. Commit Mesajı Formatı
Her commit mesajı mutlaka Jira görev koduyla başlar:
* **Doğru:** `EIZ-6: 12 aylik sentetik fatura verisi eklendi`
* **Yanlış:** `degisiklikler`, `guncelleme`, `son hal`

### 1.4. Pull Request (PR) ve Jira Kart Akışı
1. Göreve başlayan kişi Jira kartını `To Do` $\rightarrow$ `In Progress` sütununa çeker.
2. Kod bitince `main` dalına Pull Request açılır, açıklamada değişen dosyalar kısaca yazılır ve Jira kartı `In Review` sütununa taşınır (PR linki karta yorum olarak eklenir).
3. Tech Lead (**Kübra**) kodu inceleyip `main` dalına birleştirir (Merge) ve Jira kartını `Done` yapar.
4. Testlerde hata bulunduğunda (**Ilgın**) Jira'da `Bug` tipinde kayıt açılır.
5. Sprint 1 sonunda `v0.1.0`, final teslimde `v1.0.0` GitHub Release etiketi oluşturulur.

---

## 2. MS SQL Veritabanı ve Excel Veri Sözleşmesi

**Sorumlu:** Kübra, Ilgın, Yağmur

Veritabanı sorguları, ORM modelleri ve Excel yükleme servisleri bu sözleşmeye birebir uymalıdır. Tablo veya kolon adı değişikliği sadece Kübra'nın onayıyla yapılır.

### 2.1. MS SQL Ana Tabloları (5 Tablo)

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

### 2.2. Standart Excel / CSV Yükleme Şeması (`seed.xlsx` ve Canlı Yükleme)
Sisteme yüklenecek tüm Excel ve CSV dosyalarındaki sütun başlıkları birebir şu 5 isimde olmalıdır:
`subscriber_no`, `billing_period`, `resource_type`, `consumption_amount`, `total_cost_tl`

* `resource_type` değerleri yalnızca `ELECTRICITY`, `WATER`, `GAS` olabilir.
* Sistemde kayıtlı olmayan bir `subscriber_no` gelirse o satır `errors` listesine eklenir, diğer geçerli satırlar işlenmeye devam eder.

---

## 3. FastAPI ve Frontend JSON Sözleşmesi

**Sorumlu:** Yağmur, Kardelen, Kübra

Yağmur'un yazdığı FastAPI uçları ile Kardelen'in yazdığı arayüz bu adreslere, yetkilere ve JSON alanlarına birebir uymalıdır.

### 3.1. Genel Kurallar
* **Base Prefix:** `/api/v1`
* **Kimlik Doğrulama Başlığı:** `Authorization: Bearer <token>`
* **CORS:** FastAPI içinde `CORSMiddleware` açık tutulur.
* **Hata Yanıtı:** Tüm hatalar FastAPI `HTTPException` ile Türkçe `detail` alanında döner:
  ```json
  { "detail": "Bu tesisat numarasına kayıtlı bina bulunamadı." }
  ```

### 3.2. Standart Endpoint Listesi

#### Kimlik Doğrulama
* `POST /api/v1/auth/login` (Herkes)
  * **İstek:** `{ "email": "...", "password": "..." }`
  * **Yanıt:** `{ "access_token": "...", "token_type": "bearer", "user": { "user_id": 1, "full_name": "...", "role": "ADMIN" } }`

#### Bina ve Sayaç Yönetimi
* `GET /api/v1/buildings` (Tüm roller) — Binaları ve `efficiency_score` değerlerini listeler.
* `POST /api/v1/buildings` (Sadece `ADMIN`) — Yeni bina ekler.
* `POST /api/v1/meters` (Sadece `ADMIN`) — Binaya yeni tesisat/abone numarası bağlar.

#### Fatura Girişi (Excel ve Form)
* `POST /api/v1/invoices/upload` (Sadece `ADMIN`) — `multipart/form-data` ile `.xlsx` veya `.csv` dosyası alır.
  * **Yanıt:** `{ "processed_count": 12, "anomalies_detected": 2, "errors": [] }`
* `POST /api/v1/invoices` (Sadece `ADMIN`) — Web formundan tekil fatura kaydeder.
  * **İstek:** `{ "subscriber_no": "8831029", "billing_period": "2026-11", "resource_type": "WATER", "consumption_amount": 1050.0, "total_cost_tl": 43000.0 }`

#### Anomali Takibi ve Müdahale
* `GET /api/v1/anomalies` (`ENGINEER`, `ADMIN`, `EXECUTIVE`) — `?status=OPEN` filtresini destekler.
  * **Yanıt öğesi:**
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
  * **İstek:** `{ "resolution_note": "Zemin kat su borusu kaçağı onarıldı.", "saved_amount_tl": 26500.0 }`

#### Üst Yönetim Dashboard (KPI)
* `GET /api/v1/dashboard/summary` (Tüm roller)
  * **Yanıt:**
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

---

## 4. Anomali Tespiti ve 1–100 Benchmarking Algoritması

**Sorumlu:** Kübra, Ilgın

`app/services/` altındaki analiz fonksiyonları ve Ilgın'ın SQL rapor sorguları bu matematiksel kurallara uymalıdır.

### 4.1. İstatistiksel Anomali Tespiti
Yeni fatura kaydedildiğinde aynı `meter_id` için önceki dönemlere ait (en fazla son 6 ay) tüketim değerleri çekilir. Ortalama ($\mu$) ve standart sapma ($\sigma$) hesaplanır:

$$\text{deviation\_percentage} = \frac{X - \mu}{\mu} \times 100, \qquad Z = \frac{X - \mu}{\sigma}$$

* **Yetersiz Veri Kuralı:** Önceki dönem sayısı 3'ten küçükse veya $\sigma = 0$ ise `z_score = 0.0` atanır ve karar yalnızca `deviation_percentage` üzerinden verilir.

#### Eşik Değerleri
* **Normal:** Sapma %15'in altında ve $Z < 1.5$ $\rightarrow$ `Anomalies` tablosuna kayıt açılmaz.
* **Sarı Bayrak (`WARNING`):** $15 \le \text{sapma} < 25$ veya $1.5 \le Z < 2.0$ $\rightarrow$ `severity = "WARNING"`, `status = "OPEN"`.
* **Kırmızı Bayrak (`CRITICAL`):** $\text{sapma} \ge 25$ veya $Z \ge 2.0$ $\rightarrow$ `severity = "CRITICAL"`, `status = "OPEN"`.

### 4.2. Benchmarking (1–100 Verimlilik Puanı)
* Her binanın son dönem toplam tüketimi kapalı alanına bölünür: $\text{EUI} = \frac{\text{consumption\_amount}}{\text{area\_sqm}}$.
* Binalar `building_type` kategorisine göre kendi içinde (kategoride tek bina varsa kampüs genelinde) kıyaslanır.
* Metrekare başına en düşük tüketim yapan bina **100 puan**, en yüksek tüketim yapan bina **10 puan** alacak şekilde doğrusal ölçekleme (Min-Max Scaling) uygulanır ve tam sayıya yuvarlanıp `Buildings.efficiency_score` kolonuna yazılır.

### 4.3. Kurtarılan Bütçe (TL) Hesabı
* Teknik sorumlu anomaliyi kapatırken `saved_amount_tl` değerini girer; boş bırakılırsa sistem otomatik olarak `güncel fatura tutarı - son 6 aylık ortalama fatura tutarı` farkının pozitif değerini önerir.

---

## 5. Mobil Uyumlu (Responsive) Frontend Standardı

**Sorumlu:** Kardelen

Saha mühendisleri telefondan, yöneticiler bilgisayardan erişeceği için tüm ekranlar mobil öncelikli (mobile-first) tasarlanır.

### 5.1. Teknoloji ve Kurumsal Renk Paleti
* **CSS ve Grafikler:** Tailwind CSS (CDN) ve Chart.js (CDN).
* **Renk Paleti:**
  * Ana Lacivert (Menü / Başlık): `bg-slate-900` (`#0F172A`)
  * Vurgu Mavi (Ana Butonlar): `bg-sky-600` (`#0284C7`)
  * Verimlilik Yeşil (Normal / Yüksek Skor): `bg-emerald-500` (`#10B981`)
  * Uyarı Sarı (`WARNING`): `bg-amber-500` (`#F59E0B`)
  * Kritik Kırmızı (`CRITICAL`): `bg-red-500` (`#EF4444`)

### 5.2. Sayfa Yapısı (`frontend/`)
* `index.html` $\rightarrow$ Giriş (Login) sayfası
* `upload.html` $\rightarrow$ Yönetici (`ADMIN`) için Excel yükleme ve manuel fatura giriş formu
* `anomalies.html` $\rightarrow$ Teknik ekip (`ENGINEER`) için mobil uyumlu uyarı listesi ve "Müdahale Notu Gir / Kapat" modalı
* `dashboard.html` $\rightarrow$ Üst yönetim (`EXECUTIVE`) için 1–100 skor tablosu, kurtarılan TL kartı ve Chart.js grafikleri
* `js/config.js` $\rightarrow$ Ortak API adresi ve token yardımcı fonksiyonları

### 5.3. Teknik Arayüz Kuralları
* API adresi tek merkezde tanımlanır: `const API_BASE_URL = "http://127.0.0.1:8000/api/v1";`
* Oturum anahtarları: `localStorage.getItem("enerjiiz_token")` ve `localStorage.getItem("enerjiiz_role")`.
* Rol bazlı menü gizleme uygulanır (ör. `EXECUTIVE` rolü "Fatura Yükle" menüsünü görmez).
* Tüm veri tabloları mobilde taşmayı önlemek için `<div class="overflow-x-auto">` içine alınır.
* API hataları `detail` metni okunarak ekranda kırmızı Türkçe uyarı kutusuyla gösterilir.
