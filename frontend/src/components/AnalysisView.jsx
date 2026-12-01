import { AlertOctagon, AlertTriangle, BookOpen, ExternalLink, Info } from "lucide-react";
import { ScoreBar, ROUTE_LABEL } from "./Common.jsx";

export function EmergencyBanner({ emergency }) {
  if (!emergency || emergency.level === "none") return null;
  const hard = emergency.level === "emergency";
  const Icon = hard ? AlertOctagon : AlertTriangle;
  return (
    <div className={`alert ${hard ? "alert-danger emergency" : "alert-warning"} mb-3`} role="alert">
      <div className="d-flex gap-2 align-items-start">
        <Icon size={24} className="flex-shrink-0" aria-hidden="true" />
        <div>
          <strong className="d-block">{emergency.headline}</strong>
          <ul className="mb-2 mt-1 ps-3">{emergency.triggers.map((t) => <li key={t.rule}>{t.message}</li>)}</ul>
          <small>{emergency.disclaimer}</small>
        </div>
      </div>
    </div>
  );
}

export function SymptomChips({ symptoms }) {
  return (
    <div className="d-flex flex-wrap gap-2 mt-2">
      {symptoms.map((s) => (
        <span className={`chip pe-3 ${s.supported === false ? "chip-rag" : ""}`} key={s.name} title={s.supported === false ? "Not supported by the prediction model: shown with medical sources only" : "Used by the prediction model"}>
          {s.name}
          {s.severity && <small className="ms-2 badge text-bg-light">{s.severity}</small>}
          {s.duration?.text && <small className="ms-1 badge text-bg-light">{s.duration.text}</small>}
        </span>
      ))}
    </div>
  );
}

export function Knowledge({ items }) {
  if (!items?.length) return null;
  return (
    <div className="card card-body mb-3">
      <h2 className="h5 d-flex gap-2 align-items-center"><BookOpen size={20} aria-hidden="true" /> Information from medical sources</h2>
      <p className="small text-body-secondary">General information for symptoms the prediction model does not cover. It does not tell you what is causing your symptoms.</p>
      {items.map((k) => (
        <section key={k.symptom} className="mb-3">
          <h3 className="h6">{k.symptom}{k.severity ? ` (${k.severity})` : ""}{k.duration?.text ? `, ${k.duration.text}` : ""}</h3>
          {!k.found && <div className="alert alert-secondary mb-0">{k.message}</div>}
          {k.summary && <div className="alert alert-info"><div>{k.summary}</div><small>{k.summary_note}</small></div>}
          {k.passages?.map((p, i) => (
            <figure className="source" key={i}>
              <blockquote className="mb-1">{p.text}</blockquote>
              <figcaption className="small">
                <strong>{p.title}</strong> · {p.publisher}<br />
                <a href={p.url} target="_blank" rel="noopener noreferrer" className="d-inline-flex gap-1 align-items-center">{p.url} <ExternalLink size={14} aria-hidden="true" /></a>
              </figcaption>
            </figure>
          ))}
        </section>
      ))}
    </div>
  );
}

/** Renders a full hybrid analysis payload (live result or a saved assessment's `analysis`). */
export default function AnalysisView({ a }) {
  return (
    <>
      <EmergencyBanner emergency={a.emergency} />
      <div className="card card-body mb-3">
        <div className="d-flex justify-content-between flex-wrap gap-2"><strong>Symptoms recognised</strong><span className="badge text-bg-secondary align-self-center">{ROUTE_LABEL[a.route] || a.route}</span></div>
        <SymptomChips symptoms={a.symptoms || []} />
        {a.negated?.length > 0 && <p className="small mt-3 mb-0"><strong>Reported as absent:</strong> {a.negated.map((n) => n.name).join(", ")}</p>}
        {a.notes?.map((n) => <p className="small text-body-secondary mb-0 mt-1" key={n}><Info size={14} aria-hidden="true" /> {n}</p>)}
      </div>
      {a.results?.length > 0 ? (
        <div className="card card-body mb-3">
          <h2 className="h5">Potential conditions (model scores)</h2>
          {a.route === "hybrid" && <p className="small text-body-secondary">Scores use only: {a.model_symptoms.join(", ")}.</p>}
          {a.results.map((r) => (
            <div className="mb-3" key={r.rank}>
              <div className="d-flex justify-content-between fw-semibold mb-1"><span>{r.rank}. {r.condition}</span><span>{r.model_score}%</span></div>
              <ScoreBar score={r.model_score} />
            </div>
          ))}
        </div>
      ) : (
        <div className="alert alert-secondary">No condition scores are shown: none of your recognised symptoms are supported by the prediction model, and they were not forced into it.</div>
      )}
      <Knowledge items={a.knowledge} />
      {a.limitations?.length > 0 && (
        <div className="card card-body mb-3"><h2 className="h6">Limitations of this assessment</h2><ul className="mb-0 small">{a.limitations.map((l) => <li key={l}>{l}</li>)}</ul></div>
      )}
    </>
  );
}
