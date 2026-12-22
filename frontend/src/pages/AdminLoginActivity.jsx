import { useEffect, useState } from "react";
import api from "../services/api.js";
import LoginActivityTable from "../components/admin/LoginActivityTable.jsx";

export default function AdminLoginActivity() {
  const [logs, setLogs] = useState([]);
  const [loginStatus, setLoginStatus] = useState("");
  const [offset, setOffset] = useState(0);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState("");
  const limit = 50;

  async function load() {
    try {
      const { data } = await api.get("/admin/login-logs", { params: { login_status: loginStatus || undefined, limit, offset } });
      setLogs(data.logs);
      setTotal(data.total);
      setError("");
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Could not load login records.");
    }
  }
  useEffect(() => { load(); }, [offset]);

  return (
    <main className="admin-content">
      <div className="admin-page-heading"><div><p>Successful and failed events; no secrets or tokens</p><h2>Login activity</h2></div></div>
      <section className="admin-filter-bar"><label>Result<select value={loginStatus} onChange={(event) => { setLoginStatus(event.target.value); setOffset(0); }}><option value="">All events</option><option value="success">Successful</option><option value="failed">Failed</option></select></label><button className="admin-button" onClick={load}>Apply</button></section>
      {error && <div className="admin-error" role="alert">{error}</div>}
      <LoginActivityTable logs={logs} />
      <div className="admin-pagination"><span>{total} events</span><div><button className="admin-button secondary" disabled={!offset} onClick={() => setOffset(Math.max(0, offset - limit))}>Previous</button><button className="admin-button secondary" disabled={offset + limit >= total} onClick={() => setOffset(offset + limit)}>Next</button></div></div>
    </main>
  );
}
