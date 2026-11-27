import { useEffect, useState } from "react";
import { NavLink, Navigate, Route, Routes } from "react-router-dom";
import { History, LayoutDashboard, ScanSearch, ShieldCheck } from "lucide-react";
import { api } from "./api.js";
import Inspect from "./pages/Inspect.jsx";
import HistoryPage from "./pages/History.jsx";
import InspectionDetail from "./pages/InspectionDetail.jsx";
import Dashboard from "./pages/Dashboard.jsx";

const NAV = [
  { to: "/inspect", label: "New inspection", icon: ScanSearch },
  { to: "/history", label: "History", icon: History },
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
];

function BackendStatus() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    api.health().then(setHealth).catch(() => setError(true));
  }, []);

  if (error) return <div className="status status-bad">Backend offline</div>;
  if (!health) return <div className="status">Connecting…</div>;
  const ready = health.defect_model && health.classifier_model;
  return (
    <div className={`status ${ready ? "status-ok" : "status-bad"}`}>
      {ready ? "Models loaded" : "Models missing"}
    </div>
  );
}

export default function App() {
  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <ShieldCheck size={26} />
          <div>
            <strong>VisionGuard</strong>
            <span>Defect inspection</span>
          </div>
        </div>
        <nav>
          {NAV.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}>
              <Icon size={18} />
              {label}
            </NavLink>
          ))}
        </nav>
        <BackendStatus />
      </aside>

      <main className="content">
        <Routes>
          <Route path="/" element={<Navigate to="/inspect" replace />} />
          <Route path="/inspect" element={<Inspect />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="/inspections/:id" element={<InspectionDetail />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="*" element={<Navigate to="/inspect" replace />} />
        </Routes>
      </main>
    </div>
  );
}
