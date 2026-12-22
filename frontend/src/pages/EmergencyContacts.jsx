import { useEffect, useState } from "react";
import api from "../services/api.js";

export default function EmergencyContacts() {
  const [contacts,setContacts] = useState([]);
  const [status,setStatus] = useState("");
  useEffect(() => {
    api.get("/contacts").then((response)=>setContacts(response.data.contacts)).catch((error)=>setStatus(error.response?.data?.detail || "Login and MongoDB configuration are required."));
  }, []);
  return (
    <main className="page-shell"><div className="page-heading"><span>Trusted circle</span><h1>Emergency contacts</h1></div>{status && <div className="form-status" role="status">{status}</div>}<div className="dashboard-grid">{contacts.map((contact)=><article className="category-card" key={contact.id}><div><h3>{contact.name}</h3><p>{contact.phone}</p></div></article>)}</div>{!contacts.length && !status && <div className="empty-state">No emergency contacts recorded.</div>}</main>
  );
}
