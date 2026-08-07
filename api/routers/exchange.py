from datetime import date
from fastapi import APIRouter, Depends
from api import repo
from api.auth import require
from api.models import RelinquishedIn
from ml.exchange_1031 import match

router = APIRouter(prefix="/exchange", tags=["1031"])

@router.post("/1031/match")
def match_1031(rel: RelinquishedIn, user=Depends(require("analyst", "broker", "client"))):
    cand = repo.predictions()
    if cand.empty:
        return {"error": "no scored listings available"}
    return match(rel.model_dump(exclude={"sale_date", "top", "full_deferral"}),
                 cand, date.fromisoformat(rel.sale_date),
                 top=rel.top, full_deferral=rel.full_deferral)
