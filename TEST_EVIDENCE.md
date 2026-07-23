# CRM MVP — Kiểm thử và bằng chứng kiểm chứng

## Kết quả đã xác nhận

Các kết quả được kiểm chứng tại workspace; integration test và demo runtime được
chạy lại trên Docker vào ngày 2026-07-23.

| Nhóm | Lệnh | Kết quả | Ý nghĩa |
|---|---|---|---|
| Backend fast tests | `pytest -m "not integration"` | `56 passed, 15 deselected` | Kiểm tra schema metadata, API contract, service, transaction giả lập, seed và health. |
| Frontend unit tests | `cd frontend; npm test -- --run` | `3 passed` | Kiểm tra API client và thông báo lỗi khi API không khả dụng. |
| Frontend build | `cd frontend; npm run build` | Passed | TypeScript check và Vite production build thành công. |
| Python lint | `ruff check .` | `All checks passed!` | Không có vi phạm lint hiện tại. |
| Integration test trên PostgreSQL thật | `docker compose --profile test up -d --wait db_test` + `pytest -m integration -ra` | `15 passed, 56 deselected` | Xác nhận migration, constraint, transaction và hành vi database trên PostgreSQL chạy bằng Docker. Có 1 cảnh báo deprecation của Alembic. |
| Demo API trên PostgreSQL thật | `docker compose up -d --wait db` + `alembic upgrade head` + `python -m scripts.seed` + `scripts/run_evaluation_demo.ps1` | Passed | Xác nhận luồng tạo Sale → Dealer → Opportunity, chuyển stage, close-won và lỗi gán Dealer cho Sale inactive (`HTTP 422`). |

## Phạm vi test đáng chú ý

| Hành vi | Evidence trong source |
|---|---|
| State machine Opportunity | `tests/test_opportunity_service.py` kiểm tra transition tuần tự và dữ liệu bắt buộc khi `won`/`lost`. |
| Transaction nghiệp vụ | `tests/test_transaction_services.py` kiểm tra tạo Dealer + primary contact, chuyển Dealer, terminate Sale + chuyển Dealer, close-won đều nằm trong một transaction. |
| Gán Sale hợp lệ | `tests/test_dealer_assignment_service.py` kiểm tra Sale phải tồn tại và `active`. |
| API contract | `tests/test_api_contracts.py` kiểm tra endpoint được version hóa và giới hạn API MVP. |
| Migration / model | `tests/test_migration.py`, `tests/test_models.py` kiểm tra metadata schema và migration. |
| Seed deterministic | `tests/test_seed.py` kiểm tra dữ liệu demo có quan hệ và có thể chạy lặp lại. |
| PostgreSQL constraint | `tests/integration/test_postgresql_constraints.py` kiểm tra trigger, CHECK, partial unique index và cấm hard-delete trên PostgreSQL thật. |

## Lệnh tái hiện kiểm tra runtime

Integration test đã chạy thành công trên Docker Desktop Linux Engine. Có thể tái
hiện bằng các lệnh sau:

```powershell
docker compose --profile test up -d --wait db_test
$env:TEST_DATABASE_URL="postgresql+psycopg://crm:crm@localhost:5433/crm_test"
pytest -m integration -ra
docker compose --profile test down
```

Kết quả đã xác nhận: `15 passed, 56 deselected`. Lệnh `docker compose --profile
test down` được chạy sau test để dọn container test.

Demo API đã chạy thành công sau khi khởi tạo database local:

```powershell
docker compose up -d --wait db
alembic upgrade head
python -m scripts.seed
& .\scripts\run_evaluation_demo.ps1
```

Kết quả demo xác nhận thêm bản ghi thật vào database local; script không xóa bản
ghi vì hệ thống không hỗ trợ hard-delete dữ liệu nghiệp vụ.

## Kịch bản kiểm tra thủ công cần ghi hình

1. Tạo Sale `active`.
2. Tạo Dealer `active`, gán Sale vừa tạo và primary contact có email/phone.
3. Tạo Opportunity `new` có expected value dương; kiểm tra Open Pipeline tăng.
4. Chuyển tuần tự qua `qualified`, `proposal`, `negotiation`; close won với
   actual value; kiểm tra Actual Won Value tăng.
5. Tạo Sale `inactive`, thử gán Dealer vào Sale đó; xác nhận HTTP 422 và không
   có Dealer mới.
6. Mở dashboard và Dealer detail để chụp evidence thực.

`scripts/run_evaluation_demo.ps1` tự động hóa bước 1–5. Script chỉ nên chạy
trên database local/demo vì các bản ghi nghiệp vụ không được hard-delete.
