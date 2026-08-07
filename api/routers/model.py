from fastapi import APIRouter, Depends
from api import repo
from api.auth import require
from api.models import PropertyIn, PredictionOut

router = APIRouter(tags=["model"])

@router.get("/model/metrics")
def metrics(user=Depends(require("analyst", "broker", "client", "readonly"))):
    return repo.model_run()

@router.post("/predict", response_model=PredictionOut)
def predict(prop: PropertyIn, user=Depends(require("analyst", "broker"))):
    from ml.predict import predict_one
    return PredictionOut(predicted_cap=round(predict_one(prop.model_dump()), 3))


@router.get("/model/explain")
def model_explain(user=Depends(require("analyst", "broker", "client", "readonly"))):
    from ml.explain import load_importances
    return {"global_importances": load_importances()}


@router.get("/deals/{deal_id}/explain")
def deal_explain(deal_id: str, user=Depends(require("analyst", "broker"))):
    from ml.predict import load
    from ml.explain import local_explanation
    df = repo.deals()
    row = df[df.deal_id == deal_id]
    if row.empty:
        return {"error": "deal not found"}
    bg = df.sample(min(400, len(df)), random_state=1)
    return local_explanation(load(), row.iloc[0].to_dict(), bg)
