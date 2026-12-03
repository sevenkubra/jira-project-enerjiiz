"""app/services/anomaly.py için birim testleri (README §11 ve §26)."""

import pytest

from app.services.anomaly import (
    CRITICAL,
    INSUFFICIENT_DATA,
    NORMAL,
    WARNING,
    detect,
    level_from_deviation,
    level_from_z,
)

STABIL = [100, 102, 98, 101, 99, 100]   # ortalama 100, çok az dalgalanma
SABIT = [100, 100, 100, 100, 100, 100]  # sigma = 0


# --- README'deki örnek senaryolar -------------------------------------------

def test_su_kacagi_kritik():
    # README §11.7 elle doğrulama örneği: D = +60, sigma' = 5, Z = 12
    r = detect(160, STABIL)
    assert r.level == CRITICAL
    assert r.deviation_pct == 60.0
    assert r.z_score == 12.0
    assert r.is_anomaly


def test_dusus_yonlu_anomali():
    r = detect(30, STABIL)
    assert r.level == CRITICAL
    assert r.deviation_pct < 0


def test_normal_tuketim_kayit_acmaz():
    r = detect(100, STABIL)
    assert r.level == NORMAL
    assert not r.is_anomaly


# --- Sınır durumlar (README §11.5) -----------------------------------------

def test_yetersiz_gecmis():
    r = detect(100, [90, 95])
    assert r.level == INSUFFICIENT_DATA
    assert r.deviation_pct is None and r.z_score is None
    assert not r.is_anomaly


def test_tam_uc_donem_yeterli():
    assert detect(100, [100, 100, 100]).level != INSUFFICIENT_DATA


def test_sifir_standart_sapma_z_null_olur():
    r = detect(100, SABIT)
    assert r.z_score is None
    assert r.level == NORMAL


def test_sifir_sapmada_karar_yuzdeye_gore():
    r = detect(130, SABIT)
    assert r.z_score is None
    assert r.level == CRITICAL


def test_sifir_ortalama_anomali_acmaz():
    r = detect(50, [0, 0, 0])
    assert r.level == NORMAL
    assert r.deviation_pct is None


def test_en_fazla_son_alti_donem_kullanilir():
    # Eski, çok yüksek değerler pencerenin dışında kalmalı.
    eski = [1000, 1000, 1000]
    assert detect(100, eski + STABIL) == detect(100, STABIL)


def test_kucuk_sigma_alt_siniri():
    # sigma ~ 0.82 ama alt sınır 0.05 * 100 = 5 olur: Z = 10 / 5 = 2.0
    r = detect(110, [99, 100, 101, 100, 99, 101])
    assert r.z_score == 2.0


def test_negatif_tuketim_reddedilir():
    with pytest.raises(ValueError):
        detect(-1, STABIL)
    with pytest.raises(ValueError):
        detect(100, [100, -5, 100])


# --- Eşik sınırları (tam %15, tam %25, tam Z = 1.5 / 2.0) ------------------

@pytest.mark.parametrize(
    "d, beklenen",
    [
        (14.99, NORMAL),
        (15.0, WARNING),
        (24.99, WARNING),
        (25.0, CRITICAL),
        (-15.0, WARNING),
        (-25.0, CRITICAL),
    ],
)
def test_sapma_esikleri(d, beklenen):
    assert level_from_deviation(d) == beklenen


@pytest.mark.parametrize(
    "z, beklenen",
    [
        (None, NORMAL),
        (1.49, NORMAL),
        (1.5, WARNING),
        (1.99, WARNING),
        (2.0, CRITICAL),
        (-2.0, CRITICAL),
    ],
)
def test_z_esikleri(z, beklenen):
    assert level_from_z(z) == beklenen


def test_tam_yuzde_15_sapma_warning():
    # Kayan nokta hatası tam %15'i NORMAL'e düşürmemeli.
    assert detect(115, SABIT).level == WARNING


def test_tam_yuzde_25_sapma_critical():
    assert detect(125, SABIT).level == CRITICAL


# --- İki ölçütün birleşimi: daha yüksek seviye kazanır ---------------------

def test_z_kritik_sapma_normal_ise_kritik():
    # Sapma sadece %10 ama tüketim çok istikrarlı olduğu için Z = 2.0.
    r = detect(110, [99, 100, 101, 100, 99, 101])
    assert level_from_deviation(r.deviation_pct) == NORMAL
    assert r.level == CRITICAL


def test_dalgali_binada_ayni_artis_dusuk_z():
    # Aynı %20 artış, dalgalı bir binada Z'yi düşük tutar; karar sapmadan gelir.
    r = detect(120, [70, 130, 80, 120, 90, 110])
    assert abs(r.z_score) < 1.5
    assert r.level == WARNING
