import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Activity, ArrowRight, CalendarDays, ClipboardList, HeartPulse, Plus, Stethoscope } from "lucide-react";
import { api } from "../services/api.js";
import { useAuth } from "../hooks/useAuth.jsx";
import { Disclaimer, Notice, fmtDate, topLabel } from "../components/Common.jsx";

export default function Dashboard() {
  const { user } = useAuth();
  const [items, setItems] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api.history().then((d) => setItems(d.predictions)).catch((e) => setErr(e.message)); }, []);
  const recent = items?.[0];
  return (
    <>
      <section className="dashboard-hero" aria-labelledby="dashboard-title">
        <div className="dashboard-copy">
          <p className="eyebrow"><HeartPulse size={16} aria-hidden="true" /> Your health, in focus</p>
          <h1 id="dashboard-title">Welcome back, {user.full_name.split(" ")[0]}</h1>
          <p>Keep track of your symptom assessments and take a thoughtful next step when you need one.</p>
          <Link to="/check" className="btn btn-primary d-inline-flex gap-2 align-items-center mt-2">
            <Plus size={18} aria-hidden="true" /> Start a symptom check <ArrowRight size={17} aria-hidden="true" />
          </Link>
        </div>
        <div className="dashboard-visual">
          <img
            src="https://images.unsplash.com/photo-1559839734-2b71ea197ec2?auto=format&fit=crop&w=960&q=80"
            alt="Doctor ready to help with your health questions"
            loading="lazy"
            decoding="async"
          />
          <div className="photo-caption"><Activity size={17} aria-hidden="true" /> A little more clarity, one step at a time</div>
        </div>
      </section>
      <Notice>{err}</Notice>
      <div className="row g-3 mb-3">
        <div className="col-md-4">
          <div className="card card-body metric-card h-100">
            <span className="metric-icon mb-3"><ClipboardList size={21} aria-hidden="true" /></span>
            <div className="metric-label">Total assessments</div>
            <div className="metric-value">{items ? items.length : "—"}</div>
          </div>
        </div>
        <div className="col-md-4">
          <div className="card card-body metric-card h-100">
            <span className="metric-icon mb-3"><CalendarDays size={21} aria-hidden="true" /></span>
            <div className="metric-label">Recent assessment</div>
            <div className="metric-value">{recent ? fmtDate(recent.created_at) : "Nothing saved yet"}</div>
            {recent && <div className="small text-body-secondary mt-2">{topLabel(recent)}</div>}
          </div>
        </div>
        <div className="col-md-4">
          <div className="card card-body metric-card quick-check-card h-100 justify-content-between">
            <div>
              <span className="metric-icon mb-3"><Stethoscope size={21} aria-hidden="true" /></span>
              <div className="metric-label">Ready when you are</div>
              <div className="fw-semibold mt-2">Explore what you’re feeling</div>
            </div>
            <Link to="/check" className="btn btn-outline-primary mt-3 d-inline-flex gap-2 align-items-center align-self-start">
              New symptom check <ArrowRight size={17} aria-hidden="true" />
            </Link>
          </div>
        </div>
      </div>
      <div className="card card-body">
        <div className="d-flex justify-content-between align-items-center gap-2 mb-1">
          <div>
            <h2 className="h5 mb-1">Recent history</h2>
            <p className="small text-body-secondary mb-0">Your latest saved assessments</p>
          </div>
          <Link to="/history" className="small text-decoration-none d-inline-flex gap-1 align-items-center">View all <ArrowRight size={15} aria-hidden="true" /></Link>
        </div>
        {!items && !err && <p className="text-body-secondary mb-0 mt-3">Loading your saved assessments…</p>}
        {items && items.length === 0 && (
          <div className="text-center py-4">
            <span className="metric-icon mb-3"><HeartPulse size={22} aria-hidden="true" /></span>
            <p className="fw-semibold mb-1">Your history starts here</p>
            <p className="text-body-secondary mb-0">Run a symptom check and save the result to see it here.</p>
          </div>
        )}
        {items && items.length > 0 && (
          <div className="history-list mt-2">
            {items.slice(0, 4).map((x) => (
              <div className="history-item" key={x.id}>
                <Activity className="history-item-icon" size={19} aria-hidden="true" />
                <div className="history-item-symptoms">
                  <div className="fw-semibold">{x.symptoms.join(", ")}</div>
                  <div className="small text-body-secondary">{topLabel(x)}</div>
                </div>
                <div className="history-item-date">{fmtDate(x.created_at)}</div>
              </div>
            ))}
          </div>
        )}
      </div>
      <Disclaimer />
    </>
  );
}
