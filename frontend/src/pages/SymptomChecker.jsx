import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Activity, ClipboardList, HeartPulse, HelpCircle, Search, Stethoscope, X } from "lucide-react";
import { api, ApiError } from "../services/api.js";
import { Disclaimer, Notice } from "../components/Common.jsx";
import { EmergencyBanner } from "../components/AnalysisView.jsx";

export default function SymptomChecker() {
  const nav = useNavigate();
  const [all, setAll] = useState([]);
  const [text, setText] = useState("");
  const [q, setQ] = useState("");
  const [sel, setSel] = useState([]);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState(null);      // { items, emergency }
  const [answers, setAnswers] = useState({});

  useEffect(() => { api.symptoms().then((d) => setAll(d.symptoms)).catch(() => setErr("Unable to predict conditions at this time")); }, []);
  const shown = useMemo(() => all.filter((s) => s.toLowerCase().includes(q.trim().toLowerCase())), [all, q]);
  const toggle = (s) => { setErr(""); setPending(null); setSel((p) => (p.includes(s) ? p.filter((x) => x !== s) : [...p, s])); };

  async function analyze(confirmations = answers) {
    if (busy) return;                                   // prevent duplicate submissions
    if (!text.trim() && sel.length === 0) return setErr("Please enter at least one symptom");
    setBusy(true); setErr("");
    const request = { text: text.trim(), symptoms: sel, confirmations };
    try {
      const res = await api.analyze(request);
      if (res.status === "needs_confirmation") { setPending({ items: res.pending, emergency: res.emergency }); setBusy(false); return; }
      if (res.status === "no_symptoms") { setErr(res.message); setBusy(false); return; }
      const payload = { request, result: { ...res, at: new Date().toISOString() } };
      sessionStorage.setItem("ht_analysis", JSON.stringify(payload));
      nav("/results", { state: payload });
    } catch (e) {
      if (e instanceof ApiError && e.status === 400) { setErr(e.message); setBusy(false); }
      else nav("/results", { state: { failed: true } });
    }
  }
  const answer = (id, v) => setAnswers((p) => ({ ...p, [id]: v }));
  const allAnswered = pending && pending.items.every((p) => answers[p.id]);

  return (
    <>
      <section className="checker-intro" aria-labelledby="checker-title">
        <div className="checker-intro-copy">
          <p className="eyebrow"><Activity size={16} aria-hidden="true" /> Guided symptom check</p>
          <h1 id="checker-title">What have you been feeling?</h1>
          <p className="text-body-secondary">Describe your symptoms in your own words or choose them from the checklist. A few details can help you prepare for a conversation with a healthcare professional.</p>
        </div>
        <div className="checker-visual">
          <img
            src="https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?auto=format&fit=crop&w=960&q=80"
            alt="Healthcare professional reviewing medical information"
            loading="lazy"
            decoding="async"
          />
          <div className="photo-caption"><HeartPulse size={17} aria-hidden="true" /> Start with what you notice</div>
        </div>
      </section>
      <div className="card checker-form mb-3">
        <div className="section-heading">
          <span className="metric-icon"><Stethoscope size={21} aria-hidden="true" /></span>
          <div>
            <h2 className="h5">Tell us what’s going on</h2>
            <p className="small text-body-secondary mb-0">Share only what you’re comfortable sharing.</p>
          </div>
        </div>
        <label className="form-label fw-semibold" htmlFor="ft">Describe your symptoms</label>
        <textarea id="ft" className="form-control" rows={4} maxLength={2000} value={text} placeholder="e.g. headache and nausea since yesterday, maybe a mild fever"
          onChange={(e) => { setText(e.target.value); setPending(null); setAnswers({}); setErr(""); }} />
        <div className="form-text">Negations (“no fever”), uncertainty (“maybe”), severity and duration are understood. Do not include names or other personal details.</div>
        <details className="mt-3">
          <summary className="fw-semibold d-flex gap-2 align-items-center">
            <ClipboardList size={18} aria-hidden="true" /> Or choose from the checklist {sel.length > 0 && `(${sel.length} selected)`}
          </summary>
          <div className="input-group my-3">
            <span className="input-group-text"><Search size={16} aria-hidden="true" /></span>
            <input aria-label="Search symptoms" className="form-control" placeholder="Search e.g. cough" value={q} onChange={(e) => setQ(e.target.value)} autoComplete="off" />
          </div>
          <div className="symptom-opts d-flex flex-wrap gap-2 p-1" role="group" aria-label="Symptom options">
            {shown.map((s) => <button type="button" key={s} className="btn btn-outline-secondary btn-sm symptom-opt" aria-pressed={sel.includes(s)} onClick={() => toggle(s)}>{s}</button>)}
            {all.length > 0 && shown.length === 0 && <span className="text-body-secondary">No symptom matches “{q}”.</span>}
          </div>
          <div className="d-flex flex-wrap gap-2 mt-3" aria-live="polite">
            {sel.map((s) => <span className="chip" key={s}>{s}<button type="button" aria-label={`Remove ${s}`} onClick={() => toggle(s)}><X size={16} /></button></span>)}
          </div>
        </details>
      </div>

      {pending && (
        <div className="card card-body mb-3 border-warning" role="region" aria-label="Please confirm">
          <EmergencyBanner emergency={pending.emergency} />
          <h2 className="h5 d-flex gap-2 align-items-center"><HelpCircle size={20} aria-hidden="true" /> Please confirm a few things</h2>
          {pending.items.map((p) => (
            <fieldset className="mb-3" key={p.id}>
              <legend className="h6">{p.question}</legend>
              <div className="d-flex flex-wrap gap-2">
                {p.options.map((o) => (
                  <button type="button" key={o.value} className="btn btn-outline-secondary btn-sm symptom-opt" aria-pressed={answers[p.id] === o.value} onClick={() => answer(p.id, o.value)}>{o.label}</button>
                ))}
              </div>
            </fieldset>
          ))}
          <div><button className="btn btn-primary" disabled={!allAnswered || busy} onClick={() => analyze(answers)}>{busy ? "Analyzing…" : "Confirm and continue"}</button></div>
        </div>
      )}

      <Notice>{err}</Notice>
      {!pending && (
        <div className="d-flex flex-wrap align-items-center gap-3">
          <button className="btn btn-primary px-4 py-2 d-inline-flex gap-2 align-items-center" onClick={() => analyze()} disabled={busy}>
            <Stethoscope size={18} aria-hidden="true" /> {busy ? "Analyzing…" : "Analyze symptoms"}
          </button>
          <span className="small text-body-secondary">This tool offers educational information, not a diagnosis.</span>
        </div>
      )}
      <Disclaimer />
    </>
  );
}
