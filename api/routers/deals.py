from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from api import repo
from api.auth import require

router = APIRouter(prefix="/deals", tags=["deals"])

@router.get("")
def screen_deals(
    sector: Optional[str] = None,
    state: Optional[str] = None,
    credit_tier: Optional[str] = None,
    min_residual_bps: Optional[float] = Query(None, description="only deals >= this mispricing (bps)"),
    limit: int = 100,
    user=Depends(require("analyst", "broker", "client", "readonly")),
):
    df = repo.predictions()
    if df.empty:
        return {"count": 0, "deals": []}
    if sector: df = df[df.sector == sector]
    if state: df = df[df.state == state]
    if credit_tier: df = df[df.credit_tier == credit_tier]
    if min_residual_bps is not None: df = df[df.residual_bps >= min_residual_bps]
    df = df.sort_values("mispricing_rank").head(limit)
    return {"count": len(df), "deals": df.to_dict(orient="records")}

@router.get("/{deal_id}/prediction")
def deal_prediction(deal_id: str, user=Depends(require("analyst", "broker", "client", "readonly"))):
    df = repo.predictions()
    row = df[df.deal_id == deal_id]
    if row.empty:
        raise HTTPException(404, "deal not found or not scored")
    return row.iloc[0].to_dict()

@router.get("/map/geojson")
def deals_geojson(user=Depends(require("analyst", "broker", "client", "readonly"))):
    df = repo.predictions()
    feats = [{
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [r.lng, r.lat]},
        "properties": {k: getattr(r, k) for k in
                       ["deal_id","tenant_name","sector","credit_tier","cap_rate",
                        "predicted_cap","residual_bps","signal","price","metro",
                        "state","remaining_term_years"]},
    } for r in df.itertuples()]
    return {"type": "FeatureCollection", "features": feats}
