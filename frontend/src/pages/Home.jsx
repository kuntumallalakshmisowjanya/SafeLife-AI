import { Link } from "react-router-dom";
import { Activity, Ambulance, Car, ShieldCheck, UserRound, Siren, MapPin, Bot } from "lucide-react";
import CategoryCard from "../components/CategoryCard.jsx";

export default function Home() {
  return (
    <main>
      <section className="hero">
        <div className="hero-glow" />
        <div className="hero-copy">
          <span className="eyebrow"><Activity size={16} /> Agentic emergency assistance</span>
          <h1>Emergency help, <span>guided intelligently.</span></h1>
          <p>SAFELIFE AI understands the situation, activates relevant assistance agents and helps you reach the right support faster.</p>
          <div className="hero-actions">
            <Link className="primary-button" to="/emergency"><Siren /> Report Emergency</Link>
            <Link className="secondary-button" to="/assistant-chat"><Bot /> AI Assistant</Link>
            <a className="secondary-button" href="tel:112">Call 112</a>
          </div>
        </div>
        <div className="hero-panel">
          <div className="status-line"><span className="pulse-dot" /> Direct emergency calling available</div>
          <div className="signal-grid">
            <div><strong>112</strong><span>Official service</span></div>
            <div><strong>AI</strong><span>Situation analysis</span></div>
            <div><strong>GPS</strong><span>With permission</span></div>
          </div>
        </div>
      </section>
      <section className="section" id="assistance">
        <div className="section-heading"><span>Emergency categories</span><h2>Choose the support you need</h2></div>
        <div className="category-grid">
          <CategoryCard icon={Ambulance} title="Medical Emergency" text="Find hospitals and receive safe guidance." to="/medical" tone="red" />
          <CategoryCard icon={Car} title="Road Accident" text="Report incidents and get rescue guidance." to="/road-accident" />
          <CategoryCard icon={ShieldCheck} title="Women Safety" text="SOS calling and trusted contact assistance." to="/women-safety" tone="purple" />
          <CategoryCard icon={UserRound} title="Elderly Assistance" text="Simple, large-button help for older users." to="/elderly" tone="green" />
        </div>
      </section>
      <section className="section">
        <div className="section-heading"><span>AI assistants</span><h2>Get quick guidance</h2></div>
        <div className="category-grid">
          <CategoryCard icon={Bot} title="AI Emergency Assistant" text="Get practical emergency-safety guidance." to="/assistant-chat" tone="red" />
          <CategoryCard icon={Activity} title="AI Health Assistant" text="Ask general health information questions." to="/health-chat" tone="green" />
        </div>
      </section>
      <section className="section process">
        <div className="section-heading"><span>How it works</span><h2>One request. Coordinated assistance.</h2></div>
        <div className="process-grid">
          <article><span>01</span><h3>Describe or speak</h3><p>Share the emergency in English or Telugu.</p></article>
          <article><span>02</span><h3>AI classifies</h3><p>Relevant agents assess urgency and route the request.</p></article>
          <article><span>03</span><h3>Get assistance</h3><p>Review guidance, maps and approved notifications.</p></article>
        </div>
      </section>
      <section className="section architecture">
        <div><span className="eyebrow"><Bot size={16} /> Multi-agent system</span><h2>Built for real emergency workflows</h2><p>LangGraph coordinates detection, situation analysis, location, hospital search, communication and response coordination.</p></div>
        <div className="architecture-visual"><span><MapPin /> Location</span><span><Bot /> AI Agents</span><span><ShieldCheck /> Approval</span></div>
      </section>
    </main>
  );
}
