import { LogOut, RefreshCw } from "lucide-react";
import { useLocation, useNavigate } from "react-router-dom";
import { setAuthToken } from "../../services/api.js";

const titles = {
  "/admin/dashboard": "Dashboard overview",
  "/admin/users": "User management",
  "/admin/login-activity": "Login activity",
  "/admin/emergencies": "Emergency reports",
  "/admin/analytics": "Platform analytics",
};

export default function AdminNavbar() {
  const location = useLocation();
  const navigate = useNavigate();
  function logout() {
    sessionStorage.removeItem("safelife_admin_token");
    setAuthToken(null);
    navigate("/admin/login", { replace: true });
  }
  return (
    <header className="admin-topbar">
      <div><span className="admin-kicker">SAFELIFE AI / ADMIN</span><h1>{titles[location.pathname] || "Administration"}</h1></div>
      <div className="admin-top-actions">
        <button className="admin-icon-button" type="button" onClick={() => window.location.reload()} aria-label="Refresh page"><RefreshCw size={17} /></button>
        <button className="admin-logout" type="button" onClick={logout}><LogOut size={17} /> Sign out</button>
      </div>
    </header>
  );
}
