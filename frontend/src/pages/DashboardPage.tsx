import { ArrowRight, Target } from "lucide-react";
import { Link } from "react-router-dom";

import { api } from "../api";
import { EmptyState, ErrorNotice, formatMoney, LoadingBlock, PageHeader, StatusBadge } from "../components/UI";
import { useApi } from "../hooks";
import type { OpportunityStatus } from "../types";

const stages: OpportunityStatus[] = ["new", "qualified", "proposal", "negotiation", "won", "lost"];

export function DashboardPage() {
  const { data, loading, error, reload } = useApi(api.dashboard, []);
  return <div className="page"><PageHeader eyebrow="Live book of business" title="Revenue desk" subtitle="A current view of pipeline momentum and realized value." action={<Link className="button primary" to="/opportunities">Work pipeline <ArrowRight size={16}/></Link>}/>
    {loading && <LoadingBlock/>}{error && <ErrorNotice message={error} onRetry={reload}/>} {data && <>
      <section className="dashboard-hero"><div className="hero-primary"><span>Open pipeline</span><strong>{formatMoney(data.open_pipeline_value)}</strong><p>{data.open_opportunities} opportunities are still in motion.</p></div><div className="hero-secondary"><span>Actual won value</span><strong>{formatMoney(data.actual_won_value)}</strong><div className="signal-line"><i/><span>Closed and recorded</span></div></div></section>
      <section className="section-block"><div className="section-title"><div><span className="eyebrow">Pipeline rail</span><h2>Stage distribution</h2></div><Target size={22}/></div>
        <div className="stage-grid">{stages.map((stage, index) => <div className="stage-cell" key={stage}><div className="stage-index">{String(index + 1).padStart(2,"0")}</div><StatusBadge status={stage}/><strong>{data.opportunities_by_status[stage] ?? 0}</strong></div>)}</div>
        {!data.open_opportunities && !data.actual_won_value && <EmptyState title="No opportunity data yet" detail="Create an opportunity to activate the revenue desk." action={<Link className="button primary" to="/opportunities">Create opportunity</Link>}/>} 
      </section>
    </>}
  </div>;
}
