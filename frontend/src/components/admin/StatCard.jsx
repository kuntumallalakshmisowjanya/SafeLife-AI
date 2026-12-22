export default function StatCard({ title, value, caption, icon: Icon }) {
  return (
    <article className="admin-stat-card">
      <div className="admin-stat-head"><span>{title}</span>{Icon && <span className="admin-stat-icon"><Icon size={19} /></span>}</div>
      <strong>{value ?? "—"}</strong>
      {caption && <small>{caption}</small>}
    </article>
  );
}
