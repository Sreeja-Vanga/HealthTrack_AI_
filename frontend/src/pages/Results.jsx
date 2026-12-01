import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { Save } from "lucide-react";
import { api } from "../services/api.js";
import { useAuth } from "../hooks/useAuth.jsx";
import { Disclaimer, Notice, fmtDate } from "../components/Common.jsx";
import AnalysisView from "../components/AnalysisView.jsx";

export default function Results() {
  const loc = useLocation();
  const { user } = useAuth();
  const data = loc.state?.result ? loc.state : (() => { try { return JSON.parse(sessionStorage.getItem("ht_analysis")); } catch { return null; } })();
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState({});

  if (loc.state?.failed) return (
    <>
      <h1>Results</h1>
      <Notice>Unable to predict conditions at this time</Notice>
      <Link to="/check" className="btn btn-primary">Start New Assessment</Link>
    </>
  );
  if (!data?.result) return <div className="py-4"><p>No assessment yet.</p><Link to="/check" className="btn btn-primary">Start a symptom check</Link></div>;
  const { result, request } = data;

  async function save() {
    setBusy(true); setMsg({});
    try { await api.analyze({ ...request, save: true }); setSaved(true); setMsg({ ok: "Assessment saved to your history." }); }
    catch (e) { setMsg({ err: e.message }); }
    setBusy(false);
  }

  return (
    <>
      <h1>Your results</h1>
      <p className="text-body-secondary">Assessed {fmtDate(result.at)}</p>
      <AnalysisView a={result} />
      <Notice kind={msg.err ? "danger" : "success"}>{msg.err || msg.ok}</Notice>
      <div className="d-flex flex-wrap gap-2 align-items-center">
        {user
          ? <button className="btn btn-primary d-inline-flex gap-1 align-items-center" onClick={save} disabled={busy || saved}><Save size={18} aria-hidden="true" />{saved ? "Saved" : busy ? "Saving…" : "Save Results"}</button>
          : <Link className="btn btn-primary" to="/login" state={{ from: "/check", notice: "Log in to save your results." }}>Log in to save results</Link>}
        <Link to="/check" className="btn btn-outline-primary" onClick={() => sessionStorage.removeItem("ht_analysis")}>Start New Assessment</Link>
      </div>
      <Disclaimer />
    </>
  );
}
