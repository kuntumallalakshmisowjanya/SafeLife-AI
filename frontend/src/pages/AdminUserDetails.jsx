import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api from "../services/api.js";
import { formatDate } from "../components/admin/UserTable.jsx";

export default function AdminUserDetails() {
  const { userId } = useParams();
  const [user, setUser] = useState(null);
  const [logins, setLogins] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      api.get(`/admin/users/${userId}`),
      api.get(`/admin/users/${userId}/login-history`, { params: { limit: 10 } }),
    ]).then(([profile, activity]) => {
      setUser(profile.data);
      setLogins(activity.data.logs);
    }).catch((requestError) => setError(requestError.response?.data?.detail || "Could not load this user."));
  }, [userId]);

  if (error) return <main className="admin-content"><div className="admin-error">{error}</div><Link to="/admin/users">Back to users</Link></main>;
  if (!user) return <main className="admin-content"><div className="admin-empty">Loading user record...</div></main>;

  return (
    <main className="admin-content">
      <Link to="/admin/users" className="admin-back-link">← Back to users</Link>
      <div className="admin-page-heading"><div><p>Registered account</p><h2>{user.name}</h2></div><span className={`account-pill ${user.account_status}`}>{user.account_status}</span></div>
      <section className="admin-detail-grid">
        <article className="admin-panel"><h3>Account profile</h3><dl><dt>Email</dt><dd>{user.email}</dd><dt>Phone</dt><dd>{user.phone || "Not provided"}</dd><dt>Role</dt><dd>{user.role}</dd><dt>Registered</dt><dd>{formatDate(user.created_at)}</dd><dt>Last successful login</dt><dd>{formatDate(user.last_login_at)}</dd></dl></article>
        <article className="admin-panel"><h3>Recent login activity</h3>{logins.length ? logins.map((login) => <p className="admin-activity-row" key={login.id}><span>{login.login_status} · {login.authentication_method}</span><small>{formatDate(login.login_at)}</small></p>) : <div className="admin-empty compact">No login records.</div>}</article>
      </section>
      <section className="admin-panel admin-history-panel"><h3>Emergency history</h3>{user.emergency_history.length ? <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Request</th><th>Type</th><th>Status</th><th>Description</th><th>Date</th></tr></thead><tbody>{user.emergency_history.map((item) => <tr key={item.request_id}><td>{item.request_id}</td><td>{item.emergency_type}</td><td>{item.status}</td><td>{item.description}</td><td>{formatDate(item.created_at)}</td></tr>)}</tbody></table></div> : <div className="admin-empty compact">No emergency history.</div>}</section>
    </main>
  );
}
