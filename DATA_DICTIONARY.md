# CRM MVP — Data Dictionary

## Phạm vi và quy ước

- Tài liệu này mô tả schema MVP trong `crm-erd.drawio`; các kiểu dữ liệu theo PostgreSQL. `UUID` được sinh khi tạo bản ghi.
- MVP chạy toàn bộ dưới quyền Admin; không có `users`, authentication/authorization, temporary delegation, lịch sử vùng, lịch sử chuyển Sale hoặc lịch sử merge Dealer.
- `created_at`, `updated_at` là `TIMESTAMPTZ`; `updated_at` phải đổi ở mọi lần cập nhật.
- Không hard-delete dữ liệu nghiệp vụ. Sale, Dealer, Product và Dealer Contact ngừng dùng qua `status`; Opportunity giữ lại và đóng bằng `won` hoặc `lost`.
- Giá trị tiền tệ dùng `NUMERIC(18,2)` theo một đơn vị tiền tệ thống nhất. Cần thêm `currency_code` trước khi hỗ trợ đa tiền tệ.

## Quan hệ

| Quan hệ | Cardinality | Quy tắc MVP |
|---|---:|---|
| `sales` → `dealers` | 1 : N | `dealers.sale_id` là Sale phụ trách/account manager hiện tại; `area` chỉ tham khảo, không ràng buộc vùng. |
| `dealers` → `dealer_contacts` | 1 : N | Dealer có thể có Owner, Giám đốc, Giám sát và các đầu mối khác; một contact active là đầu mối chính. |
| `dealers` → `opportunities` | 1 : N | Opportunity thuộc một Dealer; owner Sale được suy ra từ `dealers.sale_id`, không có `owner_sale_id`. |
| `dealers` ↔ `products` | N : N | Quan hệ qua `dealer_products`; mỗi cặp Dealer–Product chỉ có một bản ghi. |

## `sales`

Hồ sơ Sale nghiệp vụ, không phải tài khoản đăng nhập.

| Field | Data type | Nullable | Default | Unique / index | Foreign key | Validation | Business note |
|---|---|---:|---|---|---|---|---|
| `id` | `UUID` | No | generated UUID | PK | — | Immutable after create | Định danh Sale. |
| `name` | `VARCHAR(150)` | No | — | — | — | Trimmed, 1–150 ký tự | Tên hiển thị Sale. |
| `email` | `VARCHAR(320)` | No | — | Unique index on normalized lowercase email | — | Đúng định dạng email; lưu/so sánh lowercase | Email duy nhất toàn hệ thống. |
| `phone` | `VARCHAR(30)` | Yes | `NULL` | — | — | Chuẩn hóa định dạng nếu có | Số liên hệ Sale. |
| `area` | `VARCHAR(100)` | Yes | `NULL` | — | — | Trimmed, tối đa 100 ký tự | Chỉ để tham khảo; không có bảng vùng hay ràng buộc gán Dealer. |
| `experience_years` | `SMALLINT` | Yes | `NULL` | — | — | `0 <= value <= 70` | Số năm kinh nghiệm. |
| `role` | `VARCHAR(50)` | Yes | `NULL` | — | — | Tối đa 50 ký tự | Chức danh nghiệp vụ, không phải quyền hệ thống. |
| `gender` | `VARCHAR(30)` | Yes | `NULL` | — | — | Giá trị chuẩn hóa nếu dùng | Thông tin hồ sơ. |
| `status` | `VARCHAR(20)` | No | `'active'` | Index (`status`) | — | Chỉ nhận `active`, `inactive`, `terminated` | Sale `terminated` không được nhận Dealer mới. Trước khi terminate phải chuyển hết Dealer hiện tại sang Sale `active` khác trong cùng transaction. |
| `created_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | — | — | Immutable after create | Thời điểm tạo. |
| `updated_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | — | — | Phải tăng khi cập nhật | Thời điểm cập nhật gần nhất. |

## `dealers`

Thông tin công ty/cửa hàng Dealer. `sale_id` là Sale quản lý quan hệ chung, không phải Owner hoặc người điều hành của Dealer; các cá nhân phía Dealer được lưu trong `dealer_contacts`.

