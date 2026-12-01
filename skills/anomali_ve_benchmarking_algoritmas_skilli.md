# Skill: Anomali Tespiti ve 1–100 Benchmarking Algoritması

**Sorumlu:** Kübra, Ilgın

`app/services/` altındaki analiz fonksiyonları ve Ilgın'ın SQL rapor sorguları bu matematiksel kurallara uymalıdır.

## 1. İstatistiksel Anomali Tespiti
Yeni fatura kaydedildiğinde aynı `meter_id` için önceki dönemlere ait (en fazla son 6 ay) tüketim değerleri çekilir. Ortalama ($\mu$) ve standart sapma ($\sigma$) hesaplanır:

$$\text{deviation\_percentage} = \frac{X - \mu}{\mu} \times 100, \qquad Z = \frac{X - \mu}{\sigma}$$

* **Yetersiz Veri Kuralı:** Önceki dönem sayısı 3'ten küçükse veya $\sigma = 0$ ise `z_score = 0.0` atanır ve karar yalnızca `deviation_percentage` üzerinden verilir.

### Eşik Değerleri
* **Normal:** Sapma %15'in altında ve $Z < 1.5$ $\rightarrow$ `Anomalies` tablosuna kayıt açılmaz.
* **Sarı Bayrak (`WARNING`):** $15 \le \text{sapma} < 25$ veya $1.5 \le Z < 2.0$ $\rightarrow$ `severity = "WARNING"`, `status = "OPEN"`.
* **Kırmızı Bayrak (`CRITICAL`):** $\text{sapma} \ge 25$ veya $Z \ge 2.0$ $\rightarrow$ `severity = "CRITICAL"`, `status = "OPEN"`.

## 2. Benchmarking (1–100 Verimlilik Puanı)
* Her binanın son dönem toplam tüketimi kapalı alanına bölünür: $\text{EUI} = \frac{\text{consumption\_amount}}{\text{area\_sqm}}$.
* Binalar `building_type` kategorisine göre kendi içinde (kategoride tek bina varsa kampüs genelinde) kıyaslanır.
* Metrekare başına en düşük tüketim yapan bina **100 puan**, en yüksek tüketim yapan bina **10 puan** alacak şekilde doğrusal ölçekleme (Min-Max Scaling) uygulanır ve tam sayıya yuvarlanıp `Buildings.efficiency_score` kolonuna yazılır.

## 3. Kurtarılan Bütçe (TL) Hesabı
* Teknik sorumlu anomaliyi kapatırken `saved_amount_tl` değerini girer; boş bırakılırsa sistem otomatik olarak `güncel fatura tutarı - son 6 aylık ortalama fatura tutarı` farkının pozitif değerini önerir.