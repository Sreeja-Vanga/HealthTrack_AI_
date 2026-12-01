import json, sqlite3
import pytest
from conftest import register
from services import analysis as A
from safety.emergency import evaluate
from rag import retriever, store, llm, sources
from model import predict as P

def an(text, **kw): return A.analyze(A.validate_request({"text": text, **kw})[0])

# ---- routing ---------------------------------------------------------------------------------------
def test_supported_only_goes_to_xgboost():
    o = an("fever and cough for 2 days"); assert o["route"] == "xgboost_only" and o["results"] and o["knowledge"] == []

def test_unsupported_only_is_rag_only_never_xgboost(monkeypatch):
    def boom(*a, **k): raise AssertionError("XGBoost must not be called for unsupported symptoms")
    monkeypatch.setattr(A.M, "predict", boom)
    o = an("my back hurts and my knees are sore")
    assert o["route"] == "rag_only" and o["results"] == [] and o["model"] is None and o["model_symptoms"] == []

def test_mixed_uses_both_and_only_supported_reach_model(monkeypatch, corpus):
    seen = {}
    real = A.M.predict
    monkeypatch.setattr(A.M, "predict", lambda s, top_k=5: seen.setdefault("s", list(s)) and real(s, top_k))
    o = an("fever, cough and back pain")
    assert o["route"] == "hybrid" and seen["s"] == ["Fever", "Cough"]
    assert o["unsupported_symptoms"] == ["Back pain"] and any("ONLY the symptoms the model supports" in x for x in o["limitations"])
    assert o["knowledge"][0]["found"] and o["knowledge"][0]["passages"][0]["url"].startswith("https://medlineplus.gov")

def test_feature_order_unchanged():
    from model.schema import SYMPTOMS
    assert P.supported_symptoms() == SYMPTOMS
    assert P.predict(["Cough", "Fever"])["symptoms"] == ["Cough", "Fever"]

def test_needs_confirmation_blocks_analysis():
    o = an("maybe a fever and I have pain"); assert o["status"] == "needs_confirmation" and len(o["pending"]) == 2 and "results" not in o
    o2 = an("maybe a fever and I have pain", confirmations={"uncertain:Fever": "yes", "ambiguous:pain": "Headache"})
    assert o2["status"] == "ok" and sorted(o2["model_symptoms"]) == ["Fever", "Headache"]

def test_no_symptoms_status():
    assert an("hello there")["status"] == "no_symptoms"

# ---- RAG -------------------------------------------------------------------------------------------
def test_not_found_message_exact_and_no_invention():
    o = an("back pain"); k = o["knowledge"][0]
    assert not k["found"] and k["passages"] == [] and k["summary"] is None
    assert k["message"] == "We couldn't find reliable information about this symptom in our available medical sources. Please consult a qualified healthcare professional."

def test_retrieval_returns_real_source_fields(corpus):
    r = retriever.retrieve("Back pain"); p = r["passages"][0]
    assert r["found"] and {"title", "publisher", "url", "text"} <= set(p) and p["publisher"].startswith("MedlinePlus")

def test_relevance_gate_rejects_unrelated_topics(corpus):
    assert retriever.retrieve("Toothache")["found"] is False

def test_live_fetch_failure_is_handled(monkeypatch):
    monkeypatch.setenv("RAG_LIVE_FETCH", "1")
    monkeypatch.setattr(sources, "fetch_medlineplus", lambda *a, **k: (_ for _ in ()).throw(OSError("offline")))
    r = retriever.retrieve("Back pain"); assert not r["found"] and r["error"]
    o = an("back pain"); assert any("unavailable" in x for x in o["limitations"])

def test_live_fetch_success_is_cached(monkeypatch):
    monkeypatch.setenv("RAG_LIVE_FETCH", "1"); calls = []
    def fake(term, **k): calls.append(term); return [dict(store_fixture())]
    monkeypatch.setattr(sources, "fetch_medlineplus", fake)
    assert retriever.retrieve("Back pain")["found"]; assert retriever.retrieve("Back pain")["found"] and len(calls) == 1

def store_fixture():
    from conftest import FIXTURE_PASSAGE; return FIXTURE_PASSAGE

