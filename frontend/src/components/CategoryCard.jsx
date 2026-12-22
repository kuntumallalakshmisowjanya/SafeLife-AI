import { Link } from "react-router-dom";
import { ArrowRight } from "lucide-react";

export default function CategoryCard({ icon: Icon, title, text, to, tone = "blue" }) {
  return (
    <Link className={`category-card ${tone}`} to={to}>
      <span className="category-icon"><Icon /></span>
      <div><h3>{title}</h3><p>{text}</p></div>
      <ArrowRight className="category-arrow" />
    </Link>
  );
}
