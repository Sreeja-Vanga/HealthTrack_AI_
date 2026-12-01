import { Link } from "react-router-dom";
import { BarChart3, ClipboardList, Cpu, FileDown, Save, Search } from "lucide-react";
import { Disclaimer } from "../components/Common.jsx";
import { useAuth } from "../hooks/useAuth.jsx";

const steps = [
  [ClipboardList, "Enter symptoms", "Search and pick the symptoms you actually have."],
  [Cpu, "Model analysis", "An XGBoost classifier scores each potential condition."],
  [BarChart3, "Review results", "See ranked suggestions with model scores you can save."],
];
const features = [[Search, "Searchable symptom selector"], [BarChart3, "Ranked scores with visual bars"], [Save, "Saved history per account"], [FileDown, "Downloadable PDF reports"]];

export default function Home() {
  const { user } = useAuth();
  return (
    <>
      <section className="hero">
        <h1>Understand Your Symptoms. Take the Next Step.</h1>
        <p className="lead text-body-secondary">Select what you are feeling and HealthTrack AI ranks possible conditions, so you can have a better-prepared conversation with a healthcare professional.</p>
        <Link to={user ? "/check" : "/register"} className="btn btn-primary btn-lg">Get Started</Link>
      </section>
      <h2 className="h3 mt-4">How it works</h2>
      <div className="row g-3 mb-4">
        {steps.map(([Icon, t, d]) => (
          <div className="col-md-4" key={t}><div className="card h-100"><div className="card-body">
            <Icon aria-hidden="true" className="mb-2" color="var(--ht-primary)" /><h3 className="h5">{t}</h3><p className="mb-0 text-body-secondary">{d}</p>
          </div></div></div>
        ))}
      </div>
      <h2 className="h3">Feature highlights</h2>
      <div className="row g-3">
        {features.map(([Icon, t]) => (
          <div className="col-sm-6 col-lg-3" key={t}><div className="card h-100 card-body d-flex flex-row gap-2 align-items-center">
            <Icon size={20} aria-hidden="true" color="var(--ht-primary)" /> {t}</div></div>
        ))}
      </div>
      <Disclaimer />
    </>
  );
}
