"""Inference service: validates symptoms, builds the fixed-order feature vector, ranks model scores."""
import os
from pathlib import Path
import joblib, numpy as np

ARTIFACT = Path(os.getenv("MODEL_PATH", Path(__file__).parent / "artifacts" / "model_pipeline.joblib"))
_bundle = None

class PredictionError(Exception):
    """Model could not produce usable output."""
class UnknownSymptomError(ValueError):
    def __init__(self, unknown): super().__init__("Unsupported symptoms: " + ", ".join(unknown)); self.unknown = unknown

def _load():
    global _bundle
    if _bundle is None:
        if not ARTIFACT.exists(): raise PredictionError("Model artifact not found. Run model/train_model.py")
        _bundle = joblib.load(ARTIFACT)
    return _bundle

def reset_cache():
    global _bundle; _bundle = None

def supported_symptoms():
    return list(_load()["features"])

def normalize(symptoms, features):
    lookup = {f.lower(): f for f in features}
    clean, unknown = [], []
    for s in symptoms:
        key = s.strip().lower() if isinstance(s, str) else ""
        if key in lookup:
            if lookup[key] not in clean: clean.append(lookup[key])
        else: unknown.append(str(s)[:40])
    if unknown: raise UnknownSymptomError(unknown)
    if not clean: raise ValueError("Please enter at least one symptom")
    return clean

def predict(symptoms, top_k=5):
    b = _load()
    clean = normalize(symptoms, b["features"])
    try:
        vec = np.array([[1 if f in clean else 0 for f in b["features"]]])
        probs = b["model"].predict_proba(vec)[0]
        order = np.argsort(probs)[::-1][:top_k]
        results = [{"rank": i + 1, "condition": str(b["label_encoder"].classes_[j]),
                    "model_score": round(float(probs[j]) * 100, 1)} for i, j in enumerate(order)]
    except Exception as e:
        raise PredictionError(str(e)) from e
    if len(results) < 1: raise PredictionError("No usable output")
    return {"symptoms": clean, "results": results, "model": b["model_name"]}
