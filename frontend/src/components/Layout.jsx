import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { Activity, FileText, History, LayoutDashboard, LogOut, Stethoscope, User } from "lucide-react";
import { useAuth } from "../hooks/useAuth.jsx";

const links = [
  ["/dashboard", "Dashboard", LayoutDashboard], ["/check", "Symptom Checker", Stethoscope],
  ["/history", "Prediction History", History], ["/reports", "Reports", FileText], ["/profile", "My Profile", User],
];

export default function Layout() {
  const { user, logout } = useAuth();
  const nav = useNavigate();
  const out = () => { logout(); nav("/"); };
  return (
    <div className="d-flex flex-column min-vh-100">
      <nav className="navbar bg-body-tertiary border-bottom px-3" aria-label="Main">
        <Link to="/" className="navbar-brand brand d-flex align-items-center gap-2"><Activity aria-hidden="true" /> HealthTrack AI</Link>
        <div className="d-flex gap-2 align-items-center">
          {user ? (
            <>
              <span className="d-none d-sm-inline text-body-secondary">Hi, {user.full_name.split(" ")[0]}</span>
              <button className="btn btn-outline-primary btn-sm d-flex gap-1 align-items-center" onClick={out}><LogOut size={16} aria-hidden="true" /> Log out</button>
            </>
          ) : (
            <>
              <Link className="btn btn-outline-primary btn-sm" to="/login">Log in</Link>
              <Link className="btn btn-primary btn-sm" to="/register">Register</Link>
            </>
          )}
        </div>
      </nav>
      <div className="container-xl flex-grow-1 py-3">
        <div className="row">
          {user && (
            <aside className="col-lg-3 col-xl-2 mb-3">
              <ul className="nav nav-pills flex-lg-column sidebar gap-1" aria-label="Sections">
                {links.map(([to, label, Icon]) => (
                  <li className="nav-item" key={to}>
                    <NavLink to={to} className="nav-link"><Icon size={18} aria-hidden="true" /> {label}</NavLink>
                  </li>
                ))}
              </ul>
            </aside>
          )}
          <main className={user ? "col-lg-9 col-xl-10" : "col-12"} id="main"><Outlet /></main>
        </div>
      </div>
      <footer className="border-top py-3 text-center text-body-secondary small">
        HealthTrack AI · Educational demo · <a href="mailto:hello@healthtrack.example">hello@healthtrack.example</a>
      </footer>
    </div>
  );
}
