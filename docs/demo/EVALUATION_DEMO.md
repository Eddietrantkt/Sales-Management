# CRM MVP — Bản đánh giá và kịch bản demo

## Kết luận

CRM MVP đã ưu tiên đúng trọng tâm: một luồng nghiệp vụ nhỏ nhưng có ràng buộc dữ
liệu, transaction và kiểm thử. Ngày 2026-07-23, integration test đã chạy trên
PostgreSQL thật bằng Docker và demo API đã tạo được dữ liệu runtime. Bốn ảnh
evidence thật đã được lưu trong `docs/demo/`; video là tùy chọn.

| Tiêu chí | Đánh giá | Bằng chứng | Điểm / 10 |
|---|---|---|---:|
| Hiểu và phân tích vấn đề | Đạt | `README.md` xác định CRM MVP; `DATA_DICTIONARY.md` định nghĩa luật nghiệp vụ. | 1.0 |
| Nhận diện phần chưa rõ, quản lý phạm vi | Đạt | Không tự thêm auth, lịch sử chuyển Sale, đa tiền tệ, Dealer merge hay reopen Opportunity. | 1.0 |
| Thiết kế dữ liệu, liên kết | Đạt | FK ở phía N và bảng nối `dealer_products` dùng PK ghép. | 1.0 |
| Luồng chính và xử lý lỗi | Đạt, đã xác nhận live | Transaction cho các thao tác nhạy cảm, error envelope thống nhất; demo live có close-won và lỗi HTTP 422. | 1.0 |
| Kiểm thử hoặc bằng chứng | Đạt | 56 fast tests, 3 frontend tests, production build và 15 integration tests PostgreSQL thật đã pass; bốn ảnh runtime đã lưu. | 1.0 |
| Giải thích code và quyết định kỹ thuật | Đạt | README, data dictionary, ERD, test và tài liệu này liên kết quyết định với hành vi. | 1.0 |
| Sử dụng AI có kiểm soát, trung thực | Đạt | `AI_USAGE.md` ghi phạm vi hỗ trợ, lỗi AI đã sửa và giới hạn kiểm chứng. | 1.0 |
| Trình bày rõ, nêu giới hạn | Đạt | Giới hạn được nêu rõ; Markdown được lưu UTF-8. | 1.0 |
| **Tổng** | **Tốt, đủ evidence runtime trong phạm vi MVP** | Video là tùy chọn; cần xác nhận riêng Mục 7 với đơn vị tuyển dụng. | **9.0** |

Điểm này là tự đánh giá dựa trên source hiện tại, không phải điểm của người
chấm.

## Trả lời các tiêu chí

### 1. Hiểu và phân tích đúng vấn đề

Mục tiêu không phải CRM đầy đủ. Bài chứng minh quan hệ bán hàng có thể đi từ
Sale đến Dealer và Opportunity mà không làm sai ownership hoặc dashboard:

`Tạo Sale active → tạo Dealer active + primary contact → tạo Opportunity → chuyển stage → close won/lost → xem dashboard.`

Product là dữ liệu tham chiếu, không phải màn hình P0. Đây là lựa chọn có chủ
ý để ưu tiên tính đúng của luồng chính thay vì thêm tính năng rời rạc.

### 2. Nhận diện yêu cầu chưa rõ và quản lý phạm vi

- Chưa có `users` hay authorization, nên mọi thao tác hiện giả định quyền Admin.
- `area` chỉ là thông tin tham khảo, không phải luật phân vùng.
- Tiền dùng một đơn vị chưa chỉ rõ; UI không tự gắn USD/VND.
- Opportunity không có `owner_sale_id`; Sale phụ trách được suy ra qua
  `Opportunity → Dealer → Sale`. Vì không có lịch sử chuyển Sale, báo cáo cũ
  có thể đổi owner sau khi Dealer được chuyển.
- Không hỗ trợ hard-delete, lịch sử chuyển Sale, Dealer merge, đa tiền tệ,
  Opportunity cha-con, hoặc reopen Opportunity.

### 3. Thiết kế dữ liệu hợp lý, liên kết chính xác

```text
sales (1) ──< dealers (1) ──< opportunities
                    └──< dealer_contacts
dealers (N) ──< dealer_products >── (N) products
```

- `sales.id`, `dealers.id`, `opportunities.id`, `dealer_contacts.id` và
  `products.id` là UUID primary key.
- `dealers.sale_id` và `opportunities.dealer_id` là foreign key ở phía N.
- `dealer_products(dealer_id, product_id)` là PK ghép, chặn gán trùng Product.
- Service và PostgreSQL cùng bảo vệ luật quan trọng: Sale phải active khi nhận
  Dealer; Dealer active có đúng một primary contact active; chỉ Dealer active
  mới tạo Opportunity; Opportunity đóng phải có dữ liệu tương ứng.

### 4. Luồng chính chạy được và có xử lý lỗi

Tạo Dealer cùng primary contact, chuyển Dealer, terminate Sale kèm chuyển
Dealer, và close Opportunity đều chạy trong transaction. Nếu một bước thất bại,
transaction rollback nên không có dữ liệu nửa vời.

