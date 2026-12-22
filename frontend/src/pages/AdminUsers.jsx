import { useEffect, useState } from "react";
import { Download, RefreshCw, Search } from "lucide-react";
import api from "../services/api.js";
import UserTable from "../components/admin/UserTable.jsx";

export default function AdminUsers() {
  const [users, setUsers] = useState([]);
  const [search, setSearch] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [offset, setOffset] = useState(0);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState("");
  const limit = 25;

  async function load() {
    setError("");
    try {
      const { data } = await api.get("/admin/users", { params: { search: search || undefined, start_date: startDate || undefined, end_date: endDate || undefined, limit, offset } });
      setUsers(data.users);
      setTotal(data.total);
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Could not load users.");
    }
  }

  useEffect(() => { load(); }, [offset]);

  async function updateStatus(user) {
    const next = user.account_status === "active" ? "deactivated" : "active";
    if (!window.confirm(`${next === "deactivated" ? "Deactivate" : "Activate"} ${user.name}'s account?`)) return;
    try {
      await api.patch(`/admin/users/${user.id}/status`, null, { params: { account_status: next } });
      await load();
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Could not update account status.");
    }
  }

  async function exportCsv() {
    try {
      const { data } = await api.get("/admin/export/users", { params: { search: search || undefined, start_date: startDate || undefined, end_date: endDate || undefined }, responseType: "blob" });
      const url = URL.createObjectURL(data);
      const link = document.createElement("a");
      link.href = url;
      link.download = "safelife-users.csv";
      link.click();
      URL.revokeObjectURL(url);
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Could not export users.");
    }
  }

  return (
    <main className="admin-content">
      <div className="admin-page-heading"><div><p>Authorized application-wide view</p><h2>Users</h2></div><div className="admin-page-actions"><button className="admin-button" onClick={load}><RefreshCw size={16} /> Refresh</button><button className="admin-button secondary" onClick={exportCsv}><Download size={16} /> Export CSV</button></div></div>
      <section className="admin-filter-bar">
        <label className="admin-search"><Search size={17} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search name or email" onKeyDown={(event) => event.key === "Enter" && (setOffset(0), load())} /></label>
        <label>From<input type="date" value={startDate} onChange={(event) => setStartDate(event.target.value)} /></label>
        <label>To<input type="date" value={endDate} onChange={(event) => setEndDate(event.target.value)} /></label>
        <button className="admin-button" onClick={() => { setOffset(0); load(); }}>Apply filters</button>
      </section>
      {error && <div className="admin-error" role="alert">{error}</div>}
      <UserTable users={users} onStatusChange={updateStatus} />
      <div className="admin-pagination"><span>{total ? `${offset + 1}-${Math.min(offset + limit, total)} of ${total}` : "0 users"}</span><div><button className="admin-button secondary" disabled={!offset} onClick={() => setOffset(Math.max(0, offset - limit))}>Previous</button><button className="admin-button secondary" disabled={offset + limit >= total} onClick={() => setOffset(offset + limit)}>Next</button></div></div>
    </main>
  );
}
