import { useEffect, useState } from "react";
import { Activity, CheckCircle2, Clock3, LogIn, UserCheck, UserPlus, Users } from "lucide-react";
import api from "../services/api.js";
import StatCard from "../components/admin/StatCard.jsx";
import AnalyticsChart from "../components/admin/AnalyticsChart.jsx";

const cards = [
  ["total_registered_users", "Registered users", Users],
  ["total_successful_login_events", "Successful login events", LogIn],
  ["total_unique_logged_in_users", "Unique logged-in users", UserCheck],
  ["new_registrations_today", "Registrations today", UserPlus],
  ["login_events_today", "Logins today", Activity],
  ["total_emergency_requests", "Emergency requests", Clock3],
  ["pending_emergency_requests", "Pending requests", Clock3],
  ["completed_emergency_requests", "Completed requests", CheckCircle2],
];

export default function AdminDashboard() {
  const [stats, setStats] = useState(null);
  const [registrations, setRegistrations] = useState([]);
  const [categories, setCategories] = useState([]);
  const [error, setError] = useState("");

  async function load() {
    setError("");
    try {
      const [statsResult, registrationsResult, emergencyResult] = await Promise.all([
        api.get("/admin/dashboard/stats"),
        api.get("/admin/registration-analytics", { params: { days: 14 } }),
        api.get("/admin/emergency-analytics"),
      ]);
      setStats(statsResult.data);
      setRegistrations(registrationsResult.data.registrations);
      setCategories(emergencyResult.data.categories);
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Could not load live dashboard data.");
    }
  }

  useEffect(() => { load(); }, []);

  return (
    <main className="admin-content">
      <div className="admin-page-heading"><div><p>Live totals from MongoDB</p><h2>Platform overview</h2></div><button className="admin-button" onClick={load}>Refresh data</button></div>
      {error && <div className="admin-error" role="alert">{error}</div>}
      <div className="admin-stats-grid">
        {cards.map(([key, title, icon]) => <StatCard key={key} title={title} value={stats?.[key]?.toLocaleString()} icon={icon} />)}
      </div>
      <p className="admin-timezone">Calendar-day statistics use {stats?.timezone || "configured backend timezone"}.</p>
      <div className="admin-preview-charts">
        <AnalyticsChart title="Registrations — recent 14 days" data={registrations} kind="bar" />
        <AnalyticsChart title="Emergency categories" data={categories} kind="pie" categoryKey="category" />
      </div>
    </main>
  );
}
