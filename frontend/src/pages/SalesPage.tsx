import { Plus, Search } from "lucide-react";
import { useMemo, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";

import { api } from "../api";
import { EmptyState, ErrorNotice, FormActions, LoadingBlock, Modal, PageHeader, StatusBadge, formatDate } from "../components/UI";
import { errorMessage, formObject, useApi } from "../hooks";

export function SalesPage() {
  const { data, loading, error, reload } = useApi(() => api.sales.list(), []);
  const [search, setSearch] = useState(""); const [open, setOpen] = useState(false); const [saving, setSaving] = useState(false); const [formError, setFormError] = useState<string|null>(null);
  const rows = useMemo(() => data?.items.filter((sale) => `${sale.name} ${sale.email} ${sale.area ?? ""}`.toLowerCase().includes(search.toLowerCase())) ?? [], [data, search]);
  async function submit(event: FormEvent<HTMLFormElement>) { event.preventDefault(); setSaving(true); setFormError(null); const values=formObject(event.currentTarget); try { await api.sales.create({ ...values, experience_years: values.experience_years ? Number(values.experience_years) : null, phone: values.phone || null, area: values.area || null, role: values.role || null, gender: values.gender || null }); setOpen(false); await reload(); } catch(error){ setFormError(errorMessage(error)); } finally { setSaving(false); } }
  return <div className="page"><PageHeader eyebrow="Account team" title="Sales" subtitle="People responsible for active Dealer relationships." action={<button className="button primary" onClick={() => setOpen(true)}><Plus size={16}/> Add Sale</button>}/>
    <div className="toolbar"><label className="search"><Search size={17}/><input value={search} onChange={(e)=>setSearch(e.target.value)} placeholder="Search name, email or area"/></label><span>{data?.total ?? 0} records</span></div>
    {loading&&<LoadingBlock/>}{error&&<ErrorNotice message={error} onRetry={reload}/>} {!loading&&!error&&rows.length===0&&<EmptyState title="No Sales found" detail="Create the first Sale or adjust your search."/>}
    {rows.length>0&&<div className="table-wrap"><table><thead><tr><th>Sale</th><th>Area</th><th>Role</th><th>Status</th><th>Updated</th></tr></thead><tbody>{rows.map(sale=><tr key={sale.id}><td><Link className="entity-link" to={`/sales/${sale.id}`}><strong>{sale.name}</strong><span>{sale.email}</span></Link></td><td>{sale.area??"—"}</td><td>{sale.role??"—"}</td><td><StatusBadge status={sale.status}/></td><td>{formatDate(sale.updated_at)}</td></tr>)}</tbody></table></div>}
    {open&&<Modal title="Create Sale" description="Create a business profile for Dealer relationships." onClose={()=>setOpen(false)}><form className="form-grid" onSubmit={submit}>{formError&&<ErrorNotice message={formError}/>}<label className="full">Name<input name="name" required maxLength={150}/></label><label>Email<input name="email" type="email" required/></label><label>Phone<input name="phone" maxLength={30}/></label><label>Area<input name="area" maxLength={100}/></label><label>Experience years<input name="experience_years" type="number" min="0" max="70"/></label><label>Role<input name="role" maxLength={50}/></label><label>Gender<input name="gender" maxLength={30}/></label><label>Status<select name="status"><option value="active">Active</option><option value="inactive">Inactive</option></select></label><FormActions busy={saving} label="Create Sale" onCancel={()=>setOpen(false)}/></form></Modal>}
  </div>;
}
