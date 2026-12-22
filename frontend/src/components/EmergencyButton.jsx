import { PhoneCall } from "lucide-react";

export default function EmergencyButton() {
  return (
    <a className="emergency-fab" href="tel:112" aria-label="Call 112 emergency services">
      <PhoneCall size={20} /><span>Call 112</span>
    </a>
  );
}
