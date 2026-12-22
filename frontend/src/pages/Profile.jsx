import { useState } from "react";
import api from "../services/api.js";

export default function Profile() {
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setStatus("");
    setError("");
    try {
      const response = await api.post("/auth/change-password", {
        current_password: currentPassword,
        new_password: newPassword,
      });
      setStatus(response.data.message);
      setCurrentPassword("");
      setNewPassword("");
    } catch (requestError) {
      setError(requestError.response?.data?.detail || "Could not update your password.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="page-shell">
      <div className="page-heading"><span>Account</span><h1>Change password</h1><p>Use your temporary password here, then choose a new password for your account.</p></div>
      <form className="auth-card" onSubmit={submit}>
        <label>Current password<input type="password" autoComplete="current-password" required value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} /></label>
        <label>New password<input type="password" autoComplete="new-password" required minLength={8} maxLength={128} value={newPassword} onChange={(event) => setNewPassword(event.target.value)} /></label>
        {error && <p className="admin-error" role="alert">{error}</p>}
        {status && <p className="form-status" role="status">{status}</p>}
        <button className="primary-button" type="submit" disabled={busy}>{busy ? "Updating..." : "Update password"}</button>
      </form>
    </main>
  );
}