def test_parse_medlineplus_xml_and_domain_allowlist():
    xml = ('<nlmSearchResult><list><document url="https://medlineplus.gov/backpain.html"><content name="title">&lt;span class="qt0"&gt;Back&lt;/span&gt; Pain</content>'
           '<content name="FullSummary">&lt;p&gt;A fixture paragraph long enough to be kept as a passage by the parser, only for tests.&lt;/p&gt;</content></document>'
           '<document url="https://evil.example.com/x"><content name="title">Back Pain</content><content name="FullSummary">&lt;p&gt;should be dropped because the domain is not allow-listed at all.&lt;/p&gt;</content></document></list></nlmSearchResult>')
    out = sources.parse_medlineplus(xml, "back pain")
    assert len(out) == 1 and out[0]["title"] == "Back Pain" and out[0]["url"] == "https://medlineplus.gov/backpain.html"
    with pytest.raises(ValueError): sources.fetch_page("https://example.com/x", "x")

def test_no_llm_no_keys_shows_passages_only(corpus):
    o = an("back pain"); k = o["knowledge"][0]; assert k["found"] and k["summary"] is None and not llm.available()

def test_ollama_summary_used_only_when_configured_and_failure_is_silent(monkeypatch, corpus):
    monkeypatch.setenv("OLLAMA_MODEL", "x"); monkeypatch.setenv("OLLAMA_URL", "http://127.0.0.1:9")   # unreachable
    k = an("back pain")["knowledge"][0]; assert k["found"] and k["summary"] is None
    monkeypatch.setattr(llm, "summarize", lambda s, p: "Summary [1]"); assert an("back pain")["knowledge"][0]["summary"] == "Summary [1]"

def test_chroma_backend_failure_falls_back(monkeypatch, corpus):
    monkeypatch.setenv("RAG_BACKEND", "chroma")      # chromadb is not required; any failure must fall back to TF-IDF
    assert retriever.retrieve("Back pain")["found"]

# ---- safety ----------------------------------------------------------------------------------------
@pytest.mark.parametrize("text,level", [("severe chest pain and I can't breathe", "emergency"), ("my face is drooping and my speech is slurred speech", "emergency"),
    ("I want to kill myself", "emergency"), ("worst headache of my life", "emergency"), ("chest pain", "urgent"), ("temperature of 40.1 C", "urgent"),
    ("no chest pain, mild cough", "none"), ("runny nose", "none")])
def test_emergency_levels(text, level): assert evaluate(text)["level"] == level

def test_emergency_always_flags_review_and_not_diagnosis():
    e = evaluate("chest pain"); assert e["requires_clinical_review"] and e["is_diagnosis"] is False and "not a diagnosis" in e["disclaimer"]

def test_emergency_shown_even_with_pending_confirmation():
    o = an("maybe fever and I can't breathe"); assert o["status"] == "needs_confirmation" and o["emergency"]["level"] == "emergency"

# ---- API -------------------------------------------------------------------------------------------
def test_api_validation(client):
    post = lambda b: client.post("/api/analyze", json=b)
    assert post({}).status_code == 400 and post({"text": "   "}).status_code == 400
    assert post({"text": "x" * 2001}).status_code == 400 and post({"text": 5}).status_code == 400
    assert post({"symptoms": "Fever"}).status_code == 400 and post({"symptoms": ["Bogus"]}).status_code == 400
    assert post({"text": "fever", "confirmations": []}).status_code == 400
    assert client.post("/api/analyze", data="not json", content_type="application/json").status_code == 400

def test_api_analyze_ok_without_any_api_key(client):
    r = client.post("/api/analyze", json={"text": "I have a fever and a cough"}); assert r.status_code == 200 and r.json["status"] == "ok"

def test_api_old_predict_unchanged(client):
    assert client.post("/api/predict", json={"symptoms": ["Fever"]}).status_code == 200

def test_api_failure_message(client, monkeypatch):
    import routes.prediction_routes as R
    monkeypatch.setattr(R.A, "analyze", lambda c: 1 / 0)
    r = client.post("/api/analyze", json={"text": "fever"}); assert r.status_code == 500 and r.json["error"] == "Unable to predict conditions at this time"

def test_api_model_missing(client, monkeypatch):
    monkeypatch.setattr(A.M, "predict", lambda *a, **k: (_ for _ in ()).throw(P.PredictionError("no model")))
    assert client.post("/api/analyze", json={"text": "fever"}).status_code == 500
    assert client.post("/api/analyze", json={"text": "back pain"}).status_code == 200      # RAG-only path does not need the model

def test_save_requires_login_and_confirmation(client):
    assert client.post("/api/analyze", json={"text": "fever", "save": True}).status_code == 401
    h = register(client)
    assert client.post("/api/analyze", json={"text": "maybe fever", "save": True}, headers=h).status_code == 409
    assert client.get("/api/predictions/history", headers=h).json["predictions"] == []

