# Enerjiİz — Ortak Proje ve Kodlama Anayasası

Bu dosya, 4 kişilik **Enerjiİz** ekibinin (**Kübra, Yağmur, Ilgın, Kardelen**) ve kullanılan tüm yapay zeka asistanlarının uyması gereken temel kuralları belirler. Uzmanlık alanlarına ait detaylı sözleşmeler `skills/` klasöründe yer alır.

## 1. Teknoloji Yığını
* **Backend:** Python 3.11+, FastAPI, SQLAlchemy, pyodbc, Pandas, NumPy, Pydantic v2
* **Veritabanı:** Microsoft SQL Server (MS SQL)
* **Frontend:** Mobil uyumlu (Responsive) HTML5, Tailwind CSS (CDN), Vanilla JavaScript, Chart.js
* **Kimlik Doğrulama:** JWT (`ADMIN`, `ENGINEER`, `EXECUTIVE`)

## 2. Çalıştırma ve Geliştirme Komutları
```bash
# Sanal ortam oluşturma ve aktifleştirme
python -m venv venv
source venv/bin/activate      # macOS / Linux
venv\Scripts\activate         # Windows

# Bağımlılıkları yükleme
pip install -r requirements.txt

# Ortam değişkenleri ve demo verisi (SQLite: enerji.db)
cp .env.example .env
python -m scripts.seed_demo

# FastAPI geliştirme sunucusunu başlatma (main.py ana klasörde)
uvicorn main:app --reload
```
* **Swagger API Dokümantasyonu:** `http://127.0.0.1:8000/docs`
* **Veritabanı Kurulumu:** MS SQL üzerinde `database/schema.sql` dosyası çalıştırılır.

## 3. Klasör Sahipliği (Çakışma Kilidi)
Aynı dosyada çakışma (merge conflict) olmaması için herkes yalnızca kendi klasöründe çalışır:
* `database/` $\rightarrow$ **Ilgın & Kübra** (`schema.sql`, `seed.xlsx`, analitik SQL sorguları)
* `app/services/` $\rightarrow$ **Kübra** (Anomali tespiti ve 1–100 benchmarking algoritması)
* `app/routers/` ve `app/schemas/` $\rightarrow$ **Yağmur** (FastAPI endpoint'leri ve Pydantic modelleri)
* `frontend/` $\rightarrow$ **Kardelen** (Mobil uyumlu HTML, CSS, JS ekranları)

## 4. Dil, İsimlendirme ve Kesin Yasaklar (Guardrails)
* **İsimlendirme:** Kod, değişken, tablo ve kolon adları **İngilizce** (`snake_case` Python/JSON için, `PascalCase` MS SQL tablo adları için); arayüz metinleri ve hata mesajları **Türkçe** yazılır.
* **Tarih Formatı:** Fatura dönemleri her zaman `YYYY-MM` (ör. `2026-11`), tarih damgaları ISO-8601 formatındadır.
* **Gizlilik:** `DATABASE_URL` ve `SECRET_KEY` koda gömülmez, sadece `.env` dosyasından okunur. `.env` asla GitHub'a yüklenmez.
* **Ana Dal Koruması:** `main` dalına doğrudan `git push` yasaktır.
* **Sade Frontend:** React, Vue, Angular veya npm build araçları eklenmez; yalnızca HTML5 + Tailwind CSS CDN + Vanilla JS + Chart.js kullanılır.
* **İş Mantığı Ayrımı:** Anomali ve puanlama hesaplamaları `app/routers/` içine değil, `app/services/` içine yazılır.

## 5. Görev Bazlı Skill Dosyaları (`skills/`)
Kod yazarken kendi alanınıza uygun skill dosyasını referans alın:
* `skills/git-jira-workflow.md` — Branch, commit, Pull Request ve Jira akışı (Tüm Ekip)
* `skills/db-sql-contract.md` — MS SQL 5 tablo şeması ve Excel sütun sözleşmesi (Kübra, Ilgın, Yağmur)
* `skills/api-contract.md` — FastAPI endpoint adresleri ve JSON şemaları (Yağmur, Kardelen, Kübra)
* `skills/anomaly-benchmark.md` — Z-Score anomali eşikleri ve 1–100 puanlama matematiği (Kübra, Ilgın)
* `skills/frontend-mobile.md` — Mobil tasarım, kurumsal renk paleti ve API bağlantısı (Kardelen)
