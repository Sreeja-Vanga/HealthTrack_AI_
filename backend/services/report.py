"""PDF assessment report (reportlab)."""
import io
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib import colors

DISCLAIMER = ("HealthTrack AI is an educational symptom-exploration tool, not a medical device or a diagnosis. "
              "Scores come from a model trained on a small synthetic dataset and are model scores, not clinically "
              "validated probabilities. If symptoms are severe, sudden or an emergency, contact local emergency "
              "services or seek urgent medical care.")

def _esc(x):
    return str(x if x is not None else "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

ROUTE_LABEL = {"xgboost_only": "Prediction model (XGBoost)", "rag_only": "Medical source retrieval only (no model scores)",
               "hybrid": "Hybrid: prediction model + medical source retrieval"}

def build_pdf(patient_name, assessment):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=20*mm, rightMargin=20*mm, topMargin=20*mm, bottomMargin=20*mm,
                            title="HealthTrack AI assessment summary")
    st = getSampleStyleSheet(); N = st["Normal"]
    an = assessment.get("analysis") or {}
    story = [Paragraph("HealthTrack AI - Assessment Summary", st["Title"]),
             Paragraph(f"Patient: {_esc(patient_name)}", N), Paragraph(f"Assessment date: {_esc(assessment['created_at'])}", N),
             Paragraph(f"Method: {_esc(ROUTE_LABEL.get(assessment.get('route'), assessment.get('route')))}", N), Spacer(1, 8)]
    em = an.get("emergency") or {}
    if em.get("level") in ("emergency", "urgent"):
        story += [Paragraph(f"<b>SAFETY WARNING - {_esc(em['level'].upper())}:</b> {_esc(em.get('headline'))}", N)]
        story += [Paragraph("- " + _esc(t["message"]), N) for t in em.get("triggers", [])]
        story += [Paragraph(_esc(em.get("disclaimer")), N), Spacer(1, 8)]
    if assessment.get("input_text"): story += [Paragraph("<b>Your description:</b> " + _esc(assessment["input_text"]), N)]
    details = {s["name"]: s for s in an.get("symptoms", [])}
    lines = []
    for name in assessment["symptoms"]:
        d = details.get(name, {}); extra = ", ".join(x for x in (d.get("severity"), (d.get("duration") or {}).get("text")) if x)
        lines.append(_esc(name) + (f" ({_esc(extra)})" if extra else "") + ("" if d.get("supported", True) else " [not supported by the model]"))
    story += [Paragraph("<b>Recognised symptoms:</b> " + "; ".join(lines), N)]
    if an.get("negated"): story += [Paragraph("<b>Reported as absent:</b> " + ", ".join(_esc(n["name"]) for n in an["negated"]), N)]
    story += [Spacer(1, 10)]
    if assessment["results"]:
        rows = [["Rank", "Condition", "Model score"]] + [[r["rank"], r["condition_name"], f'{r["model_score"]}%'] for r in assessment["results"]]
        t = Table(rows, colWidths=[20*mm, 100*mm, 40*mm])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                               ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#9bb5b1"))]))
        story += [Paragraph("<b>Model scores (supported symptoms only)</b>", N), Spacer(1, 4), t, Spacer(1, 10)]
    else:
        story += [Paragraph("<b>No model scores:</b> none of the recognised symptoms are supported by the prediction model, so none were forced into it.", N), Spacer(1, 8)]
    for k in an.get("knowledge", []):
        story += [Paragraph(f"<b>Medical sources - {_esc(k['symptom'])}</b>", N)]
        if not k.get("found"): story += [Paragraph(_esc(k.get("message")), N)]
        if k.get("summary"): story += [Paragraph(_esc(k["summary"]) + " <i>(" + _esc(k.get("summary_note", "")) + ")</i>", N)]
        for p in k.get("passages", []):
            story += [Paragraph(f"{_esc(p['text'])}<br/><i>{_esc(p['title'])} - {_esc(p['publisher'])}</i><br/>{_esc(p['url'])}", N), Spacer(1, 4)]
        story += [Spacer(1, 6)]
    if an.get("limitations"):
        story += [Paragraph("<b>Limitations of this assessment</b>", N)] + [Paragraph("- " + _esc(x), N) for x in an["limitations"]] + [Spacer(1, 8)]
    story += [Paragraph("<b>Medical disclaimer and model limitations</b>", N), Paragraph(DISCLAIMER, N)]
    doc.build(story)
    return buf.getvalue()
