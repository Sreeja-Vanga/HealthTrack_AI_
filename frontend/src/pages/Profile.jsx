import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../services/api.js";
import { useAuth } from "../hooks/useAuth.jsx";
import { Notice } from "../components/Common.jsx";

export default function Profile() {
  const { user, setUser, logout } = useAuth();
  const nav = useNavigate();
  const [f, setF] = useState({ full_name: user.full_name, email: user.email });
  const [pw, setPw] = useState({ current_password: "", new_password: "" });
  const [msg, setMsg] = useState({});
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.profile().then(setUser).catch(() => {}); }, [setUser]);

  async function saveDetails(e) {
    e.preventDefault(); setBusy(true); setMsg({});
    try { setUser(await api.updateProfile(f)); setMsg({ ok: "Profile updated." }); } catch (x) { setMsg({ err: x.message }); }
    setBusy(false);
  }
  async function changePw(e) {
    e.preventDefault(); setBusy(true); setMsg({});
    try { await api.updateProfile({ ...f, ...pw }); setPw({ current_password: "", new_password: "" }); setMsg({ ok: "Password updated." }); }
    catch (x) { setMsg({ err: x.message }); }
    setBusy(false);
  }

  return (
    <>
      <h1>Profile &amp; settings</h1>
      <Notice kind={msg.err ? "danger" : "success"}>{msg.err || msg.ok}</Notice>
      <form className="card card-body mb-3" onSubmit={saveDetails}>
        <h2 className="h5">Account details</h2>
        <label className="form-label" htmlFor="pn">Full name</label>
        <input id="pn" className="form-control mb-3" value={f.full_name} onChange={(e) => setF({ ...f, full_name: e.target.value })} />
        <label className="form-label" htmlFor="pe">Email address</label>
        <input id="pe" type="email" className="form-control mb-3" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} />
        <div><button className="btn btn-primary" disabled={busy}>Save changes</button></div>
        <p className="small text-body-secondary mt-3 mb-0">Saved assessments: {user.assessment_count ?? 0}. We store only your name, email, a password hash and the assessments you choose to save.</p>
      </form>
      <form className="card card-body mb-3" onSubmit={changePw}>
        <h2 className="h5">Change password</h2>
        <label className="form-label" htmlFor="cp">Current password</label>
        <input id="cp" type="password" autoComplete="current-password" className="form-control mb-3" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} />
        <label className="form-label" htmlFor="np">New password</label>
        <input id="np" type="password" autoComplete="new-password" className="form-control mb-3" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} />
        <div><button className="btn btn-primary" disabled={busy || !pw.new_password}>Update password</button></div>
      </form>
      <button className="btn btn-outline-danger" onClick={() => { logout(); nav("/"); }}>Log out</button>
    </>
  );
}
