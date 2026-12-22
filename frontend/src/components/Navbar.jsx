import { Link, NavLink, useLocation } from "react-router-dom";
import { ChevronDown, HeartPulse, Menu } from "lucide-react";
import { useState } from "react";

const assistanceLinks = [
  ["Report emergency", "/emergency"],
  ["AI emergency chat", "/assistant-chat"],
  ["AI health assistant", "/health-chat"],
  ["Medical emergency", "/medical"],
  ["Road accident", "/road-accident"],
  ["Women safety", "/women-safety"],
  ["Elderly assistance", "/elderly"],
  ["Nearby hospitals", "/hospitals"],
];

const accountLinks = [
  ["Dashboard", "/dashboard"],
  ["Emergency contacts", "/contacts"],
  ["Emergency history", "/history"],
  ["User profile", "/profile"],
];

export default function Navbar() {
  const [open, setOpen] = useState(false);
  const location = useLocation();
  if (location.pathname === "/login" || location.pathname === "/register" || location.pathname === "/admin/login") {
    return null;
  }
  return (
    <header className="navbar">
      <Link className="brand" to="/home" aria-label="SAFELIFE AI home">
        <span className="brand-mark"><HeartPulse size={24} /></span>
        <span>SAFELIFE <b>AI</b></span>
      </Link>
      <button className="menu-button" onClick={() => setOpen((value) => !value)} aria-label="Toggle navigation"><Menu /></button>
      <nav className={open ? "nav-links open" : "nav-links"} key={location.pathname}>
        <NavLink to="/home" onClick={() => setOpen(false)}>Home</NavLink>
        <details className="nav-dropdown">
          <summary>Assistance <ChevronDown size={15} /></summary>
          <div className="nav-dropdown-menu">
            {assistanceLinks.map(([label, path]) => <NavLink key={path} to={path} onClick={() => setOpen(false)}>{label}</NavLink>)}
          </div>
        </details>
        <details className="nav-dropdown">
          <summary>My account <ChevronDown size={15} /></summary>
          <div className="nav-dropdown-menu">
            {accountLinks.map(([label, path]) => <NavLink key={path} to={path} onClick={() => setOpen(false)}>{label}</NavLink>)}
          </div>
        </details>
        <NavLink to="/about" onClick={() => setOpen(false)}>About</NavLink>
        <Link className="nav-login" to="/login" onClick={() => setOpen(false)}>Log in</Link>
        <Link className="nav-login" to="/register" onClick={() => setOpen(false)}>Register</Link>
        <Link className="nav-admin-login" to="/admin/login" onClick={() => setOpen(false)}>Admin</Link>
      </nav>
    </header>
  );
}