| Field | Data type | Nullable | Default | Unique / index | Foreign key | Validation | Business note |
|---|---|---:|---|---|---|---|---|
| `id` | `UUID` | No | generated UUID | PK | — | Immutable after create | Định danh Dealer. |
| `sale_id` | `UUID` | No | — | Index (`sale_id`) | `sales(id)`; restrict delete | Sale đích phải `active` khi tạo/chuyển Dealer | Account manager hiện tại; cập nhật field này khi chuyển Sale. MVP không lưu lịch sử chuyển. |
| `code` | `VARCHAR(50)` | No | — | Unique index on normalized uppercase code | — | Trimmed, 1–50 ký tự; bất biến sau tạo | Mã Dealer duy nhất. |
| `name` | `VARCHAR(200)` | No | — | Index for search (recommended) | — | Trimmed, 1–200 ký tự | Tên công ty/cửa hàng. |
| `email` | `VARCHAR(320)` | Yes | `NULL` | Index for search (recommended) | — | Đúng định dạng email nếu có | Email chung của tổ chức/cửa hàng, không bắt buộc unique. |
| `phone` | `VARCHAR(30)` | Yes | `NULL` | Index for search (recommended) | — | Chuẩn hóa định dạng nếu có | Số điện thoại chung của Dealer. |
| `address` | `TEXT` | Yes | `NULL` | — | — | Theo giới hạn ứng dụng | Địa chỉ Dealer. |
| `postcode` | `VARCHAR(20)` | Yes | `NULL` | — | — | Chuẩn hóa theo quốc gia nếu có | Mã bưu chính. |
| `status` | `VARCHAR(20)` | No | `'active'` | Composite index (`status`, `sale_id`) | — | Chỉ nhận `active`, `inactive`, `suspended` | Dealer active phải có ít nhất một Dealer Contact active làm đầu mối chính. Không tạo Opportunity mới khi `inactive`/`suspended`. |
| `created_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | — | — | Immutable after create | Thời điểm tạo. |
| `updated_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | — | — | Phải tăng khi cập nhật | Thời điểm cập nhật gần nhất. |

## `dealer_contacts`

Các cá nhân thuộc phía Dealer. Bảng này cho phép lưu riêng Owner, Giám đốc, Giám sát hoặc người quản lý, thay vì giới hạn một `contact_name` chung trên Dealer.

| Field | Data type | Nullable | Default | Unique / index | Foreign key | Validation | Business note |
|---|---|---:|---|---|---|---|---|
| `id` | `UUID` | No | generated UUID | PK | — | Immutable after create | Định danh contact. |
| `dealer_id` | `UUID` | No | — | Index (`dealer_id`) | `dealers(id)`; restrict delete | Dealer phải tồn tại | Mỗi contact thuộc đúng một Dealer. |
| `name` | `VARCHAR(150)` | No | — | — | — | Trimmed, 1–150 ký tự | Họ tên Owner/Giám đốc/Giám sát/người quản lý. |
| `role` | `VARCHAR(20)` | No | `'manager'` | Index (`dealer_id`, `role`) | — | Chỉ nhận `owner`, `director`, `supervisor`, `manager`, `other` | Vai trò của contact tại Dealer; không liên quan role/quyền của Sale. |
| `email` | `VARCHAR(320)` | Yes | `NULL` | — | — | Đúng định dạng nếu có | Cần có `email` hoặc `phone`. |
| `phone` | `VARCHAR(30)` | Yes | `NULL` | — | — | Chuẩn hóa định dạng nếu có | Cần có `email` hoặc `phone`. |
| `gender` | `VARCHAR(30)` | Yes | `NULL` | — | — | Giá trị chuẩn hóa nếu dùng | Thông tin hồ sơ contact. |
| `is_primary` | `BOOLEAN` | No | `FALSE` | Partial unique index: one active primary per `dealer_id` | — | Tối đa một contact `active` có `is_primary = true` cho mỗi Dealer | Đầu mối ưu tiên khi liên hệ. Dealer active phải có một đầu mối này. |
| `status` | `VARCHAR(20)` | No | `'active'` | Index (`status`) | — | Chỉ nhận `active`, `inactive` | Không hard-delete contact khi đổi người phụ trách; chuyển contact cũ sang `inactive`. |
| `created_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | — | — | Immutable after create | Thời điểm tạo. |
| `updated_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | — | — | Phải tăng khi cập nhật | Thời điểm cập nhật gần nhất. |

## `opportunities`

Một cơ hội bán hàng của Dealer. Opportunity `lost` được giữ nguyên như bản ghi bị hủy/không thành công; MVP không hỗ trợ reopen hay liên kết Opportunity cha–con.

