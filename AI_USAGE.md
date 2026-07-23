# AI Usage Disclosure

This project was developed with OpenAI Codex as an implementation and review
assistant. AI output was treated as a draft: schema decisions were checked
against `DATA_DICTIONARY.md` and `crm-erd.drawio`, and generated code was
accepted only after static checks, tests, and manual browser inspection.

## Tools and scope

- **OpenAI Codex**: requirement analysis, backend/frontend scaffolding, code
  edits, test creation, documentation, and local verification commands.
- **In-app browser automation**: desktop and mobile inspection of the Vite UI,
  route checks, network-error presentation, and browser console inspection.
- No AI-generated external citations, production credentials, or customer data
  are included.

## Representative prompts

The prompts below are representative excerpts from the implementation work:

1. `Tạo backend CRM demo bằng FastAPI, PostgreSQL, SQLAlchemy 2.x, Alembic và Pydantic v2.`
2. `Dựa hoàn toàn vào DATA_DICTIONARY.md, tạo SQLAlchemy models và Alembic migration.`
3. `Triển khai REST API FastAPI cho CRM MVP theo DATA_DICTIONARY.md.`
4. `Tạo frontend React + TypeScript + Vite cho CRM MVP, gọi API FastAPI hiện có. Không dùng mock data.`
5. `Xem lại mục xác định các lỗi đang có, chuẩn bị thêm mock data.`

The last request was interpreted as deterministic demo seed data in the real
PostgreSQL schema, not a frontend fallback. This preserves honest API failure
behavior while making the main flow easy to demonstrate after seeding.

## AI-originated issues found and corrected

| Issue | Why it was wrong | Verification and correction |
|---|---|---|
| The first frontend formatter displayed monetary values as USD. | The data dictionary defines one shared unit but no currency code. | Removed the invented symbol; values are now locale-formatted numbers only. |
| Vite and Vitest configuration initially shared incompatible `defineConfig` types. | Vitest pulled a different Vite type tree. | Split `vite.config.ts` and `vitest.config.ts`; production build passes. |
| The initial Vitest dependency had a critical audit advisory. | The first version selection was stale. | Upgraded to Vitest 4.1.10; `npm audit` reports zero vulnerabilities. |
| `tsc -b` emitted config JavaScript, declarations, and build-info files into the source directory. | The Node config was a composite emitting project. | Build now performs explicit `--noEmit` checks; generated artifacts were removed. |
| The first seed contained only one Sale and one Dealer. | It could not demonstrate meaningful lists, filters, reassign choices, or pipeline distribution. | Expanded the deterministic seed across statuses and relationships; seed tests assert its shape. |
| An unavailable development proxy initially surfaced only `Request failed`. | This hid the actionable cause from the evaluator. | Added specific API/database-unavailable messaging and field-level validation summaries. |

## How the code was checked

Backend checks:

```powershell
pytest -m "not integration"
ruff check .
```

PostgreSQL constraint checks (requires Docker Engine):

```powershell
docker compose --profile test up -d db_test
$env:TEST_DATABASE_URL="postgresql+psycopg://crm:crm@localhost:5433/crm_test"
pytest -m integration
docker compose --profile test down
```

Frontend checks:

```powershell
cd frontend
npm run build
npm test
npm audit --audit-level=moderate
```

Manual checks covered desktop and 390 px mobile layouts, navigation, create
forms, API-unavailable feedback, horizontal overflow, and browser console
errors. CRUD with persisted demo records still requires PostgreSQL and FastAPI
to be running.

## Responsibility and limitations

The submitter remains responsible for understanding the transaction boundaries,
database triggers, lifecycle rules, API contracts, and frontend state changes.
AI review does not replace executing the PostgreSQL integration suite. During
the final local review recorded here, Docker Desktop's Linux engine was not
available, so the 15 integration cases and real-data screenshots must be rerun
after starting Docker Engine.
