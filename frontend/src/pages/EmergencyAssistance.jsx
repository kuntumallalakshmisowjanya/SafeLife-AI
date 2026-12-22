import { useState } from "react";
import { AlertTriangle, Mic, MapPin, PhoneCall, Send } from "lucide-react";
import api from "../services/api.js";
import { useLocation } from "../hooks/useLocation.js";
import { useVoice } from "../hooks/useVoice.js";

const categories = [["medical","Medical"],["road_accident","Road Accident"],["women_safety","Women Safety"],["elderly","Elderly"],["other","Other"]];

export default function EmergencyAssistance({ defaultCategory = "" }) {
  const [category, setCategory] = useState(defaultCategory);
  const [description, setDescription] = useState("");
  const [language, setLanguage] = useState("en-IN");
  const [status, setStatus] = useState("");
  const [assistance, setAssistance] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const { location, error: locationError, loading: locating, requestLocation } = useLocation();
  const { error: voiceError, listening, start: startVoice } = useVoice(language);

  async function submit(event) {
    event.preventDefault();
    if (!category || description.trim().length < 5) {
      setStatus("Please select a category and describe the emergency.");
      return;
    }
    setAssistance(null);
    setSubmitting(true);
    setStatus("Processing emergency assistance...");
    try {
      const response = await api.post("/emergency/report", {
        description,
        category,
        language,
        location,
      });
      setAssistance(response.data);
      setStatus("");
    } catch (error) {
      setStatus(error.response?.data?.detail || "The assistance backend is unavailable. Call 112 for immediate danger.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="page-shell">
      <div className="page-heading"><span>Emergency assistance</span><h1>Tell us what happened</h1><p>For immediate danger, call 112 now.</p></div>
      <form className="emergency-form" onSubmit={submit}>
        <fieldset><legend>Emergency type</legend><div className="category-options">
          {categories.map(([value,label]) => <label key={value} className={category === value ? "selected" : ""}>
            <input type="radio" name="category" value={value} checked={category === value} onChange={() => setCategory(value)} />{label}
          </label>)}
        </div></fieldset>
        <label>Language<select value={language} onChange={(event) => setLanguage(event.target.value)}><option value="en-IN">English</option><option value="te-IN">Telugu</option></select></label>
        <label className="textarea-label">Describe the situation<textarea value={description} onChange={(event) => setDescription(event.target.value)} placeholder="Include location or immediate danger if safe to share..." /></label>
        <div className="form-actions">
          <button type="button" className="secondary-button" onClick={() => startVoice(setDescription)} disabled={listening}><Mic /> {listening ? "Listening..." : "Use voice"}</button>
          <button type="button" className="secondary-button" onClick={requestLocation} disabled={locating}><MapPin /> {locating ? "Getting location..." : location ? "Location added" : "Add location"}</button>
          <button className="primary-button" type="submit" disabled={submitting}><Send /> {submitting ? "Preparing assistance..." : "Submit request"}</button>
        </div>
        {status && <div className="form-status" role="status">{status}</div>}
        {(voiceError || locationError) && <div className="form-status" role="alert">{voiceError || locationError}</div>}
      </form>
      {assistance && (
        <section className="content-card agent-assistance" aria-live="polite" aria-labelledby="agent-assistance-title">
          <div className="agent-assistance-heading">
            <div>
              <span className="eyebrow">Emergency response workflow</span>
              <h2 id="agent-assistance-title">Agent assistance</h2>
            </div>
            <span className={`urgency-badge urgency-${assistance.urgency}`}>
              <AlertTriangle size={16} /> {assistance.urgency} priority
            </span>
          </div>
          <p>{assistance.assistance.guidance}</p>
          <h3>Suggested next steps</h3>
          <ul>{(assistance.assistance.recommended_actions || []).map((action) => <li key={action}>{action}</li>)}</ul>
          <h3>Agents involved</h3>
          <ul className="agent-list">{assistance.selected_agents.map((agent) => <li key={agent}>{agent.replaceAll("_", " ")}</li>)}</ul>
          <p className="agent-disclaimer">Automated guidance only; it cannot diagnose or replace emergency services.</p>
          <div className="agent-assistance-footer">
            <span>Request: {assistance.request_id}</span>
            <a className="primary-button" href="tel:112"><PhoneCall size={18} /> Call 112</a>
          </div>
        </section>
      )}
    </main>
  );
}
