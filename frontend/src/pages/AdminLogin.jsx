import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Eye, EyeOff, HeartPulse, ShieldCheck } from "lucide-react";
import api, { setAuthToken } from "../services/api.js";

export default function AdminLogin() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post("/auth/login", { email, password });
      setAuthToken(data.access_token);
      sessionStorage.setItem("safelife_admin_token", data.access_token);
      const profile = await api.get("/auth/me");
      if (profile.data.role !== "admin") {
        sessionStorage.removeItem("safelife_admin_token");
        setAuthToken(null);
        setError("This account is not authorized for administrator access.");
        return;
      }
      navigate("/admin/dashboard", { replace: true });
    } catch (requestError) {
      sessionStorage.removeItem("safelife_admin_token");
      setAuthToken(null);
      setError(requestError.response?.data?.detail || "Admin sign-in failed. Check your credentials and backend connection.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="admin-login-shell">
      <Link to="/home" className="admin-login-brand"><span className="brand-mark"><HeartPulse /></span><strong>SAFELIFE <b>AI</b></strong></Link>
      <form className="admin-login-card" onSubmit={submit}>
        <span className="admin-login-icon"><ShieldCheck /></span>
        <span className="admin-kicker">RESTRICTED ACCESS</span>
        <h1>Administrator sign in</h1>
        <p>Sign in with an administrator account provisioned by the backend.</p>
        <label>Email<input type="email" autoComplete="username" required value={email} onChange={(event) => setEmail(event.target.value)} placeholder="admin@example.com" /></label>
        <label>Password<span className="password-field">
          <input type={showPassword ? "text" : "password"} autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} />
          <button type="button" className="password-toggle" onClick={() => setShowPassword((value) => !value)} aria-label={showPassword ? "Hide password" : "Show password"}>
            {showPassword ? <EyeOff size={20} /> : <Eye size={20} />}
          </button>
        </span></label>
        {error && <div className="admin-error" role="alert">{error}</div>}
        <button type="submit" className="primary-button" disabled={busy}>{busy ? "Verifying..." : "Sign in securely"}</button>
        <Link className="admin-home-link" to="/home">Return to SAFELIFE AI</Link>
      </form>
    </main>
  );
}