| Field | Data type | Nullable | Default | Unique / index | Foreign key | Validation | Business note |
|---|---|---:|---|---|---|---|---|
| `id` | `UUID` | No | generated UUID | PK | — | Immutable after create | Định danh Opportunity. |
| `dealer_id` | `UUID` | No | — | Composite index (`dealer_id`, `status`) | `dealers(id)`; restrict delete | Dealer tồn tại và `status = active` khi tạo Opportunity | Owner Sale được suy ra theo `dealers.sale_id` hiện tại; không có `owner_sale_id`. |
| `title` | `VARCHAR(200)` | No | — | Index for search (recommended) | — | Trimmed, 1–200 ký tự | Tiêu đề; cho phép trùng. Có thể cảnh báo title mở trùng trong cùng Dealer. |
| `description` | `TEXT` | Yes | `NULL` | — | — | Theo giới hạn ứng dụng | Mô tả nhu cầu/cơ hội. |
| `expected_value` | `NUMERIC(18,2)` | No | — | Index for dashboard: (`status`, `expected_close_date`) | — | `expected_value > 0` | Giá trị kỳ vọng; dashboard dùng cho open pipeline. |
| `actual_value` | `NUMERIC(18,2)` | Yes | `NULL` | — | — | `>= 0`; bắt buộc khi `status = won`; phải `NULL` nếu không phải `won` | Giá trị thực tế, chỉ nhập khi close-won; dashboard tổng actual của Opportunity `won`. |
| `status` | `VARCHAR(20)` | No | `'new'` | Composite index (`status`, `closed_at`) | — | Chỉ nhận `new`, `qualified`, `proposal`, `negotiation`, `won`, `lost`; chuyển một chiều `new → qualified → proposal → negotiation → won/lost` | `won` và `lost` là terminal. `lost` là cơ hội bị hủy/không thành công trong demo. |
| `expected_close_date` | `DATE` | No | — | Index included above | — | Không sớm hơn ngày tạo | Ngày dự kiến kết thúc. |
| `closed_at` | `TIMESTAMPTZ` | Yes | `NULL` | Composite index (`status`, `closed_at`) | — | Bắt buộc khi `won`/`lost`; phải `NULL` với trạng thái mở | Dùng cho KPI theo thời điểm đóng. |
| `lost_reason` | `TEXT` | Yes | `NULL` | — | — | Bắt buộc, không rỗng khi `lost`; `NULL` ở trạng thái khác | Lý do cơ hội bị hủy/không thành công. |
| `created_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | — | — | Immutable after create | Thời điểm tạo. |
| `updated_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | — | — | Phải tăng khi cập nhật | Thời điểm cập nhật gần nhất. |

## `products`

Danh mục Product tham chiếu, chưa phải màn hình P0 nhưng vẫn có trong ERD.

| Field | Data type | Nullable | Default | Unique / index | Foreign key | Validation | Business note |
|---|---|---:|---|---|---|---|---|
| `id` | `UUID` | No | generated UUID | PK | — | Immutable after create | Định danh Product. |
| `code` | `VARCHAR(50)` | No | — | Unique index on normalized uppercase code | — | Trimmed, 1–50 ký tự; bất biến sau tạo | Mã Product duy nhất. |
| `name` | `VARCHAR(200)` | No | — | Index for search (recommended) | — | Trimmed, 1–200 ký tự | Tên Product. |
| `status` | `VARCHAR(20)` | No | `'active'` | Index (`status`) | — | Chỉ nhận `active`, `inactive` | Không hard-delete Product đã liên kết Dealer. |
| `created_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | — | — | Immutable after create | Thời điểm tạo. |
| `updated_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | — | — | Phải tăng khi cập nhật | Thời điểm cập nhật gần nhất. |

## `dealer_products`

Bảng liên kết Product và Dealer.

| Field | Data type | Nullable | Default | Unique / index | Foreign key | Validation | Business note |
|---|---|---:|---|---|---|---|---|
| `dealer_id` | `UUID` | No | — | Composite PK (`dealer_id`, `product_id`) | `dealers(id)`; restrict delete | Dealer phải tồn tại | Một nửa khóa chính ghép. |
| `product_id` | `UUID` | No | — | Composite PK; index (`product_id`) | `products(id)`; restrict delete | Product phải tồn tại | Một nửa khóa chính ghép; mỗi cặp Dealer–Product duy nhất. |
| `note` | `TEXT` | Yes | `NULL` | — | — | Theo giới hạn ứng dụng | Ghi chú quan hệ Dealer–Product. |
| `created_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | — | — | Immutable after create | Thời điểm tạo liên kết. |
| `updated_at` | `TIMESTAMPTZ` | No | `CURRENT_TIMESTAMP` | — | — | Phải tăng khi cập nhật note | Thời điểm cập nhật gần nhất. |

## Quy tắc dashboard

- **Open Opportunities**: status thuộc `new`, `qualified`, `proposal`, `negotiation`.
- **Open Pipeline Value**: tổng `expected_value` của Opportunity mở.
- **Actual Won Value**: tổng `actual_value` của Opportunity `won`, lọc theo `closed_at`; đây là doanh thu thực tế hiển thị trên dashboard.
- Sale hiển thị trên Opportunity là Sale hiện tại của Dealer. Không có lịch sử chuyển Sale nên owner trong báo cáo cũ có thể đổi sau khi Dealer được chuyển Sale.

## Ràng buộc triển khai cần bảo đảm

1. Chuyển Dealer và terminate Sale phải nằm trong một transaction; không được để Dealer trỏ đến Sale `terminated`.
2. Khi tạo Dealer active, tạo kèm ít nhất một `dealer_contacts` active làm đầu mối chính trong cùng transaction. Khi đổi đầu mối, tránh trạng thái có hai hoặc không có contact primary active.
3. Ràng buộc Opportunity phụ thuộc status (`actual_value`, `closed_at`, `lost_reason`) phải được kiểm tra ở database và service.
4. Các endpoint nghiệp vụ phải từ chối hard-delete; chỉ dùng các status/transition được mô tả ở tài liệu này.
