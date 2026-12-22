import { useEffect, useState } from "react";
import api from "../services/api.js";
import EmergencyReportTable from "../components/admin/EmergencyReportTable.jsx";

export default function AdminEmergencyReports() {
  const [reports, setReports] = useState([]);
  const [emergencyType, setEmergencyType] = useState("");
  const [requestStatus, setRequestStatus] = useState("");
  const [offset, setOffset] = useState(0);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState("");
  const limit = 25;

  async function load() {
    try {
      const { data } = await api.get("/admin/emergency-requests", { params: { emergency_type: emergencyType || undefined, request_status: requestStatus || undefined, limit, offset } });
      setReports(data.requests);
      setTotal(data.total);
      setError("");
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Could not load emergency reports.");
    }
  }
  useEffect(() => { load(); }, [offset]);

  return (
    <main className="admin-content">
      <div className="admin-page-heading"><div><p>Reports stored in MongoDB</p><h2>Emergency requests</h2></div></div>
      <section className="admin-filter-bar"><label>Emergency type<select value={emergencyType} onChange={(event) => { setEmergencyType(event.target.value); setOffset(0); }}><option value="">All types</option><option value="medical">Medical</option><option value="road_accident">Road accident</option><option value="women_safety">Women safety</option><option value="elderly">Elderly</option><option value="other">Other</option></select></label><label>Status<input value={requestStatus} onChange={(event) => setRequestStatus(event.target.value)} placeholder="e.g. processed" /></label><button className="admin-button" onClick={() => { setOffset(0); load(); }}>Apply</button></section>
      {error && <div className="admin-error" role="alert">{error}</div>}
      <EmergencyReportTable reports={reports} />
      <div className="admin-pagination"><span>{total} reports</span><div><button className="admin-button secondary" disabled={!offset} onClick={() => setOffset(Math.max(0, offset - limit))}>Previous</button><button className="admin-button secondary" disabled={offset + limit >= total} onClick={() => setOffset(offset + limit)}>Next</button></div></div>
    </main>
  );
}
