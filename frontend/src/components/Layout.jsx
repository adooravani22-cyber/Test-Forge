import { NavLink } from "react-router-dom";
import { Activity, FlaskConical, Gauge, History } from "lucide-react";

const navItems = [
  { to: "/", label: "Overview", icon: Activity },
  { to: "/tester", label: "API Tester", icon: FlaskConical },
  { to: "/load", label: "Load Testing", icon: Gauge },
  { to: "/history", label: "Test History", icon: History },
];

export default function Layout({ children }) {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">TF</div>
          <div>
            <div className="brand-title">TestForge</div>
            <div className="brand-sub">API &amp; Load Lab</div>
          </div>
        </div>

        <nav className="nav-list">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `nav-link ${isActive ? "active" : ""}`
              }
            >
              <Icon size={16} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div>Local Demo Target</div>
          <code>http://127.0.0.1:8000/demo/items</code>
        </div>
      </aside>

      <main className="main-content">{children}</main>
    </div>
  );
}
