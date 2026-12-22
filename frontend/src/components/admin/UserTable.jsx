import { Link } from "react-router-dom";

export default function UserTable({ users, onStatusChange }) {
  if (!users.length) return <div className="admin-empty">No users match these filters.</div>;
  return (
    <div className="admin-table-wrap">
      <table className="admin-table">
        <thead><tr><th>User</th><th>Role</th><th>Registered</th><th>Last login</th><th>Status</th><th>Actions</th></tr></thead>
        <tbody>
          {users.map((user) => (
            <tr key={user.id}>
              <td><Link className="admin-user-link" to={`/admin/users/${user.id}`}>{user.name}</Link><small>{user.email}</small></td>
              <td>{user.role}</td>
              <td>{formatDate(user.created_at)}</td>
              <td>{formatDate(user.last_login_at)}</td>
              <td><span className={`account-pill ${user.account_status}`}>{user.account_status}</span></td>
              <td>{user.role === "admin" ? <span className="admin-protected-label">Protected</span> : <button className="admin-text-button" type="button" onClick={() => onStatusChange(user)}>{user.account_status === "active" ? "Deactivate" : "Activate"}</button>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function formatDate(value) {
  return value ? new Date(value).toLocaleString() : "Never";
}
