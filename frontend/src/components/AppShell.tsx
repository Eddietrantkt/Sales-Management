import { Building2, ChartNoAxesCombined, Menu, Target, UsersRound, X } from "lucide-react";
import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";

const nav = [
  ["/", "Overview", ChartNoAxesCombined],
  ["/sales", "Sales", UsersRound],
  ["/dealers", "Dealers", Building2],
  ["/opportunities", "Opportunities", Target],
] as const;

export function AppShell() {
  const [open, setOpen] = useState(false);
  return <div className="app-shell">
    <button className="mobile-menu" onClick={() => setOpen(true)} aria-label="Open navigation"><Menu/></button>
    <aside className={open ? "sidebar open" : "sidebar"}>
      <div className="brand"><div className="brand-mark">N</div><div><strong>Northstar</strong><span>CRM operations</span></div><button className="sidebar-close" onClick={() => setOpen(false)} aria-label="Close navigation"><X/></button></div>
      <div className="nav-label">Workspace</div>
      <nav>{nav.map(([to, label, Icon]) => <NavLink key={to} to={to} end={to === "/"} onClick={() => setOpen(false)}><Icon size={18}/><span>{label}</span></NavLink>)}</nav>
      <div className="sidebar-foot"><span className="live-dot"/> Live FastAPI data<small>No mock records</small></div>
    </aside>
    {open && <div className="sidebar-scrim" onClick={() => setOpen(false)}/>}
    <main><div className="topline"><span>Sales operations / CRM MVP</span><span className="api-label">API v1</span></div><Outlet/></main>
  </div>;
}
