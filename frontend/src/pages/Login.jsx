import { Link, useNavigate } from "react-router-dom";
import { useState } from "react";
import api, { setAuthToken } from "../services/api.js";
import { Eye, EyeOff, HeartPulse, PhoneCall } from "lucide-react";

export default function Login() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [status, setStatus] = useState("");

  async function submit(event) {
    event.preventDefault();
    try {
      const response = await api.post("/auth/login", { email, password });
      setAuthToken(response.data.access_token);
      localStorage.setItem("safelife_token", response.data.access_token);
      setStatus("Login successful.");
      navigate("/home", { replace: true });
    } catch (error) {
      setStatus(error.response?.data?.detail || "Login failed. Check the backend and MongoDB configuration.");
    }
  }

  return (
    <main className="auth-shell">
      <Link className="auth-brand" to="/home" aria-label="Open SAFELIFE AI home page"><span className="brand-mark"><HeartPulse size={24} /></span><strong>SAFELIFE <b>AI</b></strong></Link>
      <form className="auth-card" onSubmit={submit}>
        <span className="eyebrow">Welcome back</span>
        <h1>Log in</h1>
        <label>Email<input type="email" required placeholder="you@example.com" value={email} onChange={(event)=>setEmail(event.target.value)} /></label>
        <label>Password
          <span className="password-field">
            <input
              type={showPassword ? "text" : "password"}
              required
              placeholder="Your password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
            <button
              type="button"
              className="password-toggle"
              onClick={() => setShowPassword((visible) => !visible)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              title={showPassword ? "Hide password" : "Show password"}
            >
              {showPassword ? <EyeOff size={20} /> : <Eye size={20} />}
            </button>
          </span>
        </label>
        <button className="primary-button" type="submit">Log in</button>
        {status && <p role="status">{status}</p>}
        <p>New to SAFELIFE AI? <Link to="/register">Create an account</Link></p>
        <a className="auth-emergency" href="tel:112"><PhoneCall size={18} /> Emergency? Call 112 now</a>
      </form>
    </main>
  );
}
