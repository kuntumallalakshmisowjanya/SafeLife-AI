import { Link } from "react-router-dom";
import { formatDate } from "./UserTable.jsx";

export default function LoginActivityTable({ logs }) {
  if (!logs.length) return <div className="admin-empty">No login records for this selection.</div>;
  return (
    <div className="admin-table-wrap">
      <table className="admin-table">
        <thead><tr><th>User ID</th><th>Time</th><th>Result</th><th>Method</th></tr></thead>
        <tbody>{logs.map((log) => (
          <tr key={log.id}>
            <td>{log.user_id ? <Link to={`/admin/users/${log.user_id}`}>{log.user_id}</Link> : "Unknown account"}</td>
            <td>{formatDate(log.login_at)}</td>
            <td><span className={`account-pill ${log.login_status === "success" ? "active" : "deactivated"}`}>{log.login_status}</span></td>
            <td>{log.authentication_method || "—"}</td>
          </tr>
        ))}</tbody>
      </table>
    </div>
  );
}
