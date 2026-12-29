import json
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from schemas import PakistanRequest, PCOSPrediction, PCOSPredictionRequest

MODEL_DIR = Path(__file__).parent / "models"

app = FastAPI(title="PCOS Risk Predictor")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # Vite default port
        "http://127.0.0.1:5173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Three saved pipelines: "answers" and "scan" learned from hospital patients in India,
# "pakistan" from university students in Pakistan. Each one fills gaps, scales and
# predicts, exactly as it did in the notebook.
models = joblib.load(MODEL_DIR / "pcos_models.pkl")
info = json.loads((MODEL_DIR / "model_info.json").read_text())


@app.get("/")
def root():
    return {"status": "PCOS Predictor API is running"}


@app.get("/model")
def model_details():
    """Test results, cut-offs and the score groups that the chart is drawn from."""
    return info


def score_person(name: str, data: PCOSPredictionRequest | PakistanRequest) -> dict:
    about = info[name]
    features, typical = about["features"], about["typical"]
    answers = {f: float(getattr(data, f)) for f in features}

    # The first row is the person. Each other row changes one answer to a typical one,
    # which shows how much that answer moved the score.
    rows = [answers] + [{**answers, f: typical[f]} for f in features]
    scores = models[name].predict_proba(pd.DataFrame(rows, columns=features))[:, 1]
    score = float(scores[0])

    factors = [{"name": f, "effect": round(score - float(s), 4)} for f, s in zip(features, scores[1:])]
    return {
        "prediction": int(score >= about["threshold"]),
        "score": round(score, 4),
        "threshold": about["threshold"],
        "model": name,
        "factors": sorted(factors, key=lambda f: -f["effect"]),
        "similar": about["groups"][min(int(score * 10), 9)],
    }


@app.post("/predict", response_model=PCOSPrediction)
def predict(data: PCOSPredictionRequest):
    return score_person("scan" if data.has_scan else "answers", data)


@app.post("/predict/pakistan", response_model=PCOSPrediction)
def predict_pakistan(data: PakistanRequest):
    return score_person("pakistan", data)
