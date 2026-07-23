# CRM MVP — FastAPI and React

Full-stack CRM MVP with a FastAPI REST service, PostgreSQL persistence, and a
React operations interface. Business contracts and database rules are
implemented from `DATA_DICTIONARY.md` and `crm-erd.drawio`.

No authentication, users, authorization, owner_sale_id, assignment history,
temporary delegation, region history, Dealer merge, parent_opportunity_id, or
Opportunity reopening is included.

## Demo

The GIF below shows the real React UI querying the FastAPI API for Sales,
Dealers, and Opportunities. Click it to open the full MP4 walkthrough.

[![CRM UI lookup demo](docs/demo/crm-ui-lookup-demo.gif)](docs/demo/crm-ui-lookup-demo.mp4)

[Watch or download the MP4 demo](docs/demo/crm-ui-lookup-demo.mp4)

The recorded flow covers:

- Sales lookup by responsible Sale (`An Nguyen`)
- Dealer lookup by name (`Saigon Mobility`)
- Dealer detail and assigned Sales
- Opportunity filtering by text and lifecycle status

This is a local runtime demonstration; the repository does not claim a public
hosted UI URL. Follow the run instructions below to reproduce it locally.

## Stack

- Python 3.11+
- FastAPI
- Pydantic v2 and pydantic-settings
- SQLAlchemy 2.x (async application database access)
- PostgreSQL 16
- Alembic (synchronous migration connection through Psycopg)
- React 19, TypeScript, Vite, and React Router

## Project layout

    app/
      api/            HTTP routers and dependencies
      core/           configuration, logging, database lifecycle
      models/         SQLAlchemy 2.x ORM metadata
      repositories/   database access abstractions
      schemas/        Pydantic v2 API contracts
      services/       application-level orchestration
    alembic/          database migrations
    frontend/         React application and API client tests
    scripts/          deterministic PostgreSQL demo seed
    tests/            endpoint and metadata tests
    docs/demo/        demo evidence checklist and submitted captures

## Scope status

Implemented:

- schema, initial Alembic migration, seed data, and PostgreSQL constraints;
- Sales CRUD/status, Dealer CRUD/reassignment/status, Dealer contacts,
  Opportunity lifecycle, and dashboard APIs;
- responsive Dashboard, Sales, Dealers, contacts, and Opportunities UI;
- consistent error envelope, field-level validation feedback, health check,
  logging, Docker configuration, and unit/integration test suites.

Intentionally not implemented:

- authentication, users, permissions, temporary delegation, Sale assignment
  history, region history, Dealer merge, `owner_sale_id`,
  `parent_opportunity_id`, or Opportunity reopening;
- Product management UI/API, because Products are schema reference data rather
  than a requested P0 screen;
- hard-delete endpoints for business entities.

## Assumptions and limitations

- The data dictionary and ERD are the only schema authorities. Opportunity
  ownership is derived through `Opportunity -> Dealer -> Sale`.
- All monetary values share one unspecified unit. The UI does not invent a
  currency symbol; multi-currency support requires `currency_code`.
- List screens retrieve at most 200 records and apply text search in the
  browser. Production-scale search needs server-side search and pagination UI.
- The frontend has no mock-data fallback. If FastAPI or PostgreSQL is down, it
  shows an explicit unavailable message.
- Seed rows are synthetic and use reserved deterministic UUIDs. They are only
  for local demonstration and testing, never production/customer data.
- PostgreSQL integration tests require a running Docker Engine and are excluded
  by the default fast-test marker command.

## Deterministic demo data

`python -m scripts.seed` inserts an idempotent, relational demo dataset:

| Entity | Rows | Coverage |
|---|---:|---|
| Sales | 5 | 3 active, 1 inactive, 1 terminated |
| Dealers | 5 | 4 active, 1 suspended; multiple Sale assignments |
| Dealer contacts | 9 | primary, secondary, active, and inactive examples |
| Opportunities | 10 | all six lifecycle statuses |
| Products | 4 | active and inactive reference products |

This is database seed data—not a client-side stub. The same API, services,
repositories, migrations, and database constraints used by normal writes remain
in the demo path. Its limitation is that inserting by ORM Core upsert does not
exercise every create endpoint; the endpoint and transaction tests cover those
paths separately.

## Database rules represented in the initial migration

- Six tables from the data dictionary: sales, dealers, dealer_contacts,
  opportunities, products, and dealer_products.
- UUID primary keys, PostgreSQL timestamps, FK restrictions, documented
  indexes, and the (dealer_id, product_id) composite primary key.
- Status, amount, close-state, trimming/normalization, and contactability
  checks where they can be represented by database constraints.
- A partial unique index for one active primary contact per Dealer.
- Deferred PostgreSQL constraint triggers for: a newly assigned Dealer using an
  active Sale, an active Dealer having an active primary contact, and a newly
  created/transferred Opportunity referencing an active Dealer.
- A database trigger that updates updated_at on each update, including writes
  outside SQLAlchemy.
- `BEFORE DELETE` guards reject hard-delete on all six CRM business tables;
  lifecycle changes use the documented status fields instead.
