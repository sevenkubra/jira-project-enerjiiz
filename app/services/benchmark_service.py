"""Veritabanındaki faturalardan bina verimlilik puanlarını hesaplayıp kaydeder.

Hesaplama mantığı benchmarking.py içindedir (veritabanına dokunmaz).
Bu modül yalnızca veriyi okur, benchmarking.calculate_benchmarks'a verir ve
sonucu Buildings.efficiency_score alanına yazar.
"""

from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.building import Building
from app.models.invoice import Invoice
from app.models.meter import Meter
from app.services.benchmarking import PERIOD_MONTHS, BuildingResourceInput, calculate_benchmarks


def recalculate_efficiency_scores(db: Session) -> dict[int, int | None]:
    """Tüm binaların efficiency_score değerini son 12 aylık faturalara göre günceller.

    Dönüş: {building_id: efficiency_score}
    """
    periods = sorted(db.scalars(select(Invoice.billing_period).distinct()).all())
    window = set(periods[-PERIOD_MONTHS:])

    # (building_id, resource_type) -> {billing_period: tüketim}
    monthly: dict[tuple[int, str], dict[str, float]] = defaultdict(dict)
    cost_by_resource: dict[str, float] = defaultdict(float)

    rows = db.execute(
        select(
            Meter.building_id,
            Meter.resource_type,
            Invoice.billing_period,
            func.sum(Invoice.consumption_amount),
            func.sum(Invoice.total_cost_tl),
        )
        .join(Invoice, Invoice.meter_id == Meter.meter_id)
        .group_by(Meter.building_id, Meter.resource_type, Invoice.billing_period)
    ).all()

    for building_id, resource_type, period, consumption, cost in rows:
        if period not in window:
            continue
        monthly[(building_id, resource_type)][period] = float(consumption or 0)
        cost_by_resource[resource_type] += float(cost or 0)

    buildings = {b.building_id: b for b in db.scalars(select(Building)).all()}
    items = [
        BuildingResourceInput(
            building_id=building_id,
            building_type=buildings[building_id].building_type,
            resource_type=resource_type,
            area_sqm=float(buildings[building_id].area_sqm),
            occupant_count=buildings[building_id].occupant_count,
            monthly_consumption=[values[p] for p in sorted(values)],
        )
        for (building_id, resource_type), values in monthly.items()
        if building_id in buildings
    ]

    scores = {b.building_id: b.efficiency_score for b in calculate_benchmarks(items, cost_by_resource)}
    for building_id, building in buildings.items():
        building.efficiency_score = scores.get(building_id)
    db.commit()
    return {bid: scores.get(bid) for bid in buildings}
