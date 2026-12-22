import { useEffect, useState } from "react";
import api from "../services/api.js";

export default function EmergencyHistory() {
  const [history,setHistory] = useState([]);
  const [status,setStatus] = useState("");
  useEffect(() => {
    api.get("/emergency/history").then((response)=>setHistory(response.data.history || [])).catch((error)=>setStatus(error.response?.data?.detail || "Login and MongoDB configuration are required."));
  }, []);
  return (
    <main className="page-shell"><div className="page-heading"><span>Request records</span><h1>Emergency history</h1></div>{status && <div className="form-status" role="status">{status}</div>}<div className="dashboard-grid">{history.map((item)=><article className="category-card" key={item.request_id}><div><h3>{item.category}</h3><p>{item.description}</p></div></article>)}</div>{!history.length && !status && <div className="empty-state">No emergency requests recorded.</div>}</main>
  );
}
