import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { Download } from "lucide-react";
import AnalysisView from "../components/AnalysisView.jsx";
import { api } from "../services/api.js";
import { Disclaimer, Notice, ScoreBar, fmtDate, topLabel } from "../components/Common.jsx";

export default function Reports() {
  const loc = useLocation();
  const [items, setItems] = useState(null);
  const [id, setId] = useState(loc.state?.id ?? null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    api.history().then((d) => { setItems(d.predictions); setId((cur) => cur ?? d.predictions[0]?.id ?? null); }).catch((e) => setErr(e.message));
  }, []);
  const cur = items?.find((x) => x.id === id);

  async function download() {
    setBusy(true); setErr("");
    try {
      const blob = await api.report(cur.id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a"); a.href = url; a.download = `healthtrack-assessment-${cur.id}.pdf`; a.click();
      URL.revokeObjectURL(url);
    } catch (e) { setErr(e.message); }
    setBusy(false);
  }

  return (
    <>
      <h1>Reports</h1>
      <Notice>{err}</Notice>
      {items && items.length === 0 && <div className="card card-body">Save an assessment first to generate a report. <Link to="/check">Start a symptom check</Link>.</div>}
      {cur && (
        <>
          <div className="mb-3 no-print"><label className="form-label fw-semibold" htmlFor="rs">Choose an assessment</label>
            <select id="rs" className="form-select" value={cur.id} onChange={(e) => setId(Number(e.target.value))}>
              {items.map((x) => <option key={x.id} value={x.id}>{fmtDate(x.created_at)} · {topLabel(x)}</option>)}
            </select></div>
          <div className="card card-body mb-3">
            <h2 className="h4">Assessment summary</h2>
            <p className="mb-1">Date: {fmtDate(cur.created_at)}</p>
            {cur.input_text && <p><strong>Your description:</strong> {cur.input_text}</p>}
            {cur.analysis ? <AnalysisView a={cur.analysis} /> : (
              <>
                <p><strong>Symptoms:</strong> {cur.symptoms.join(", ")}</p>
                {cur.results.map((r) => (
                  <div className="mb-2" key={r.rank}>
                    <div className="d-flex justify-content-between"><span>{r.rank}. {r.condition_name}</span><strong>{r.model_score}%</strong></div>
                    <ScoreBar score={r.model_score} />
                  </div>
                ))}
              </>
            )}
          </div>
          <button className="btn btn-primary d-inline-flex gap-1 align-items-center no-print" onClick={download} disabled={busy}>
            <Download size={18} aria-hidden="true" /> {busy ? "Preparing PDF…" : "Download PDF"}</button>
          <Disclaimer />
        </>
      )}
    </>
  );
}