# ---- database + end-to-end saved flows -------------------------------------------------------------
def test_save_rag_only_history_report_delete(client):
    h = register(client)
    r = client.post("/api/analyze", json={"text": "severe back pain for 2 weeks", "save": True}, headers=h)
    assert r.status_code == 200 and r.json["route"] == "rag_only"; pid = r.json["saved_id"]
    hist = client.get("/api/predictions/history", headers=h).json["predictions"][0]
    assert hist["results"] == [] and hist["symptoms"] == ["Back pain"] and hist["route"] == "rag_only" and hist["analysis"]["knowledge"][0]["symptom"] == "Back pain"
    pdf = client.get(f"/api/predictions/{pid}/report", headers=h); assert pdf.status_code == 200 and pdf.data[:4] == b"%PDF"
    assert client.delete(f"/api/predictions/{pid}", headers=h).status_code == 200

def test_save_hybrid_with_sources_pdf(client, corpus):
    h = register(client)
    r = client.post("/api/analyze", json={"text": "fever, cough, back pain", "save": True, "symptoms": ["Fatigue"]}, headers=h).json
    item = client.get(f"/api/predictions/{r['saved_id']}", headers=h).json
    assert item["route"] == "hybrid" and item["results"] and set(item["symptoms"]) == {"Fever", "Cough", "Back pain", "Fatigue"}
    assert client.get(f"/api/predictions/{r['saved_id']}/report", headers=h).data[:4] == b"%PDF"

def test_other_user_cannot_read_analysis(client):
    a, b = register(client, "a@example.com"), register(client, "b@example.com", "Bob")
    pid = client.post("/api/analyze", json={"text": "back pain", "save": True}, headers=a).json["saved_id"]
    assert client.get(f"/api/predictions/{pid}", headers=b).status_code == 404

def test_sql_injection_text_is_inert(client):
    h = register(client); t = "fever'); DROP TABLE users;--"
    r = client.post("/api/analyze", json={"text": t, "save": True}, headers=h); assert r.status_code == 200
    assert client.post("/api/auth/login", json={"email": "a@example.com", "password": "password123"}).status_code == 200

def test_migration_preserves_existing_records(tmp_path, monkeypatch):
    """Build a legacy (pre-migration) SQLite DB with a record, run init_db, verify record kept + new columns present."""
    path = tmp_path / "legacy.db"; con = sqlite3.connect(path)
    con.executescript("""CREATE TABLE users (user_id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE symptoms (symptom_id INTEGER PRIMARY KEY AUTOINCREMENT, symptom_name TEXT NOT NULL UNIQUE);
    CREATE TABLE predictions (prediction_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE prediction_symptoms (id INTEGER PRIMARY KEY AUTOINCREMENT, prediction_id INTEGER, symptom_id INTEGER);
    CREATE TABLE prediction_results (result_id INTEGER PRIMARY KEY AUTOINCREMENT, prediction_id INTEGER, condition_name TEXT, model_score REAL, `rank` INTEGER);
    INSERT INTO users (full_name,email,password_hash) VALUES ('Old','o@x.com','h'); INSERT INTO symptoms (symptom_name) VALUES ('Fever');
    INSERT INTO predictions (user_id) VALUES (1); INSERT INTO prediction_symptoms (prediction_id,symptom_id) VALUES (1,1); INSERT INTO prediction_results (prediction_id,condition_name,model_score,`rank`) VALUES (1,'Flu',80.0,1);""")
    con.commit(); con.close()
    monkeypatch.setenv("DB_BACKEND", "sqlite"); monkeypatch.setenv("SQLITE_PATH", str(path))
    from database.db import init_db, connection
    init_db(P.supported_symptoms()); init_db(P.supported_symptoms())          # twice: idempotent
    with connection() as c:
        row = c.q("SELECT * FROM predictions WHERE prediction_id = 1", one=True)
        assert row["route"] == "xgboost_only" and row["analysis_json"] is None
        assert c.q("SELECT condition_name FROM prediction_results", one=True)["condition_name"] == "Flu"

def test_legacy_record_loads_via_api(client):
    h = register(client); pid = client.post("/api/predictions/save", json={"symptoms": ["Fever"]}, headers=h).json["id"]
    item = client.get(f"/api/predictions/{pid}", headers=h).json
    assert item["route"] == "xgboost_only" and item["analysis"] is None and client.get(f"/api/predictions/{pid}/report", headers=h).data[:4] == b"%PDF"
