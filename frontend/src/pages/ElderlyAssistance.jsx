import { Link } from "react-router-dom";

export default function ElderlyAssistance() {
  return (
    <main className="page-shell elderly-page">
      <div className="page-heading"><span>Elderly assistance</span><h1>Easy emergency help</h1></div>
      <div className="elder-actions"><a href="tel:112">CALL 112</a><Link to="/contacts">Call emergency contact</Link><Link to="/emergency">I need help</Link></div>
    </main>
  );
}
