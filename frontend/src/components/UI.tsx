import { AlertCircle, LoaderCircle, X } from "lucide-react";
import type { FormEvent, ReactNode } from "react";

export function PageHeader({ eyebrow, title, subtitle, action }: { eyebrow: string; title: string; subtitle: string; action?: ReactNode }) {
  return <header className="page-header"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{subtitle}</p></div>{action}</header>;
}

export function ErrorNotice({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return <div className="error-notice" role="alert"><AlertCircle size={18}/><div><strong>Action needed</strong><p>{message}</p></div>{onRetry && <button className="text-button" onClick={onRetry}>Try again</button>}</div>;
}

export function LoadingBlock() { return <div className="loading-block"><LoaderCircle className="spin" size={20}/> Loading live CRM data…</div>; }
export function EmptyState({ title, detail, action }: { title: string; detail: string; action?: ReactNode }) { return <div className="empty-state"><span>—</span><h3>{title}</h3><p>{detail}</p>{action}</div>; }

export function StatusBadge({ status }: { status: string }) { return <span className={`status status-${status}`}>{status.replaceAll("_", " ")}</span>; }

export function Modal({ title, description, children, onClose }: { title: string; description?: string; children: ReactNode; onClose: () => void }) {
  return <div className="modal-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && onClose()}><section className="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title"><header><div><div className="eyebrow">CRM action</div><h2 id="modal-title">{title}</h2>{description && <p>{description}</p>}</div><button className="icon-button" onClick={onClose} aria-label="Close dialog"><X size={20}/></button></header>{children}</section></div>;
}

export function FormActions({ busy, label, onCancel }: { busy: boolean; label: string; onCancel: () => void }) { return <div className="form-actions"><button type="button" className="button secondary" onClick={onCancel}>Cancel</button><button className="button primary" disabled={busy}>{busy ? "Saving…" : label}</button></div>; }

export function SubmitForm({ onSubmit, children, className = "form-grid" }: { onSubmit: (event: FormEvent<HTMLFormElement>) => void; children: ReactNode; className?: string }) { return <form className={className} onSubmit={onSubmit}>{children}</form>; }

// The data dictionary defines a shared monetary unit but no currency code, so
// values are deliberately displayed without inventing a currency symbol.
export const formatMoney = (value: string | number | null) => new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 }).format(Number(value ?? 0));
export const formatDate = (value: string | null) => value ? new Intl.DateTimeFormat("en", { dateStyle: "medium" }).format(new Date(/^\d{4}-\d{2}-\d{2}$/.test(value) ? `${value}T00:00:00` : value)) : "—";
