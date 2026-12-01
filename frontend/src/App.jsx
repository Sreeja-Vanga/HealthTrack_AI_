import { Route, Routes } from "react-router-dom";
import Layout from "./components/Layout.jsx";
import { Protected } from "./components/Common.jsx";
import Home from "./pages/Home.jsx";
import { Login, Register } from "./pages/Auth.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import SymptomChecker from "./pages/SymptomChecker.jsx";
import Results from "./pages/Results.jsx";
import HistoryPage from "./pages/History.jsx";
import Reports from "./pages/Reports.jsx";
import Profile from "./pages/Profile.jsx";

const P = (el) => <Protected>{el}</Protected>;
export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Home />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/check" element={<SymptomChecker />} />
        <Route path="/results" element={<Results />} />
        <Route path="/dashboard" element={P(<Dashboard />)} />
        <Route path="/history" element={P(<HistoryPage />)} />
        <Route path="/reports" element={P(<Reports />)} />
        <Route path="/profile" element={P(<Profile />)} />
        <Route path="*" element={<div className="py-5 text-center"><h1>Page not found</h1></div>} />
      </Route>
    </Routes>
  );
}
