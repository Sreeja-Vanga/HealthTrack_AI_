import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Notice } from "../components/Common.jsx";
import { useAuth } from "../hooks/useAuth.jsx";

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function AuthForm({ mode }) {
  const reg = mode === "register";
  const { login, register } = useAuth();
  const nav = useNavigate();
  const loc = useLocation();
  const [f, setF] = useState({ full_name: "", email: "", password: "", confirm_password: "" });
  const [err, setErr] = useState(loc.state?.notice || "");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    if (busy) return;
    if (reg && !f.full_name.trim()) return setErr("Enter your full name.");
    if (!EMAIL.test(f.email.trim())) return setErr("Enter a valid email address.");
    if (!f.password) return setErr("Enter your password.");
    if (reg && f.password.length < 8) return setErr("Password must be at least 8 characters.");
    if (reg && f.password !== f.confirm_password) return setErr("Passwords do not match.");
    setBusy(true); setErr("");
    try {
      await (reg ? register(f) : login({ email: f.email, password: f.password }));
      nav(loc.state?.from || "/dashboard", { replace: true });
    } catch (ex) { setErr(ex.message); setBusy(false); }
  }

  return (
    <div className="card mx-auto my-4" style={{ maxWidth: 460 }}>
      <form className="card-body p-4" onSubmit={submit} noValidate>
        <h1 className="h3">{reg ? "Create your account" : "Welcome back"}</h1>
        <Notice>{err}</Notice>
        {reg && (<div className="mb-3"><label className="form-label" htmlFor="fn">Full name</label>
          <input id="fn" className="form-control" autoComplete="name" value={f.full_name} onChange={set("full_name")} /></div>)}
        <div className="mb-3"><label className="form-label" htmlFor="em">Email address</label>
          <input id="em" type="email" className="form-control" autoComplete="email" value={f.email} onChange={set("email")} /></div>
        <div className="mb-3"><label className="form-label" htmlFor="pw">Password</label>
          <input id="pw" type="password" className="form-control" autoComplete={reg ? "new-password" : "current-password"} value={f.password} onChange={set("password")} />
          {reg && <div className="form-text">At least 8 characters.</div>}</div>
        {reg && (<div className="mb-3"><label className="form-label" htmlFor="cp">Confirm password</label>
          <input id="cp" type="password" className="form-control" autoComplete="new-password" value={f.confirm_password} onChange={set("confirm_password")} /></div>)}
        <button className="btn btn-primary w-100" disabled={busy}>{busy ? "Please wait…" : reg ? "Create account" : "Log in"}</button>
        <p className="text-center mt-3 mb-0">
          {reg ? <>Already registered? <Link to="/login">Log in</Link></> : <>New here? <Link to="/register">Create an account</Link></>}
        </p>
      </form>
    </div>
  );
}
export const Login = () => <AuthForm mode="login" />;
export const Register = () => <AuthForm mode="register" />;
