# CRM MVP — Hồ sơ nộp bài

Tài liệu này là điểm vào để người chấm kiểm tra hồ sơ. Nó không thay thế các
file nguồn và không tuyên bố evidence chưa được tạo.

| Hạng mục yêu cầu | File / thư mục nộp | Trạng thái | Cách kiểm tra |
|---|---|---|---|
| README | `README.md` | Sẵn sàng | Mô tả kiến trúc, cài đặt, chạy local/Docker, phạm vi đã/chưa làm, giả định và giới hạn. |
| AI usage | `AI_USAGE.md` | Sẵn sàng | Nêu công cụ AI, prompt đại diện, lỗi AI đã phát hiện/sửa, và các lệnh kiểm tra. |
| Mã nguồn và cấu hình | `app/`, `frontend/`, `scripts/`, `pyproject.toml`, `docker-compose.yml`, `.env.example` | Sẵn sàng | Backend FastAPI, frontend React, Docker và cấu hình mẫu. Không có secret production trong repo. |
| Schema / migration | `DATA_DICTIONARY.md`, `crm-erd.drawio`, `alembic/` | Sẵn sàng | Đối chiếu data dictionary, ERD và Alembic migration đầu tiên. |
| Demo luồng chính | `docs/demo/README.md`, `docs/demo/EVALUATION_DEMO.md`, `scripts/run_evaluation_demo.ps1` | Đã capture thật | Script tạo Sale → Dealer + primary contact → Opportunity → won và kiểm tra dashboard; bốn ảnh runtime đã có trong `docs/demo/`. |
| Demo lỗi | `docs/demo/README.md`, `scripts/run_evaluation_demo.ps1` | Đã capture thật | Gán Dealer vào Sale `inactive` bị API từ chối đúng HTTP 422 với `business_rule_violation`. |
| Kiểm thử | `tests/`, `frontend/src/api.test.ts`, `TEST_EVIDENCE.md` | Fast suite và integration đã chạy | Integration PostgreSQL thật đạt `15 passed`; xem output và lệnh tái hiện trong `TEST_EVIDENCE.md`. |

## Các tệp demo đã bổ sung

Các ảnh dưới đây được chụp từ frontend/API đang chạy trên Docker PostgreSQL thật;
không dùng ảnh frontend mock:

1. `01-dashboard.png` — Dashboard có pipeline, actual won và sáu stage.
2. `02-dealer-detail.png` — Dealer active, Sale phụ trách và primary cùng secondary contact.
3. `03-opportunity-transition.png` — Opportunity ở `negotiation` với thao tác close.
4. `04-validation-error.png` — Swagger API hiển thị HTTP 422 khi gán Dealer vào Sale inactive.
5. `main-flow.mp4` — tùy chọn, video 1–3 phút cho toàn bộ luồng.

Ảnh thứ tư dùng Swagger vì giao diện frontend chỉ cho chọn Sale active, nên không
thể tái hiện lỗi nghiệp vụ này bằng form chuẩn.

## Checklist cuối trước khi nộp

- [x] Chạy Docker Desktop, migration, seed và API theo `README.md`.
- [x] Chạy `pytest -m integration`; đạt đủ 15/15.
- [x] Chạy `scripts/run_evaluation_demo.ps1` trên database local/demo.
- [x] Chụp bốn ảnh thật ở trên; video ngắn là tùy chọn.
- [ ] Kiểm tra lại `README.md`, `AI_USAGE.md`, `TEST_EVIDENCE.md` và file demo có được đưa vào archive/repository.
- [ ] Không đưa `.env` chứa mật khẩu, database dump, hoặc dữ liệu khách hàng vào bài nộp.

## Mục 7 — Thời gian và trao đổi sau bài test

Đề bài được cung cấp ở workspace chưa nêu mốc thời gian, kênh nộp bài hay quy
trình trao đổi sau test. Không suy đoán các thông tin này. Trước khi nộp, cần
xác nhận với đơn vị tuyển dụng:

- deadline và múi giờ;
- kênh nộp (Git repository, file nén hay form);
- có cần cấp quyền repository/private demo hay không;
- format và thời lượng mong muốn cho video demo;
- đầu mối liên hệ nếu Docker/evidence không chạy trong môi trường chấm.