Lỗi nghiệp vụ có cấu trúc chung:

```json
{"error": {"code": "business_rule_violation", "message": "...", "details": null}}
```

Ca lỗi demo: tạo Dealer với Sale `inactive`. API phải trả HTTP 422 với
`business_rule_violation`; Dealer không được tạo.

### 5. Kiểm thử hoặc bằng chứng kiểm chứng

Các fast check/frontend check đã có trong evidence trước đó; integration test và
demo runtime được chạy lại tại workspace ngày 2026-07-23:

```text
pytest -m "not integration"  -> 56 passed, 15 deselected
frontend: npm test -- --run  -> 3 passed
frontend: npm run build      -> passed
pytest -m integration -ra   -> 15 passed, 56 deselected
scripts/run_evaluation_demo.ps1 -> passed trên API + PostgreSQL thật
```

Fast tests bao phủ state transition, service transaction, API contract, schema
metadata và seed. Integration tests kiểm tra CHECK constraint, deferred trigger,
partial unique index và cấm hard-delete trên PostgreSQL thật.

Ảnh runtime đã lưu theo checklist: dashboard, Dealer detail, Opportunity ở
`negotiation` và HTTP 422 cho việc gán Dealer vào Sale inactive. Ảnh lỗi được
chụp từ Swagger API vì frontend chỉ hiển thị Sale active trong form tạo Dealer.

### 6. Giải thích code và quyết định kỹ thuật

- FastAPI/Pydantic chịu trách nhiệm HTTP contract và validation đầu vào.
- Service giữ luật nghiệp vụ và transaction boundary; Repository chỉ truy cập
  database.
- PostgreSQL constraint/trigger là lớp bảo vệ cuối, kể cả với ghi ngoài ORM.
- Dashboard aggregate trực tiếp Opportunity đã commit: open count, expected
  pipeline, actual won value và số lượng theo stage. Nó phù hợp MVP; ở quy mô
  lớn cần cache/materialized view và invalidation.

### 7. Sử dụng AI có kiểm soát, trung thực

`AI_USAGE.md` ghi rõ AI được dùng cho phân tích, scaffolding, review, test và
tài liệu; output AI là bản nháp phải được kiểm qua schema, static check, test và
browser inspection. Tài liệu còn liệt kê lỗi AI đã phát hiện và cách sửa. Điều
đó không thay thế trách nhiệm người nộp phải hiểu transaction, schema và API.

### 8. Trình bày rõ ràng và biết nêu giới hạn

Khi demo, mở đầu bằng phạm vi MVP và kết thúc bằng các giới hạn: chưa có auth,
audit ownership, đa tiền tệ; dashboard chưa tối ưu dữ liệu lớn; PostgreSQL live
evidence phải chạy lại. Các Markdown đã xác nhận đọc đúng với UTF-8. Windows
PowerShell cũ có thể hiển thị sai nếu dùng encoding mặc định; khi kiểm tra,
dùng `Get-Content -Encoding utf8` hoặc mở bằng VS Code/GitHub.

## Kịch bản demo đánh giá (5–7 phút)

### Chuẩn bị

1. Khởi động Docker Desktop.
2. Chạy `docker compose up -d db`, `alembic upgrade head`, `python -m scripts.seed`, và `uvicorn app.main:app --reload`.
3. Ở terminal khác chạy `cd frontend; npm run dev`.
4. Chạy test integration theo README và lưu output.
5. Chạy `powershell -ExecutionPolicy Bypass -File scripts/run_evaluation_demo.ps1`.

Script tạo các bản ghi demo có hậu tố ngẫu nhiên và cố ý không xóa chúng, vì CRM
không hỗ trợ hard-delete dữ liệu nghiệp vụ. Chỉ chạy nó trên database local/demo.

### Trình tự

1. Mở Dashboard và chụp số liệu ban đầu.
2. Script tạo Sale active, Dealer active với primary contact, Opportunity `new`
   có expected value 1,000.
3. Script xác nhận dashboard tăng một Opportunity mở và pipeline tăng 1,000.
4. Script chuyển `new → qualified → proposal → negotiation → won`, với actual
   value 950.
5. Script xác nhận số Opportunity mở/pipeline về baseline và Actual Won Value
   tăng 950.
6. Script thử tạo Dealer với Sale inactive, xác nhận API trả lỗi 422.
7. Mở Dashboard để chụp trạng thái cuối, dùng ID và giá trị script đã in.

## Checklist trước khi nộp

- [x] Docker Engine chạy được và `pytest -m integration` pass 15/15.
- [x] Script demo pass trên PostgreSQL thật.
- [x] Có bốn ảnh thật theo `docs/demo/README.md`: dashboard, Dealer detail,
      Opportunity transition và validation error.
- [x] Mở tài liệu bằng VS Code/GitHub để kiểm tra hiển thị UTF-8.
- [x] Đính kèm output test, bốn ảnh và `AI_USAGE.md`; không dùng ảnh mock.
