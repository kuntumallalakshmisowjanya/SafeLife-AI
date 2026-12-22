import { Link } from "react-router-dom";
import { Ambulance, Car, ShieldCheck, UserRound, Activity } from "lucide-react";
import CategoryCard from "../components/CategoryCard.jsx";

export default function Dashboard() {
  return (
    <main className="page-shell">
      <div className="page-heading"><span>Emergency dashboard</span><h1>How can we help?</h1></div>
      <div className="dashboard-grid">
        <CategoryCard icon={Ambulance} title="Medical Emergency" text="Hospital and urgent medical support." to="/medical" tone="red" />
        <CategoryCard icon={Car} title="Road Accident" text="Report an accident and get guidance." to="/road-accident" />
        <CategoryCard icon={ShieldCheck} title="Women Safety" text="SOS and trusted contact support." to="/women-safety" tone="purple" />
        <CategoryCard icon={UserRound} title="Elderly Assistance" text="Simple emergency help." to="/elderly" tone="green" />
      </div>
      <section className="dashboard-section"><h2>Recent activity</h2><div className="empty-state"><Activity /> No emergency requests recorded yet.</div><div className="dashboard-links"><Link to="/contacts">Emergency contacts</Link><Link to="/history">Emergency history</Link><Link to="/profile">User profile</Link></div></section>
    </main>
  );
}
