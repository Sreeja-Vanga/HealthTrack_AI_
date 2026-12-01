import pytest
from model import predict as P
from model.schema import SYMPTOMS

def test_returns_ranked_results_sorted_desc():
    out = P.predict(["Fever", "Cough", "Fatigue"])
    scores = [r["model_score"] for r in out["results"]]
    assert len(out["results"]) >= 3 and scores == sorted(scores, reverse=True)
    assert [r["rank"] for r in out["results"]] == list(range(1, len(scores) + 1))

def test_flu_like_input_ranks_flu_family_high():
    top3 = [r["condition"] for r in P.predict(["Fever", "Body aches", "Chills", "Cough"])["results"][:3]]
    assert "Flu" in top3

def test_case_insensitive_and_duplicates():
    assert P.predict(["fever", "FEVER", " Cough "])["symptoms"] == ["Fever", "Cough"]

def test_unknown_symptom_rejected():
    with pytest.raises(P.UnknownSymptomError):
        P.predict(["Fever", "Teleportitis"])

def test_empty_rejected():
    with pytest.raises(ValueError):
        P.predict([])

def test_feature_order_fixed():
    assert P.supported_symptoms() == SYMPTOMS

def test_inference_failure_wrapped(monkeypatch):
    class Broken:
        def predict_proba(self, X): raise RuntimeError("boom")
    b = dict(P._load()); b["model"] = Broken()
    monkeypatch.setattr(P, "_bundle", b)
    with pytest.raises(P.PredictionError):
        P.predict(["Fever"])
