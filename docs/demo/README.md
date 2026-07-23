# Demo evidence checklist

This directory is reserved for the screenshots or video submitted with the
exercise. Capture real API-backed data after running migrations and the
deterministic seed; do not capture a mocked frontend state.

Recommended evidence:

1. `01-dashboard.png`: dashboard with open pipeline, actual won value, and all
   opportunity stages represented.
2. `02-dealer-detail.png`: active Dealer, responsible Sale, primary contact,
   and at least one secondary contact.
3. `03-opportunity-transition.png`: negotiation Opportunity with Close won and
   Close lost controls.
4. `04-validation-error.png`: Swagger API response for a rejected operation;
   the captured case assigns a Dealer to an inactive Sale and shows HTTP 422
   with `business_rule_violation`.

Suggested main flow for a short video:

`Create Sale -> Create active Dealer with primary contact -> Create Opportunity
-> advance to negotiation -> close won -> verify dashboard actual value.`

Before capture, verify that the browser network requests target `/api/v1` and
that FastAPI/PostgreSQL are running. The frontend deliberately has no mock-data
fallback.

Captured on 2026-07-23:

- All four PNG files are real runtime captures from the local FastAPI + Docker
  PostgreSQL environment.
- `04-validation-error.png` uses FastAPI Swagger because the frontend Dealer
  form intentionally filters the Sale selector to active Sales only.
