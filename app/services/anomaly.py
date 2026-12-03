"""Anomali tespit motoru (README §11, skills/anomali_ve_benchmarking_algoritmas_skilli.md).

Her yeni fatura, aynı sayacın önceki en fazla 6 dönemiyle karşılaştırılır.
İki bağımsız ölçüt kullanılır ve daha yüksek seviye seçilir:
  D = (X - mu) / mu * 100      (hareketli ortalamaya göre yüzde sapma)
  Z = (X - mu) / sigma         (örneklem standart sapmasına göre Z-Score)

Bu modül veritabanına dokunmaz; yalnızca sayılarla çalışır. Böylece
veritabanı olmadan test edilebilir.
"""

from dataclasses import dataclass
from statistics import mean, stdev
from typing import Optional, Sequence

NORMAL = "NORMAL"
WARNING = "WARNING"
CRITICAL = "CRITICAL"
INSUFFICIENT_DATA = "INSUFFICIENT_DATA"

WINDOW = 6                 # en fazla kaç geçmiş dönem kullanılır
MIN_PERIODS = 3            # bundan az geçmiş varsa analiz yapılmaz
DEV_WARNING = 15.0         # % sapma eşikleri  [VARSAYIM]
DEV_CRITICAL = 25.0
Z_WARNING = 1.5            # Z-Score eşikleri  [VARSAYIM]
Z_CRITICAL = 2.0
SIGMA_FLOOR_RATIO = 0.05   # sigma' = max(sigma, 0.05 * mu)  [VARSAYIM]

_RANK = {NORMAL: 0, WARNING: 1, CRITICAL: 2}


@dataclass(frozen=True)
class AnomalyResult:
    level: str                       # NORMAL, WARNING, CRITICAL, INSUFFICIENT_DATA
    deviation_pct: Optional[float]   # işaretli: + artış, - düşüş
    z_score: Optional[float]         # sigma = 0 ise None

    @property
    def is_anomaly(self) -> bool:
        """Anomalies tablosuna kayıt açılmalı mı?"""
        return self.level in (WARNING, CRITICAL)


def level_from_deviation(d: float) -> str:
    d = abs(d)
    if d >= DEV_CRITICAL:
        return CRITICAL
    if d >= DEV_WARNING:
        return WARNING
    return NORMAL


def level_from_z(z: Optional[float]) -> str:
    if z is None:
        return NORMAL
    z = abs(z)
    if z >= Z_CRITICAL:
        return CRITICAL
    if z >= Z_WARNING:
        return WARNING
    return NORMAL


def detect(current: float, history: Sequence[float]) -> AnomalyResult:
    """Güncel dönem tüketimini geçmiş dönemlerle karşılaştırır.

    history: aynı sayacın önceki dönem tüketimleri, eskiden yeniye sıralı
             (güncel dönem dahil DEĞİL).
    """
    if current < 0 or any(x < 0 for x in history):
        raise ValueError("Tüketim değeri negatif olamaz.")

    window = [float(x) for x in history[-WINDOW:]]
    if len(window) < MIN_PERIODS:
        return AnomalyResult(INSUFFICIENT_DATA, None, None)

    mu = mean(window)
    if mu == 0:
        # Yüzde sapma tanımsız: kullanım başlangıcı kabul edilir, anomali açılmaz.
        return AnomalyResult(NORMAL, None, None)

    # Eşik karşılaştırmasından önce yuvarlanır; böylece tam %15 gibi sınır
    # değerler kayan nokta hatası yüzünden yanlış tarafa düşmez.
    deviation = round((current - mu) / mu * 100, 2)

    sigma = stdev(window)  # örneklem standart sapması (n - 1)
    z: Optional[float] = None
    if sigma > 0:
        sigma = max(sigma, SIGMA_FLOOR_RATIO * mu)
        z = round((current - mu) / sigma, 2)

    level = max(level_from_deviation(deviation), level_from_z(z), key=_RANK.__getitem__)
    return AnomalyResult(level, deviation, z)
