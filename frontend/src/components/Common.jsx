import { Navigate, useLocation } from "react-router-dom";
import { AlertTriangle, CheckCircle2, ShieldAlert } from "lucide-react";
import { useAuth } from "../hooks/useAuth.jsx";

export function Disclaimer() {
  return (
    <div className="disclaimer d-flex gap-2 my-3" role="note">
      <ShieldAlert size={20} className="flex-shrink-0 mt-1" aria-hidden="true" />
      <span>
        HealthTrack AI is an educational symptom-exploration tool, not a medical device or a diagnosis. Scores come
        from a model trained on a small synthetic dataset and are not clinical probabilities. If symptoms are severe,
        sudden or an emergency, contact local emergency services or seek urgent medical care.
      </span>
    </div>
  );
}

export function Notice({ kind = "danger", children }) {
  if (!children) return null;
  const Icon = kind === "danger" ? AlertTriangle : CheckCircle2;
  return (
    <div className={`alert alert-${kind} d-flex gap-2 align-items-center`} role={kind === "danger" ? "alert" : "status"}>
      <Icon size={18} aria-hidden="true" /> <span>{children}</span>
    </div>
  );
}

export function ScoreBar({ score }) {
  return (
    <div className="score-track" role="img" aria-label={`Model score ${score} percent`}>
      <div className="score-fill" style={{ width: `${Math.max(2, Math.min(100, score))}%` }} />
    </div>
  );
}

export function Protected({ children }) {
  const { user, loading } = useAuth();
  const loc = useLocation();
  if (loading) return <p className="text-center py-5" role="status">Loading…</p>;
  return user ? children : <Navigate to="/login" state={{ from: loc.pathname, notice: "Please log in to continue." }} replace />;
}

export const fmtDate = (iso) => new Date(iso).toLocaleString();

export function topLabel(x) {
  const r = x.results?.[0];
  if (r) return `${r.condition_name} (${r.model_score}%)`;
  return "Source information only (no model score)";
}
export const ROUTE_LABEL = { xgboost_only: "Prediction model", rag_only: "Medical sources only", hybrid: "Model + medical sources" };
