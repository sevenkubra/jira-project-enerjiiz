from pydantic import BaseModel


class KpiOverviewResponse(BaseModel):
    total_consumption: float
    total_cost_tl: float
    total_saved_amount_tl: float
    open_anomalies_count: int
    closed_anomalies_count: int


class BuildingKpiItem(BaseModel):
    building_id: int
    building_name: str
    total_consumption: float
    total_cost_tl: float
    saved_amount_tl: float
    efficiency_score: int | None = None


class ResourceKpiItem(BaseModel):
    resource_type: str
    total_consumption: float
    total_cost_tl: float