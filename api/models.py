from pydantic import BaseModel
from typing import Optional

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class PropertyIn(BaseModel):
    tenant_id: str = "dollar-general"
    sector: str
    credit_tier: str
    lease_type: str = "NNN"
    state: str
    credit_rating_num: int = 9
    is_public: bool = True
    remaining_term_years: float = 10
    escalation_pct: float = 1.5
    building_sf: int = 3000
    lot_sf: int = 12000
    year_built: int = 2015
    rent_psf: float = 40
    noi: float = 120000
    lat: float = 32.78
    lng: float = -96.80
    ta_population: int = 120000
    ta_median_income: int = 72000
    traffic_count: int = 22000
    treasury_10y: float = 4.62

class PredictionOut(BaseModel):
    predicted_cap: float
    note: str = "Fair cap rate from tenant credit, remaining term, sector, location & rates."


class RelinquishedIn(BaseModel):
    price: float
    sector: str
    state: str
    tenant_id: str = ""
    sale_date: str = "2026-07-01"   # ISO; drives 45/180-day deadlines
    top: int = 10
    full_deferral: bool = True
