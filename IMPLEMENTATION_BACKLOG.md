# CRM Demo — Implementation Backlog

## 1. Scope and primary demo flow

The minimum demo must support this end-to-end path:

1. Create a Sale.
2. Create a Dealer and assign that Sale as its owner.
3. Optionally change the responsible Sale for the Dealer.
4. Create and progress an Opportunity for the Dealer.
5. View the resulting KPI values on the dashboard.

`Products` and `DealerProducts` remain in the data model, but their management screens are not P0 because they are not needed to prove the required flow.

## 2. ERD review and design decisions

### Existing relationships

- `sales (1) -> dealers (N)`: one Sale owns many Dealers; each Dealer has one current owner.
- `dealers (1) -> opportunities (N)`: an Opportunity belongs to exactly one Dealer.
- `dealers (N) <-> products (N)` through `dealer_products`: a Dealer may be associated with many Products.

### Required schema refinements before implementation

| Area | Decision | Reason |
| --- | --- | --- |
| Ownership history | Retain `dealers.sale_id` as the current owner. Add `dealer_assignment_history` when reassignment audit is required (`id`, `dealer_id`, `from_sale_id`, `to_sale_id`, `changed_at`, `changed_by`, `reason`). | `dealers.sale_id` alone loses the historical owner after reassignment. |
| Opportunity close data | Add nullable `closed_at`, `lost_reason`, and optionally `probability`. | Dashboard and sales reporting need a timestamp for won/lost outcomes; a loss should be explainable. |
| Currency values | Store `expected_value` as `DECIMAL(18,2)` and introduce `currency_code` (default `VND`) if the demo may have more than one currency. | Avoid floating-point errors and ambiguous amounts. |
| Soft removal | Add `deleted_at` only if records must be hidden without being removed. At minimum, retain an active/inactive `status`. | Historical Opportunities must not become orphaned or disappear from KPIs. |
| Audit fields | Keep `created_at`, `updated_at`; add `created_by`, `updated_by` after authentication exists. | Supports traceability, but does not block the unauthenticated demo. |

## 3. Assumptions and business rules

### Sale

- `status`: `active`, `inactive`, `terminated`.
- A terminated Sale cannot be selected as the owner of a new Dealer or Opportunity-related reassignment.
- Existing Dealers and Opportunities are retained when a Sale leaves. Before termination, all currently owned Dealers must be reassigned to an active Sale.
- `email` is required and unique; `phone` is required and normalized before uniqueness checking if the business requires unique phone numbers.

### Dealer

- Required: `code`, `name`, `sale_id`, `status`, one contact name, and one contact phone or contact email.
- `code` is globally unique and immutable after creation. A tax code, if later added, should also be unique when supplied.
- `status`: `active`, `inactive`, `suspended`.
- A Dealer may be reassigned only to an active Sale. The change updates `sale_id`; P0 can record `updated_at`, while the history table provides a full audit trail.
- Do not hard-delete a Dealer once it has Opportunities. Mark it inactive instead.

### Opportunity

- Required: `dealer_id`, `title`, `expected_value`, `status`, `expected_close_date`.
- Suggested pipeline: `new -> qualified -> proposal -> negotiation -> won` or `lost`.
- `won` and `lost` are terminal in the MVP. Reopening a closed Opportunity requires an explicit action and audit note; it is not a normal edit.
- `expected_value` must be greater than zero; `expected_close_date` must not precede the record creation date.
- An Opportunity cannot be created for an inactive or suspended Dealer.
- Duplicate titles are allowed across Dealers. Within the same Dealer, warn when an open Opportunity has the same normalized title; do not block it unless the business confirms that rule.
- Do not hard-delete an Opportunity. Allow cancellation only through `lost` with `lost_reason`.

### Access control assumption

For the demo, use one `admin` role with full read/write access. The current ERD does not include a user/account entity, so per-Sale login and data isolation are explicitly out of scope. If role-based access is required later, add `users`, map a user to a Sale when applicable, and enforce server-side authorization.

### KPI definitions

- **Active Sales**: count of `sales.status = active`.
- **Active Dealers**: count of `dealers.status = active`.
- **Open Opportunities**: count where status is one of `new`, `qualified`, `proposal`, `negotiation`.
- **Open Pipeline Value**: sum of `expected_value` for open Opportunities.
- **Won Value (current month)**: sum of `expected_value` where `status = won` and `closed_at` falls in the current month.
- **Win rate**: `won / (won + lost)` for Opportunities closed in the selected period; display `N/A` when the denominator is zero.

