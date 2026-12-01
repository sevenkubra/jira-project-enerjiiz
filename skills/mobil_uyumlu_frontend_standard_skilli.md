# Skill: Mobil Uyumlu (Responsive) Frontend Standardı

**Sorumlu:** Kardelen

Saha mühendisleri telefondan, yöneticiler bilgisayardan erişeceği için tüm ekranlar mobil öncelikli (mobile-first) tasarlanır.

## 1. Teknoloji ve Kurumsal Renk Paleti
* **CSS ve Grafikler:** Tailwind CSS (CDN) ve Chart.js (CDN).
* **Renk Paleti:**
  * Ana Lacivert (Menü / Başlık): `bg-slate-900` (`#0F172A`)
  * Vurgu Mavi (Ana Butonlar): `bg-sky-600` (`#0284C7`)
  * Verimlilik Yeşil (Normal / Yüksek Skor): `bg-emerald-500` (`#10B981`)
  * Uyarı Sarı (`WARNING`): `bg-amber-500` (`#F59E0B`)
  * Kritik Kırmızı (`CRITICAL`): `bg-red-500` (`#EF4444`)

## 2. Sayfa Yapısı (`frontend/`)
* `index.html` $\rightarrow$ Giriş (Login) sayfası
* `upload.html` $\rightarrow$ Yönetici (`ADMIN`) için Excel yükleme ve manuel fatura giriş formu
* `anomalies.html` $\rightarrow$ Teknik ekip (`ENGINEER`) için mobil uyumlu uyarı listesi ve "Müdahale Notu Gir / Kapat" modalı
* `dashboard.html` $\rightarrow$ Üst yönetim (`EXECUTIVE`) için 1–100 skor tablosu, kurtarılan TL kartı ve Chart.js grafikleri
* `js/config.js` $\rightarrow$ Ortak API adresi ve token yardımcı fonksiyonları

## 3. Teknik Arayüz Kuralları
* API adresi tek merkezde tanımlanır: `const API_BASE_URL = "http://127.0.0.1:8000/api/v1";`
* Oturum anahtarları: `localStorage.getItem("enerjiiz_token")` ve `localStorage.getItem("enerjiiz_role")`.
* Rol bazlı menü gizleme uygulanır (ör. `EXECUTIVE` rolü "Fatura Yükle" menüsünü görmez).
* Tüm veri tabloları mobilde taşmayı önlemek için `<div class="overflow-x-auto">` içine alınır.
* API hataları `detail` metni okunarak ekranda kırmızı Türkçe uyarı kutusuyla gösterilir.