- `DealerAssignmentService` validates and row-locks the target Sale before a
  Dealer create/transfer transaction; only `active` is accepted.
- Opportunity state and transition validators mirror the database CHECK/trigger
  rules used by the write services.

## Run locally

Prerequisites: Python 3.11+ and a running Docker Engine (Docker Desktop on
Windows) for PostgreSQL.

1. Create the virtual environment and install dependencies.

       py -3.11 -m venv .venv
       .venv/Scripts/Activate.ps1
       pip install -e ".[dev]"

2. Create local environment configuration.

       Copy-Item .env.example .env

3. Start PostgreSQL, apply migrations, and start FastAPI.

       docker compose up -d db
       alembic upgrade head
       python -m scripts.seed
       uvicorn app.main:app --reload

4. Verify the service.

       Invoke-RestMethod http://127.0.0.1:8000/health
       pytest
       ruff check .

OpenAPI documentation is available at http://127.0.0.1:8000/docs.

## Run the React frontend

The Vite application in `frontend/` calls the real FastAPI endpoints; it does
not include a mock-data fallback. With FastAPI running on port 8000:

    cd frontend
    Copy-Item .env.example .env
    npm install
    npm run dev

Open http://127.0.0.1:5173. During local development Vite proxies `/api` and
`/health` to FastAPI. To target another API origin, set
`VITE_API_BASE_URL`, including the `/api/v1` prefix.

Production bundle and frontend unit tests:

    npm run build
    npm test

## Run with Docker Compose

    Copy-Item .env.example .env
    docker compose up --build

The api service runs alembic upgrade head before Uvicorn. For a deployment with
multiple API replicas, execute migrations as a one-off release job rather than
from every replica.

Seed data uses deterministic UUIDs and PostgreSQL `ON CONFLICT DO NOTHING`, so
the command is safe to repeat:

    docker compose run --rm api python -m scripts.seed

Then open http://127.0.0.1:5173 after starting the frontend. See
`docs/demo/README.md` for the required main-flow and error-case captures.

Stop the stack with `docker compose down`. Add `--volumes` only when the local
PostgreSQL data may be deleted intentionally.

## Environment variables

| Variable | Purpose | Default in .env.example |
|---|---|---|
| APP_ENVIRONMENT | Runtime label used in logs | local |
| APP_LOG_LEVEL | Python log level | INFO |
| APP_DATABASE_URL | Async SQLAlchemy URL; must use postgresql+asyncpg:// | local PostgreSQL |
| POSTGRES_DB | Database created by Compose | crm |
| POSTGRES_USER | PostgreSQL user created by Compose | crm |
| POSTGRES_PASSWORD | PostgreSQL password created by Compose | crm |
| POSTGRES_PORT | Host port for PostgreSQL | 5432 |
| TEST_POSTGRES_PORT | Host port for the disposable test database | 5433 |

The example credentials are for local development only. Replace them and inject
secrets through the deployment platform outside local/demo environments.

## Constraint tests

Fast unit tests validate model metadata, service-level Sale assignment, seed
generation, and API scope:

    pytest -m "not integration"

PostgreSQL integration tests execute the CHECK constraints, partial unique
index, deferred constraint triggers, and Alembic migration against a disposable
database:

    docker compose --profile test up -d db_test
    $env:TEST_DATABASE_URL="postgresql+psycopg://crm:crm@localhost:5433/crm_test"
    pytest -m integration
    docker compose --profile test down

`TEST_DATABASE_URL` must point to a disposable database. The fixture applies
`alembic upgrade head`; each constraint case then runs in a rolled-back
transaction.

## REST API

All business endpoints use the `/api/v1` prefix:

- `POST/GET /sales`, `GET/PATCH /sales/{id}`, `POST /sales/{id}/status`
- `POST/GET /dealers`, `GET/PATCH /dealers/{id}`
- `POST /dealers/{id}/reassign`, `POST /dealers/{id}/status`
- Dealer contacts nested under `/dealers/{dealer_id}/contacts`
- `POST/GET /opportunities`, `GET/PATCH /opportunities/{id}`
- Opportunity transition, close-won, and close-lost commands
- `GET /dashboard`

`GET /health` remains outside the versioned prefix and checks PostgreSQL with
`SELECT 1`.

The following operations are atomic transactions:

- reassigning a Dealer;
- transferring all assigned Dealers and terminating a Sale;
- creating an active Dealer with its primary contact;
- closing an Opportunity as won or lost.

Validation and business errors share one response shape:

    {
      "error": {
        "code": "business_rule_violation",
        "message": "...",
        "details": null
      }
    }

## Submission evidence

- AI usage and corrections: `AI_USAGE.md`
- Automated tests: `tests/` and `frontend/src/api.test.ts`
- Demo capture checklist: `docs/demo/README.md`
- System walkthrough from basic concepts to data controls: `docs/SYSTEM_README.md`
- Short presentation script: `docs/SYSTEM_PRESENTATION_SCRIPT.md`
- Schema sources: `DATA_DICTIONARY.md` and `crm-erd.drawio`
