import { useEffect, useState } from "react";
import { Navigate, Outlet, useLocation } from "react-router-dom";
import api, { setAuthToken } from "../../services/api.js";
import AdminNavbar from "./AdminNavbar.jsx";
import AdminSidebar from "./AdminSidebar.jsx";

export default function AdminGuard() {
  const [state, setState] = useState({ loading: true, isAdmin: false });
  const location = useLocation();

  useEffect(() => {
    const token = sessionStorage.getItem("safelife_admin_token");
    setAuthToken(token);
    if (!token) {
      setState({ loading: false, isAdmin: false });
      return;
    }
    api.get("/auth/me")
      .then(({ data }) => setState({ loading: false, isAdmin: data.role === "admin" }))
      .catch(() => setState({ loading: false, isAdmin: false }));
  }, []);

  if (state.loading) return <main className="admin-loading" role="status">Verifying administrator access...</main>;
  if (!state.isAdmin) return <Navigate to="/admin/login" replace state={{ from: location.pathname }} />;

  return (
    <div className="admin-app">
      <AdminSidebar />
      <div className="admin-main">
        <AdminNavbar />
        <Outlet />
      </div>
    </div>
  );
}
