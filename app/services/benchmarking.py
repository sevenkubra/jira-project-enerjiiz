"""Bina kıyaslama ve 1–100 verimlilik puanı motoru (README §12,
skills/anomali_ve_benchmarking_algoritmas_skilli.md).

Adımlar:
  1. Her bina ve kaynak türü için yıllık tüketim bulunur (son 12 ay;
     3–11 ay veri varsa aylık ortalama x 12; 3 aydan az ise puanlanmaz).
  2. Alan başına yoğunluk:  I = yıllık tüketim / area_sqm
     Kişi başına tüketim (tamamlayıcı gösterge): P = yıllık tüketim / occupant_count
  3. Aynı building_type + resource_type grubundaki binalar yoğunluğa göre
     küçükten büyüğe sıralanır (eşitlere ortalama sıra) ve
        S = 1 + 99 * (N - r) / (N - 1)
     ile puanlanır. En verimli 100, en verimsiz 1 alır. N < 3 ise puan yok.
  4. Genel puan (Buildings.efficiency_score), kaynak puanlarının kaynak
     ağırlıklarıyla ağırlıklı ortalamasının yuvarlanmışıdır. Ağırlık,
     kurumun son 12 aylık toplam fatura tutarındaki kaynak payıdır.
     Farklı birimdeki tüketimler hiçbir aşamada birbirine toplanmaz.

Bu modül, anomaly.py gibi veritabanına dokunmaz; yalnızca sayılarla çalışır.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Iterable, Mapping, Optional, Sequence

PERIOD_MONTHS = 12        # yıllık değerlendirme penceresi
MIN_MONTHS = 3            # bundan az aylık veri varsa bina puanlanmaz
MIN_GROUP_SIZE = 3        # kategori+kaynak grubunda en az bu kadar bina gerekir  [VARSAYIM]
MIN_SCORE = 1
MAX_SCORE = 100


@dataclass(frozen=True)
class BuildingResourceInput:
    """Bir binanın tek bir kaynak türündeki tüketim verisi."""

    building_id: int
    building_type: str               # EGITIM, KUTUPHANE, YEMEKHANE, IDARI
    resource_type: str               # ELECTRICITY, WATER, GAS
    area_sqm: float
    occupant_count: int
    monthly_consumption: Sequence[float]   # eskiden yeniye sıralı aylık tüketimler


@dataclass(frozen=True)
class ResourceScore:
    building_id: int
    building_type: str
    resource_type: str
    annual_consumption: Optional[float]   # yıllıklandırılmış tüketim
    intensity: Optional[float]            # birim / m² · yıl
    per_occupant: Optional[float]         # birim / kişi · yıl (occupant_count = 0 ise None)
    rank: Optional[float]                 # 1 = en verimli
    group_size: int                       # aynı kategori+kaynaktaki puanlanabilir bina sayısı
    score: Optional[float]                # 1–100, puanlanamıyorsa None


@dataclass
class BuildingBenchmark:
    building_id: int
    building_type: str
    efficiency_score: Optional[int]       # Buildings.efficiency_score'a yazılacak değer
    resources: list[ResourceScore] = field(default_factory=list)


# --------------------------------------------------------------------------- #
# Yardımcı hesaplar
# --------------------------------------------------------------------------- #

def annualize(monthly: Sequence[float]) -> Optional[float]:
    """Aylık tüketimlerden yıllık tüketimi bulur.

    12 veya daha fazla ay varsa son 12 ay toplanır; 3–11 ay varsa
    aylık ortalama x 12 alınır; 3 aydan az ise None döner.
    """
    if any(x < 0 for x in monthly):
        raise ValueError("Tüketim değeri negatif olamaz.")
    window = [float(x) for x in monthly[-PERIOD_MONTHS:]]
    if len(window) < MIN_MONTHS:
        return None
    if len(window) == PERIOD_MONTHS:
        return sum(window)
    return sum(window) / len(window) * PERIOD_MONTHS


def average_ranks(values: Sequence[float]) -> list[float]:
    """Küçükten büyüğe sıra verir (1'den başlar); eşit değerlere ortalama sıra."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1          # i..j konumlarının ortalama sırası
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def rank_to_score(rank: float, n: int) -> float:
    """S = 1 + 99 * (N - r) / (N - 1)"""
    if n < 2:
        raise ValueError("Puanlama için en az 2 bina gerekir.")
    return MIN_SCORE + (MAX_SCORE - MIN_SCORE) * (n - rank) / (n - 1)


def resource_weights(cost_by_resource: Mapping[str, float]) -> dict[str, float]:
    """Kurumun son 12 aylık kaynak bazlı fatura tutarlarından ağırlık (pay) üretir.

    Toplam 0 ise tüm kaynaklara eşit ağırlık verilir.
    """
    if any(v < 0 for v in cost_by_resource.values()):
        raise ValueError("Fatura tutarı negatif olamaz.")
    total = sum(cost_by_resource.values())
    if not cost_by_resource:
        return {}
    if total == 0:
        return {k: 1 / len(cost_by_resource) for k in cost_by_resource}
    return {k: v / total for k, v in cost_by_resource.items()}


def round_half_up(x: float) -> int:
    """Python'un round() fonksiyonu 50.5'i 50'ye yuvarlar (banker's rounding);
    puanlarda alışılmış yuvarlama (50.5 -> 51) kullanılır."""
    return int(x + 0.5)


def overall_score(
    scores: Mapping[str, Optional[float]], weights: Mapping[str, float]
) -> Optional[int]:
    """Kaynak puanlarının ağırlıklı ortalaması, yuvarlanmış ve 1–100'e sınırlanmış.

    Puanı None olan kaynaklar hesaba katılmaz. Ağırlığı tanımsız kaynaklar
    için ağırlık 0 kabul edilir; puanlanabilen kaynakların ağırlık toplamı 0
    ise bu kaynaklara eşit ağırlık verilir.
    """
    usable = {k: s for k, s in scores.items() if s is not None}
    if not usable:
        return None
    w = {k: weights.get(k, 0.0) for k in usable}
    total_w = sum(w.values())
    if total_w == 0:
        w = {k: 1.0 for k in usable}
        total_w = float(len(usable))
    avg = sum(usable[k] * w[k] for k in usable) / total_w
    return max(MIN_SCORE, min(MAX_SCORE, round_half_up(avg)))


# --------------------------------------------------------------------------- #
# Ana fonksiyon
# --------------------------------------------------------------------------- #

def calculate_resource_scores(items: Iterable[BuildingResourceInput]) -> list[ResourceScore]:
    """Her bina–kaynak çifti için yoğunluk, sıra ve 1–100 kaynak puanını hesaplar."""
    rows = list(items)
    prepared: list[tuple[BuildingResourceInput, Optional[float], Optional[float], Optional[float]]] = []
    for it in rows:
        if it.area_sqm <= 0:
            raise ValueError(f"building_id={it.building_id}: area_sqm sıfırdan büyük olmalı.")
        if it.occupant_count < 0:
            raise ValueError(f"building_id={it.building_id}: occupant_count negatif olamaz.")
        annual = annualize(it.monthly_consumption)
        intensity = annual / it.area_sqm if annual is not None else None
        per_occ = (
            annual / it.occupant_count
            if annual is not None and it.occupant_count > 0
            else None
        )
        prepared.append((it, annual, intensity, per_occ))

    # Yalnızca puanlanabilir (yoğunluğu hesaplanan) kayıtlar gruplanır.
    groups: dict[tuple[str, str], list[int]] = defaultdict(list)
    for idx, (it, _, intensity, _) in enumerate(prepared):
        if intensity is not None:
            groups[(it.building_type, it.resource_type)].append(idx)

    rank_of: dict[int, float] = {}
    size_of: dict[int, int] = {}
    for idxs in groups.values():
        ranks = average_ranks([prepared[i][2] for i in idxs])
        for i, r in zip(idxs, ranks):
            rank_of[i] = r
            size_of[i] = len(idxs)

    results = []
    for idx, (it, annual, intensity, per_occ) in enumerate(prepared):
        n = size_of.get(idx, 0)
        rank = rank_of.get(idx)
        score = (
            round(rank_to_score(rank, n), 2)
            if rank is not None and n >= MIN_GROUP_SIZE
            else None
        )
        results.append(
            ResourceScore(
                building_id=it.building_id,
                building_type=it.building_type,
                resource_type=it.resource_type,
                annual_consumption=annual,
                intensity=intensity,
                per_occupant=per_occ,
                rank=rank,
                group_size=n,
                score=score,
            )
        )
    return results


def calculate_benchmarks(
    items: Iterable[BuildingResourceInput],
    cost_by_resource: Mapping[str, float],
) -> list[BuildingBenchmark]:
    """Tüm binalar için kaynak puanlarını ve genel efficiency_score'u hesaplar.

    items:            her bina–kaynak çifti için bir BuildingResourceInput
    cost_by_resource: kurumun son 12 aylık toplam fatura tutarı, kaynak bazında
                      (ör. {"ELECTRICITY": 900000, "WATER": 150000, "GAS": 450000})
    """
    weights = resource_weights(cost_by_resource)
    per_building: dict[int, BuildingBenchmark] = {}
    for rs in calculate_resource_scores(items):
        bb = per_building.setdefault(
            rs.building_id, BuildingBenchmark(rs.building_id, rs.building_type, None)
        )
        bb.resources.append(rs)

    for bb in per_building.values():
        bb.efficiency_score = overall_score(
            {r.resource_type: r.score for r in bb.resources}, weights
        )
    return sorted(per_building.values(), key=lambda b: b.building_id)
