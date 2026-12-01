import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Eye, Trash2 } from "lucide-react";
import { api } from "../services/api.js";
import { Notice, fmtDate, topLabel, ROUTE_LABEL } from "../components/Common.jsx";

export default function HistoryPage() {
  const nav = useNavigate();
  const [items, setItems] = useState(null);
  const [msg, setMsg] = useState({});
  const [confirmId, setConfirmId] = useState(null);
  const load = () => api.history().then((d) => setItems(d.predictions)).catch((e) => setMsg({ err: e.message }));
  useEffect(() => { load(); }, []);

  async function del(id) {
    try { await api.remove(id); setMsg({ ok: "Assessment deleted." }); setItems((p) => p.filter((x) => x.id !== id)); }
    catch (e) { setMsg({ err: e.message }); }
    setConfirmId(null);
  }

  return (
    <>
      <h1>Prediction history</h1>
      <Notice kind={msg.err ? "danger" : "success"}>{msg.err || msg.ok}</Notice>
      {items && items.length === 0 && <div className="card card-body">No saved assessments yet. <Link to="/check">Start a symptom check</Link>.</div>}
      {items && items.length > 0 && (
        <div className="card table-responsive">
          <table className="table align-middle mb-0">
            <thead><tr><th>Date</th><th>Symptoms</th><th>Top suggestion</th><th>Method</th><th>Actions</th></tr></thead>
            <tbody>
              {items.map((x) => (
                <tr key={x.id}>
                  <td>{fmtDate(x.created_at)}</td><td>{x.symptoms.join(", ")}</td>
                  <td>{x.emergency_level && x.emergency_level !== "none" && <span className="badge text-bg-danger me-1">{x.emergency_level}</span>}{topLabel(x)}</td><td>{ROUTE_LABEL[x.route] || x.route}</td>
                  <td>
                    {confirmId === x.id ? (
                      <div className="d-flex gap-2 align-items-center flex-wrap" role="alertdialog" aria-label="Confirm delete">
                        <span>Delete this assessment?</span>
                        <button className="btn btn-danger btn-sm" onClick={() => del(x.id)}>Yes, delete</button>
                        <button className="btn btn-outline-secondary btn-sm" onClick={() => setConfirmId(null)}>Cancel</button>
                      </div>
                    ) : (
                      <div className="d-flex gap-2">
                        <button className="btn btn-outline-primary btn-sm d-inline-flex gap-1 align-items-center" onClick={() => nav("/reports", { state: { id: x.id } })}><Eye size={16} aria-hidden="true" /> View</button>
                        <button className="btn btn-outline-danger btn-sm d-inline-flex gap-1 align-items-center" onClick={() => setConfirmId(x.id)}><Trash2 size={16} aria-hidden="true" /> Delete</button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
