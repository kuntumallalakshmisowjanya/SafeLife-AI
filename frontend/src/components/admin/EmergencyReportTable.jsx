import { formatDate } from "./UserTable.jsx";

export default function EmergencyReportTable({ reports }) {
  if (!reports.length) return <div className="admin-empty">No emergency reports for these filters.</div>;
  return (
    <div className="admin-table-wrap">
      <table className="admin-table">
        <thead><tr><th>Request</th><th>Type</th><th>Summary</th><th>Status</th><th>Location consent</th><th>Created</th></tr></thead>
        <tbody>{reports.map((report) => (
          <tr key={report.request_id}>
            <td>{report.request_id}</td>
            <td>{report.emergency_type || "—"}</td>
            <td className="report-description">{report.description}</td>
            <td>{report.status || "—"}</td>
            <td>{report.location_consent ? "Granted" : "No"}</td>
            <td>{formatDate(report.created_at)}</td>
          </tr>
        ))}</tbody>
      </table>
    </div>
  );
}
