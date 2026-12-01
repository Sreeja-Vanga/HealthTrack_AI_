import os, sys
from pathlib import Path
import pytest
BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND))

@pytest.fixture(scope="session", autouse=True)
def trained_model(tmp_path_factory):
    """Train a fresh model into a temp dir so tests never depend on committed artifacts."""
    from model.train_model import train
    out = tmp_path_factory.mktemp("artifacts")
    train(out_dir=out, charts=False)
    os.environ["MODEL_PATH"] = str(out / "model_pipeline.joblib")
    import model.predict as p
    p.ARTIFACT = out / "model_pipeline.joblib"; p.reset_cache()
    return out

@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_BACKEND", "sqlite")
    monkeypatch.setenv("SQLITE_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("SECRET_KEY", "test-secret")
    from app import create_app
    return create_app().test_client()

def register(client, email="a@example.com", name="Ann Lee"):
    r = client.post("/api/auth/register", json={"full_name": name, "email": email, "password": "password123", "confirm_password": "password123"})
    assert r.status_code == 201, r.json
    return {"Authorization": "Bearer " + r.json["token"]}

@pytest.fixture(autouse=True)
def isolated_rag(tmp_path, monkeypatch):
    """Tests never touch the network or the real corpus, and never need any API key."""
    monkeypatch.setenv("RAG_LIVE_FETCH", "0")
    monkeypatch.setenv("RAG_CORPUS", str(tmp_path / "passages.jsonl"))
    for k in ("OLLAMA_MODEL", "GEMINI_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"): monkeypatch.delenv(k, raising=False)

FIXTURE_PASSAGE = dict(id="fx1", topic="Back pain", title="Back Pain (TEST FIXTURE)", alt_titles=["Backache"], publisher="MedlinePlus, U.S. National Library of Medicine",
                       licence="test", url="https://medlineplus.gov/backpain.html", text="TEST FIXTURE TEXT about back pain, used only by the test-suite.", retrieved_at="2026-01-01T00:00:00+00:00", source="test")

@pytest.fixture()
def corpus():
    from rag import store
    store.add([FIXTURE_PASSAGE]); return store
