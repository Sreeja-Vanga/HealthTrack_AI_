import json, logging
from flask import Blueprint, Response, g, jsonify, request
from database.db import connection, iso
from model.predict import PredictionError, UnknownSymptomError, predict, supported_symptoms
from services.auth import login_required, optional_user
from services import analysis as A
from services.report import build_pdf

bp = Blueprint("predictions", __name__, url_prefix="/api")
log = logging.getLogger(__name__)
EMPTY_MSG = "Please enter at least one symptom"
FAIL_MSG = "Unable to predict conditions at this time"

def _run_prediction(symptoms):
    """Returns (payload, error_response)."""
    if not isinstance(symptoms, list) or not any(isinstance(s, str) and s.strip() for s in symptoms):
        return None, (jsonify(error=EMPTY_MSG), 400)
    try:
        return predict(symptoms), None
    except UnknownSymptomError as e:
        return None, (jsonify(error=str(e)), 400)
    except ValueError:
        return None, (jsonify(error=EMPTY_MSG), 400)
    except Exception:
        log.exception("prediction failed")
        return None, (jsonify(error=FAIL_MSG), 500)

@bp.get("/symptoms")
def symptoms():
    try:
        return jsonify(symptoms=supported_symptoms())
    except Exception:
        return jsonify(error=FAIL_MSG), 500

@bp.post("/predict")
def predict_route():
    data = request.get_json(silent=True) or {}
    payload, err = _run_prediction(data.get("symptoms"))
    if err: return err
    return jsonify(symptoms=payload["symptoms"], model=payload["model"],
                   results=[{"rank": r["rank"], "condition": r["condition"], "model_score": r["model_score"]} for r in payload["results"]])

def _load(c, rows):
    if not rows: return []
    ids = [r["prediction_id"] for r in rows]
    ph = ",".join(["%s"] * len(ids))
    syms = c.q(f"SELECT ps.prediction_id, s.symptom_name FROM prediction_symptoms ps JOIN symptoms s ON s.symptom_id = ps.symptom_id WHERE ps.prediction_id IN ({ph}) ORDER BY ps.id", ids)
    ress = c.q(f"SELECT prediction_id, condition_name, model_score, `rank` FROM prediction_results WHERE prediction_id IN ({ph}) ORDER BY `rank`", ids)
    out = []
    for r in rows:
        pid = r["prediction_id"]
        try: an = json.loads(r.get("analysis_json") or "null")
        except ValueError: an = None
        out.append({"id": pid, "created_at": iso(r["created_at"]), "route": r.get("route") or "xgboost_only",
                    "input_text": r.get("input_text"), "emergency_level": r.get("emergency_level") or "none", "analysis": an,
                    "symptoms": [s["symptom_name"] for s in syms if s["prediction_id"] == pid],
                    "results": [{"rank": x["rank"], "condition_name": x["condition_name"], "model_score": float(x["model_score"])}
                                for x in ress if x["prediction_id"] == pid]})
    return out

def _owned(c, pid):
    row = c.q("SELECT * FROM predictions WHERE prediction_id = %s AND user_id = %s", (pid, g.user_id), one=True)
    return _load(c, [row])[0] if row else None

@bp.post("/predictions/save")
@login_required
def save():
    data = request.get_json(silent=True) or {}
    # Re-run the model server-side so stored results can't be tampered with by the client.
    payload, err = _run_prediction(data.get("symptoms"))
    if err: return err
    with connection() as c:
        pid = c.x("INSERT INTO predictions (user_id) VALUES (%s)", (g.user_id,))
        for name in payload["symptoms"]:
            sid = c.q("SELECT symptom_id FROM symptoms WHERE symptom_name = %s", (name,), one=True)["symptom_id"]
            c.x("INSERT INTO prediction_symptoms (prediction_id, symptom_id) VALUES (%s, %s)", (pid, sid))
        for r in payload["results"]:
            c.x("INSERT INTO prediction_results (prediction_id, condition_name, model_score, `rank`) VALUES (%s, %s, %s, %s)",
                (pid, r["condition"], r["model_score"], r["rank"]))
        saved = _owned(c, pid)
    return jsonify(saved), 201

