import { NavLink } from "react-router-dom";
import { Activity, ChartNoAxesCombined, HeartPulse, LayoutDashboard, LogIn, Siren, Users } from "lucide-react";

const links = [
  ["/admin/dashboard", "Overview", LayoutDashboard],
  ["/admin/users", "Users", Users],
  ["/admin/login-activity", "Login activity", LogIn],
  ["/admin/emergencies", "Emergency reports", Siren],
  ["/admin/analytics", "Analytics", ChartNoAxesCombined],
];

export default function AdminSidebar() {
  return (
    <aside className="admin-sidebar">
      <a className="admin-brand" href="/home"><span className="brand-mark"><HeartPulse /></span><span>SAFELIFE <b>ADMIN</b></span></a>
      <span className="admin-nav-label">MANAGEMENT</span>
      <nav>
        {links.map(([to, label, Icon]) => (
          <NavLink key={to} to={to} className={({ isActive }) => isActive ? "admin-side-link active" : "admin-side-link"}>
            <Icon size={18} /><span>{label}</span>
          </NavLink>
        ))}
      </nav>
      <a className="admin-back-link" href="/home"><Activity size={18} /> Back to SAFELIFE</a>
    </aside>
  );
}
