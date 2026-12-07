"""app/services/benchmarking.py için birim testleri (README §12)."""

import pytest

from app.services.benchmarking import (
    BuildingResourceInput,
    annualize,
    average_ranks,
    calculate_benchmarks,
    calculate_resource_scores,
    overall_score,
    rank_to_score,
    resource_weights,
    round_half_up,
)


def _bina(bid, yogunluk, tip="EGITIM", kaynak="ELECTRICITY", alan=1000, kisi=100, ay=12):
    """Yıllık yoğunluğu `yogunluk` olacak şekilde eşit aylık tüketim üretir."""
    aylik = yogunluk * alan / 12
    return BuildingResourceInput(bid, tip, kaynak, alan, kisi, [aylik] * ay)


# --- README §12.6 örneği -----------------------------------------------------

def test_readme_ornegi():
    # EGITIM, elektrik yoğunlukları: B1=48, B2=62, B3=55, B4=90, B5=71
    girdi = [_bina(1, 48), _bina(2, 62), _bina(3, 55), _bina(4, 90), _bina(5, 71)]
    puan = {r.building_id: r.score for r in calculate_resource_scores(girdi)}
    assert puan == {1: 100.0, 3: 75.25, 2: 50.5, 5: 25.75, 4: 1.0}


def test_en_verimli_100_en_verimsiz_1():
    assert rank_to_score(1, 4) == 100
    assert rank_to_score(4, 4) == 1


# --- Yıllıklandırma (README §12.2) ------------------------------------------

def test_tam_12_ay_toplanir():
    assert annualize([10] * 12) == 120


def test_12_aydan_fazlasinda_son_12_ay():
    assert annualize([1000] * 3 + [10] * 12) == 120


def test_eksik_ay_yilliklandirilir():
    assert annualize([10, 20, 30]) == pytest.approx(240)  # ort. 20 x 12


def test_3_aydan_az_puanlanmaz():
    assert annualize([10, 20]) is None


def test_negatif_tuketim_reddedilir():
    with pytest.raises(ValueError):
        annualize([10, -1, 10])


# --- Sıralama ve eşitlik -----------------------------------------------------

def test_esitlere_ortalama_sira():
    assert average_ranks([5, 3, 5, 1]) == [3.5, 2.0, 3.5, 1.0]


def test_hepsi_esitse_orta_puan():
    girdi = [_bina(i, 50) for i in range(1, 5)]
    assert {r.score for r in calculate_resource_scores(girdi)} == {50.5}


# --- Kategori ve kaynak ayrımı (README §12.1, §12.3) -------------------------

def test_farkli_kategoriler_birbiriyle_kiyaslanmaz():
    girdi = [
        _bina(1, 10), _bina(2, 20), _bina(3, 30),
        _bina(4, 500, tip="YEMEKHANE"), _bina(5, 600, tip="YEMEKHANE"),
        _bina(6, 700, tip="YEMEKHANE"),
    ]
    puan = {r.building_id: r.score for r in calculate_resource_scores(girdi)}
    assert puan[1] == 100 and puan[4] == 100   # her kategorinin en iyisi 100


def test_farkli_kaynaklar_ayri_puanlanir():
    girdi = [
        _bina(1, 10), _bina(2, 20), _bina(3, 30),
        _bina(1, 3, kaynak="WATER"), _bina(2, 2, kaynak="WATER"), _bina(3, 1, kaynak="WATER"),
    ]
    puan = {(r.building_id, r.resource_type): r.score for r in calculate_resource_scores(girdi)}
    assert puan[(1, "ELECTRICITY")] == 100 and puan[(1, "WATER")] == 1


def test_grup_3_binadan_kucukse_puan_yok():
    girdi = [_bina(1, 10, tip="KUTUPHANE"), _bina(2, 20, tip="KUTUPHANE")]
    sonuc = calculate_resource_scores(girdi)
    assert all(r.score is None for r in sonuc)
    assert all(r.group_size == 2 for r in sonuc)


def test_yetersiz_veri_olan_bina_grubu_buyutmez():
    girdi = [_bina(1, 10), _bina(2, 20), _bina(3, 30, ay=2)]
    sonuc = {r.building_id: r for r in calculate_resource_scores(girdi)}
    assert sonuc[3].score is None and sonuc[3].intensity is None
    assert sonuc[1].group_size == 2 and sonuc[1].score is None


# --- Kişi başı gösterge ------------------------------------------------------

def test_kisi_basi_tuketim():
    r = calculate_resource_scores([_bina(1, 12, alan=1000, kisi=40)])[0]
    assert r.per_occupant == pytest.approx(12 * 1000 / 40)


def test_kisi_sayisi_sifirsa_kisi_basi_none():
    r = calculate_resource_scores([_bina(1, 12, kisi=0)])[0]
    assert r.per_occupant is None


def test_gecersiz_alan_reddedilir():
    with pytest.raises(ValueError):
        calculate_resource_scores([_bina(1, 10, alan=0)])


# --- Genel puan (README §12.5) ----------------------------------------------

def test_agirliklar_fatura_payindan():
    w = resource_weights({"ELECTRICITY": 600, "WATER": 100, "GAS": 300})
    assert w == pytest.approx({"ELECTRICITY": 0.6, "WATER": 0.1, "GAS": 0.3})


def test_agirlikli_ortalama_ve_yuvarlama():
    w = {"ELECTRICITY": 0.75, "WATER": 0.25}
    # 0.75*100 + 0.25*1 = 75.25 -> 75
    assert overall_score({"ELECTRICITY": 100, "WATER": 1}, w) == 75


def test_yarim_yukari_yuvarlanir():
    assert round_half_up(50.5) == 51


def test_dogalgazi_olmayan_bina_kalan_kaynaklardan_puanlanir():
    w = {"ELECTRICITY": 0.5, "WATER": 0.2, "GAS": 0.3}
    # GAS yok: (0.5*80 + 0.2*10) / 0.7 = 60
    assert overall_score({"ELECTRICITY": 80, "WATER": 10}, w) == 60


def test_hic_puan_yoksa_none():
    assert overall_score({"ELECTRICITY": None}, {"ELECTRICITY": 1}) is None


def test_calculate_benchmarks_uctan_uca():
    girdi = [
        _bina(1, 10), _bina(2, 20), _bina(3, 30),
        _bina(1, 1, kaynak="WATER"), _bina(2, 2, kaynak="WATER"), _bina(3, 3, kaynak="WATER"),
    ]
    sonuc = calculate_benchmarks(girdi, {"ELECTRICITY": 800, "WATER": 200})
    skor = {b.building_id: b.efficiency_score for b in sonuc}
    assert skor == {1: 100, 2: 51, 3: 1}
    assert all(1 <= s <= 100 for s in skor.values())
    assert len(sonuc[0].resources) == 2