@bp.get("/predictions/history")
@login_required
def history():
    with connection() as c:
        rows = c.q("SELECT * FROM predictions WHERE user_id = %s ORDER BY created_at DESC, prediction_id DESC", (g.user_id,))
        return jsonify(predictions=_load(c, rows))

@bp.get("/predictions/<int:pid>")
@login_required
def get_one(pid):
    with connection() as c:
        item = _owned(c, pid)
    return (jsonify(item), 200) if item else (jsonify(error="Assessment not found"), 404)

@bp.delete("/predictions/<int:pid>")
@login_required
def delete_one(pid):
    with connection() as c:
        if not _owned(c, pid): return jsonify(error="Assessment not found"), 404
        c.x("DELETE FROM prediction_results WHERE prediction_id = %s", (pid,))
        c.x("DELETE FROM prediction_symptoms WHERE prediction_id = %s", (pid,))
        c.x("DELETE FROM predictions WHERE prediction_id = %s AND user_id = %s", (pid, g.user_id))
    return jsonify(deleted=True)

@bp.get("/predictions/<int:pid>/report")
@login_required
def report(pid):
    with connection() as c:
        item = _owned(c, pid)
        name = c.q("SELECT full_name FROM users WHERE user_id = %s", (g.user_id,), one=True)["full_name"]
    if not item: return jsonify(error="Assessment not found"), 404
    return Response(build_pdf(name, item), mimetype="application/pdf",
                    headers={"Content-Disposition": f"attachment; filename=healthtrack-assessment-{pid}.pdf"})


def _save_analysis(c, uid, out):
    syms = [x["name"] for x in out["symptoms"]]
    pid = c.x("INSERT INTO predictions (user_id, input_text, route, emergency_level, analysis_json) VALUES (%s, %s, %s, %s, %s)",
              (uid, out["input_text"] or None, out["route"], out["emergency"]["level"], json.dumps(out, ensure_ascii=False)))
    for name in syms:
        row = c.q("SELECT symptom_id FROM symptoms WHERE symptom_name = %s", (name,), one=True)
        sid = row["symptom_id"] if row else c.x("INSERT INTO symptoms (symptom_name) VALUES (%s)", (name,))
        c.x("INSERT INTO prediction_symptoms (prediction_id, symptom_id) VALUES (%s, %s)", (pid, sid))
    for r in out.get("results", []):
        c.x("INSERT INTO prediction_results (prediction_id, condition_name, model_score, `rank`) VALUES (%s, %s, %s, %s)",
            (pid, r["condition"], r["model_score"], r["rank"]))
    return pid

@bp.post("/analyze")
def analyze_route():
    """Hybrid workflow. Body: {text, symptoms?: [checklist names], confirmations?: {id: answer}, save?: bool}.
    Responses: status 'needs_confirmation' (answer `pending` and resubmit), 'no_symptoms', or 'ok'.
    save=true requires a valid login and is only honoured when status is 'ok'; results are always recomputed server-side."""
    data = request.get_json(silent=True)
    clean, err = A.validate_request(data)
    if err: return jsonify(error=err), 400
    want_save = bool((data or {}).get("save"))
    uid = optional_user()
    if want_save and uid is None: return jsonify(error="Please log in to save your results."), 401
    try:
        out = A.analyze(clean)
    except Exception:
        log.exception("analysis failed")
        return jsonify(error=FAIL_MSG), 500
    if want_save:
        if out["status"] != "ok": return jsonify(error="Please confirm the highlighted symptoms before saving.", **out), 409
        with connection() as c:
            pid = _save_analysis(c, uid, out)
        out["saved_id"] = pid
    return jsonify(out), 200
