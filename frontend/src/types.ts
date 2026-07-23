export type SaleStatus = "active" | "inactive" | "terminated";
export type DealerStatus = "active" | "inactive" | "suspended";
export type ContactStatus = "active" | "inactive";
export type ContactRole = "owner" | "director" | "supervisor" | "manager" | "other";
export type OpportunityStatus = "new" | "qualified" | "proposal" | "negotiation" | "won" | "lost";

export interface Page<T> { items: T[]; total: number; limit: number; offset: number }
export interface Sale {
  id: string; name: string; email: string; phone: string | null; area: string | null;
  experience_years: number | null; role: string | null; gender: string | null;
  status: SaleStatus; created_at: string; updated_at: string;
}
export interface Contact {
  id: string; dealer_id: string; name: string; role: ContactRole; email: string | null;
  phone: string | null; gender: string | null; is_primary: boolean;
  status: ContactStatus; created_at: string; updated_at: string;
}
export interface Dealer {
  id: string; sale_id: string; code: string; name: string; email: string | null;
  phone: string | null; address: string | null; postcode: string | null;
  status: DealerStatus; created_at: string; updated_at: string; contacts?: Contact[];
}
export interface Opportunity {
  id: string; dealer_id: string; title: string; description: string | null;
  expected_value: string; actual_value: string | null; status: OpportunityStatus;
  expected_close_date: string; closed_at: string | null; lost_reason: string | null;
  created_at: string; updated_at: string;
}
export interface Dashboard {
  open_opportunities: number; open_pipeline_value: string; actual_won_value: string;
  opportunities_by_status: Record<OpportunityStatus, number>;
}
export interface ApiErrorShape {
  error?: { code?: string; message?: string; details?: unknown };
  detail?: string;
}
