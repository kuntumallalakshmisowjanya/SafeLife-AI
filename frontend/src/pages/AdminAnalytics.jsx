import { useEffect, useState } from "react";
import api from "../services/api.js";
import AnalyticsChart from "../components/admin/AnalyticsChart.jsx";

export default function AdminAnalytics() {
  const [registrations, setRegistrations] = useState([]);
  const [logins, setLogins] = useState([]);
  const [categories, setCategories] = useState([]);
  const [monthly, setMonthly] = useState([]);
  const [error, setError] = useState("");

  async function load() {
    try {
      const [registrationResult, loginResult, emergencyResult] = await Promise.all([
        api.get("/admin/registration-analytics", { params: { days: 30 } }),
        api.get("/admin/login-analytics", { params: { days: 30 } }),
        api.get("/admin/emergency-analytics"),
      ]);
      setRegistrations(registrationResult.data.registrations);
      setLogins(loginResult.data.logins);
      setCategories(emergencyResult.data.categories);
      setMonthly(emergencyResult.data.monthly_requests);
      setError("");
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Could not load analytics from MongoDB.");
    }
  }
  useEffect(() => { load(); }, []);

  return (
    <main className="admin-content">
      <div className="admin-page-heading"><div><p>Aggregated from real MongoDB records</p><h2>Analytics</h2></div><button className="admin-button" onClick={load}>Refresh analytics</button></div>
      {error && <div className="admin-error" role="alert">{error}</div>}
      <div className="admin-charts-grid">
        <AnalyticsChart title="User registration growth · 30 days" data={registrations} kind="line" />
        <AnalyticsChart title="Daily successful logins · 30 days" data={logins} kind="bar" dataKey="events" />
        <AnalyticsChart title="Emergency category distribution" data={categories} kind="pie" categoryKey="category" />
        <AnalyticsChart title="Monthly emergency requests" data={monthly} kind="line" categoryKey="month" />
      </div>
    </main>
  );
}