## 4. Prioritized implementation tasks

### P0 — required for a stable demo

- [ ] Define enums/constants for Sale, Dealer, and Opportunity statuses; avoid free-text status values.
- [ ] Finalize database migration: primary/foreign keys, `NOT NULL` rules, unique indexes for `sales.email` and `dealers.code`, timestamps, and check constraints for positive monetary values.
- [ ] Decide whether `dealer_assignment_history` is included now. If excluded, document reassignment as non-audited MVP behavior.
- [ ] Seed deterministic demo data: at least two active Sales, one inactive/terminated Sale, several Dealers, and Opportunities in open/won/lost states.
- [ ] Implement backend error format, request validation, logging, and transaction boundaries for multi-record writes.
- [ ] Implement Sale APIs: list with filters, create, read detail, update, change status; prevent termination while Dealers are still assigned.
- [ ] Implement Dealer APIs: list/search/filter by owner and status, create, detail, update, reassign to active Sale, and deactivate.
- [ ] Implement Opportunity APIs: list/filter by Dealer/status/owner, create, update open records, progress status, close as won/lost, and reject invalid transitions.
- [ ] Implement dashboard aggregation API using the KPI definitions above; calculate aggregates in the database rather than in the browser.
- [ ] Build dashboard screen with KPI cards and recent/open Opportunity list.
- [ ] Build Sales management screen: table, status badge, create/edit form, and detail view showing assigned Dealer count.
- [ ] Build Dealer management screen: table with owner, search/filter, create/edit form, detail view, and owner reassignment action.
- [ ] Build Opportunity management screen: list/filters, create form from Dealer context, status badge, pipeline transition controls, and close/loss-reason form.
- [ ] Ensure navigation supports the happy path: Sales -> Dealer -> Opportunity -> Dashboard.
- [ ] Add user-facing empty, loading, success, and API-error states to every P0 screen.
- [ ] Write unit tests for validation and state transitions plus one API/integration test for the full happy path.
- [ ] Prepare a short README: setup, environment variables, migrations, seed command, assumptions, KPI formulas, and demo steps.

### P1 — useful after the core flow works

- [ ] Add `dealer_assignment_history` and show it on the Dealer detail page.
- [ ] Add Products and Dealer-Products management, including duplicate-pair prevention via composite unique key (`dealer_id`, `product_id`).
- [ ] Add opportunity probability and weighted pipeline value.
- [ ] Add pagination, sortable columns, debounced search, and export for listing screens.
- [ ] Add date-range and owner filters to dashboard metrics.
- [ ] Add authentication, user roles, and server-side authorization.
- [ ] Add audit logs for status changes, reassignments, and closures.
- [ ] Add observability: structured logs, request IDs, latency/error metrics, and health checks.

### Explicitly out of scope for this demo

- Forecasting, quotation/invoice/order workflows, commission calculation, notifications, attachments, activity timelines, and multi-tenant access.

## 5. Acceptance checklist for the demo

- [ ] A valid Sale can be created and appears in the Sales list.
- [ ] A Dealer cannot be saved with a duplicate code or an inactive responsible Sale.
- [ ] A Dealer reassignment changes the current owner without corrupting its linked Opportunities.
- [ ] An Opportunity is linked to one existing active Dealer and rejects invalid values/status changes.
- [ ] A closed Opportunity can affect the dashboard KPI as defined.
- [ ] The dashboard counts and monetary totals match seeded data and the newly created record.
- [ ] The full path can be demonstrated without manual database edits or browser-console intervention.

## 6. Risks and open decisions

- Reassignment audit is the most important unresolved data-retention decision. Without the history table, the previous Sale is not recoverable from the operational database.
- A `Sale` is treated as a business profile, not an authenticated account. This avoids introducing auth scope, but it cannot support owner-only permissions.
- The dashboard currently uses `expected_value` as both pipeline and won value. A later order/contract entity should replace this with actual realized revenue.
- The relationship between Products and Opportunities is intentionally absent. Add an `opportunity_products` table only if product-level pipeline or revenue reporting becomes a requirement.
