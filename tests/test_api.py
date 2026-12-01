from conftest import register
import model.predict as P

def test_predict_empty_message(client):
    r = client.post("/api/predict", json={"symptoms": []})
    assert r.status_code == 400 and r.json["error"] == "Please enter at least one symptom"
    assert client.post("/api/predict", json={}).status_code == 400

def test_predict_valid(client):
    r = client.post("/api/predict", json={"symptoms": ["Fever", "Cough"]})
    assert r.status_code == 200 and len(r.json["results"]) >= 3
    assert {"rank", "condition", "model_score"} <= set(r.json["results"][0])

def test_predict_unknown_symptom(client):
    r = client.post("/api/predict", json={"symptoms": ["Fever", "Nonsense"]})
    assert r.status_code == 400 and "Nonsense" in r.json["error"]

def test_predict_failure_message(client, monkeypatch):
    import routes.prediction_routes as R
    monkeypatch.setattr(R, "predict", lambda s: (_ for _ in ()).throw(P.PredictionError("x")))
    r = client.post("/api/predict", json={"symptoms": ["Fever"]})
    assert r.status_code == 500 and r.json["error"] == "Unable to predict conditions at this time"

def test_auth_flow_and_hashing(client, tmp_path):
    register(client)
    assert client.post("/api/auth/login", json={"email": "a@example.com", "password": "wrong"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "a@example.com", "password": "password123"}).status_code == 200
    import sqlite3
    h = sqlite3.connect(str(tmp_path / "test.db")).execute("SELECT password_hash FROM users").fetchone()[0]
    assert "password123" not in h and h.count("$") >= 2

def test_register_validation(client):
    bad = client.post("/api/auth/register", json={"full_name": "X", "email": "nope", "password": "password123", "confirm_password": "password123"})
    assert bad.status_code == 400
    mism = client.post("/api/auth/register", json={"full_name": "X", "email": "x@y.com", "password": "password123", "confirm_password": "different1"})
    assert mism.status_code == 400

def test_protected_endpoints_need_token(client):
    for method, url in [("get", "/api/predictions/history"), ("get", "/api/profile"), ("delete", "/api/predictions/1")]:
        assert getattr(client, method)(url).status_code == 401

def test_save_history_get_delete(client):
    h = register(client)
    saved = client.post("/api/predictions/save", json={"symptoms": ["Fever", "Cough"]}, headers=h)
    assert saved.status_code == 201 and len(saved.json["results"]) >= 3
    pid = saved.json["id"]
    hist = client.get("/api/predictions/history", headers=h).json["predictions"]
    assert len(hist) == 1 and hist[0]["symptoms"] == ["Fever", "Cough"]
    assert client.get(f"/api/predictions/{pid}", headers=h).status_code == 200
    pdf = client.get(f"/api/predictions/{pid}/report", headers=h)
    assert pdf.status_code == 200 and pdf.data[:4] == b"%PDF"
    assert client.delete(f"/api/predictions/{pid}", headers=h).status_code == 200
    assert client.get("/api/predictions/history", headers=h).json["predictions"] == []

def test_user_cannot_access_other_users_assessment(client):
    a, b = register(client, "a@example.com"), register(client, "b@example.com", "Bob")
    pid = client.post("/api/predictions/save", json={"symptoms": ["Fever"]}, headers=a).json["id"]
    assert client.get(f"/api/predictions/{pid}", headers=b).status_code == 404
    assert client.delete(f"/api/predictions/{pid}", headers=b).status_code == 404
    assert client.get(f"/api/predictions/{pid}/report", headers=b).status_code == 404
    assert client.get(f"/api/predictions/{pid}", headers=a).status_code == 200

def test_profile_update_and_password_change(client):
    h = register(client)
    r = client.put("/api/profile", json={"full_name": "Ann B", "email": "ann@example.com"}, headers=h)
    assert r.status_code == 200 and r.json["full_name"] == "Ann B"
    assert client.put("/api/profile", json={"new_password": "newpassword1", "current_password": "bad"}, headers=h).status_code == 400
    assert client.put("/api/profile", json={"new_password": "newpassword1", "current_password": "password123"}, headers=h).status_code == 200
    assert client.post("/api/auth/login", json={"email": "ann@example.com", "password": "newpassword1"}).status_code == 200

def test_database_unavailable_message(client, monkeypatch):
    monkeypatch.setenv("SQLITE_PATH", "/nonexistent-dir/x.db")
    r = client.post("/api/auth/login", json={"email": "a@example.com", "password": "password123"})
    assert r.status_code == 503 and "temporarily unavailable" in r.json["error"]
