import type { ApiErrorShape, Contact, Dashboard, Dealer, Opportunity, Page, Sale } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

export class ApiError extends Error {
  constructor(message: string, public status: number, public details?: unknown) { super(message); }
}

function validationSummary(details: unknown): string | null {
  if (!Array.isArray(details)) return null;
  const messages = details.slice(0, 3).flatMap((detail) => {
    if (!detail || typeof detail !== "object") return [];
    const item = detail as { location?: unknown; message?: unknown };
    if (typeof item.message !== "string") return [];
    const location = Array.isArray(item.location)
      ? item.location.filter((part) => part !== "body").join(".")
      : "";
    return `${location ? `${location}: ` : ""}${item.message}`;
  });
  return messages.length ? messages.join("; ") : null;
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...init?.headers },
    });
  } catch {
    throw new ApiError("Cannot reach the CRM API. Start FastAPI and try again.", 0);
  }
  if (!response.ok) {
    const isJson = response.headers.get("content-type")?.includes("application/json");
    const body = (isJson ? await response.json().catch(() => ({})) : {}) as ApiErrorShape;
    const fallback = response.status >= 500
      ? "The CRM API is unavailable. Check that FastAPI and PostgreSQL are running."
      : `Request failed with status ${response.status}.`;
    const message = body.error?.message ?? body.detail ?? fallback;
    const validation = validationSummary(body.error?.details);
    throw new ApiError(validation ? `${message}. ${validation}` : message, response.status, body.error?.details);
  }
  return response.json() as Promise<T>;
}

const query = (values: Record<string, string | number | undefined | null>) => {
  const params = new URLSearchParams();
  Object.entries(values).forEach(([key, value]) => value != null && value !== "" && params.set(key, String(value)));
  const text = params.toString();
  return text ? `?${text}` : "";
};

export const api = {
  dashboard: () => request<Dashboard>("/dashboard"),
  sales: {
    list: (status?: string) => request<Page<Sale>>(`/sales${query({ status, limit: 200 })}`),
    get: (id: string) => request<Sale>(`/sales/${id}`),
    create: (body: unknown) => request<Sale>("/sales", { method: "POST", body: JSON.stringify(body) }),
    update: (id: string, body: unknown) => request<Sale>(`/sales/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
    status: (id: string, body: unknown) => request<Sale>(`/sales/${id}/status`, { method: "POST", body: JSON.stringify(body) }),
  },
  dealers: {
    list: (filters: { sale_id?: string; status?: string } = {}) => request<Page<Dealer>>(`/dealers${query({ ...filters, limit: 200 })}`),
    get: (id: string) => request<Dealer>(`/dealers/${id}`),
    create: (body: unknown) => request<Dealer>("/dealers", { method: "POST", body: JSON.stringify(body) }),
    update: (id: string, body: unknown) => request<Dealer>(`/dealers/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
    reassign: (id: string, sale_id: string) => request<Dealer>(`/dealers/${id}/reassign`, { method: "POST", body: JSON.stringify({ sale_id }) }),
    contacts: (id: string) => request<Contact[]>(`/dealers/${id}/contacts`),
    createContact: (id: string, body: unknown) => request<Contact>(`/dealers/${id}/contacts`, { method: "POST", body: JSON.stringify(body) }),
    updateContact: (dealerId: string, contactId: string, body: unknown) => request<Contact>(`/dealers/${dealerId}/contacts/${contactId}`, { method: "PATCH", body: JSON.stringify(body) }),
    setPrimary: (dealerId: string, contactId: string) => request<Contact>(`/dealers/${dealerId}/contacts/${contactId}/primary`, { method: "POST" }),
    deactivateContact: (dealerId: string, contactId: string) => request<Contact>(`/dealers/${dealerId}/contacts/${contactId}/deactivate`, { method: "POST" }),
  },
  opportunities: {
    list: (filters: Record<string, string> = {}) => request<Page<Opportunity>>(`/opportunities${query({ ...filters, limit: 200 })}`),
    get: (id: string) => request<Opportunity>(`/opportunities/${id}`),
    create: (body: unknown) => request<Opportunity>("/opportunities", { method: "POST", body: JSON.stringify(body) }),
    update: (id: string, body: unknown) => request<Opportunity>(`/opportunities/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
    transition: (id: string, status: string) => request<Opportunity>(`/opportunities/${id}/transition`, { method: "POST", body: JSON.stringify({ status }) }),
    closeWon: (id: string, actual_value: string) => request<Opportunity>(`/opportunities/${id}/close-won`, { method: "POST", body: JSON.stringify({ actual_value }) }),
    closeLost: (id: string, lost_reason: string) => request<Opportunity>(`/opportunities/${id}/close-lost`, { method: "POST", body: JSON.stringify({ lost_reason }) }),
  },
};
