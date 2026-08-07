.PHONY: install data train validate api test up
install:   ; pip install -r requirements.txt
data:      ; python -m etl.pipeline
train:     ; python -m ml.train
validate:  ; python -m etl.validation data/deals.csv
api:       ; uvicorn api.main:app --reload
test:      ; pytest -q
up:        ; docker compose up --build
demo: data train test   ## generate -> train -> test end to end
