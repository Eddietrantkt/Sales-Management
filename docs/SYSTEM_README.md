# CRM MVP — Giải thích hệ thống từ cơ bản đến chi tiết

Tài liệu này là hướng dẫn đọc hệ thống theo hai tầng:

1. Giải thích bằng ngôn ngữ nghiệp vụ để người chưa có kiến thức kỹ thuật vẫn hiểu hệ thống dùng để làm gì.
2. Mô tả chi tiết cách dữ liệu đi qua frontend, API, service và PostgreSQL; cách thêm, sửa, ngừng sử dụng dữ liệu; cùng các giả định đang ảnh hưởng đến thiết kế hiện tại.

Tài liệu này bổ sung cho README.md, DATA_DICTIONARY.md và crm-erd.drawio. Khi có khác biệt về schema, DATA_DICTIONARY.md và ERD là nguồn tham chiếu chính.

---

## 1. Nếu bạn chưa biết kỹ thuật: hệ thống này làm gì?

Đây là một CRM MVP. CRM là phần mềm giúp một đội kinh doanh ghi nhớ và theo dõi các mối quan hệ bán hàng.

Trong hệ thống này, câu chuyện kinh doanh đơn giản là:

> Một Sale phụ trách các Dealer. Mỗi Dealer có các đầu mối liên hệ và có thể có nhiều Opportunity. Opportunity đi qua các giai đoạn bán hàng và cuối cùng có thể thành công hoặc thất bại. Dashboard tổng hợp tình hình đó.

Ví dụ:

1. Tạo Sale An Nguyen đang hoạt động.
2. Gán Dealer Saigon Mobility cho Sale đó.
3. Lưu người liên hệ chính của Dealer, ví dụ chủ cửa hàng.
4. Tạo một cơ hội bán hàng trị giá kỳ vọng 1.000.
5. Theo dõi cơ hội từ new đến qualified, proposal, negotiation.
6. Khi giao dịch thành công, đóng ở won và ghi giá trị thực tế, ví dụ 950.
7. Dashboard giảm số cơ hội đang mở, giảm pipeline kỳ vọng và tăng Actual Won Value lên 950.

### 1.1. Năm khái niệm chính

| Khái niệm | Giải thích cho người dùng | Ví dụ |
|---|---|---|
| **Sale** | Nhân sự kinh doanh quản lý quan hệ với Dealer. Đây là hồ sơ nghiệp vụ, không phải tài khoản đăng nhập. | An Nguyen |
| **Dealer** | Công ty, cửa hàng hoặc đối tác mà Sale phụ trách. | Saigon Mobility |
| **Dealer Contact** | Một người cụ thể thuộc Dealer. Một Dealer có thể có nhiều người liên hệ. | Chủ cửa hàng, giám đốc, quản lý |
| **Opportunity** | Một cơ hội bán hàng cụ thể của Dealer. | Đơn hàng thiết bị trị giá 1.000 |
| **Product** | Danh mục sản phẩm tham chiếu. Hiện chưa phải màn hình P0 của MVP. | Product A |

Dealer và Dealer Contact không phải là một. Dealer là tổ chức; Contact là con người thuộc tổ chức đó. Tách hai khái niệm giúp một Dealer có nhiều đầu mối mà không phải ghi đè tên người cũ.

### 1.2. Trạng thái nghĩa là gì?

Trạng thái giúp hệ thống biết một bản ghi còn được sử dụng hay đã đi đến điểm kết thúc.

| Đối tượng | Trạng thái | Ý nghĩa |
|---|---|---|
| Sale | active | Có thể nhận Dealer mới. |
| Sale | inactive | Tạm ngừng sử dụng; không nhận Dealer mới. |
| Sale | terminated | Đã kết thúc; là trạng thái cuối, không khôi phục trong MVP. |
| Dealer | active | Đang hoạt động và có thể tạo Opportunity mới. |
| Dealer | inactive | Tạm ngừng; không tạo Opportunity mới. |
| Dealer | suspended | Bị tạm dừng; không tạo Opportunity mới. |
| Contact | active | Có thể liên hệ. |
| Contact | inactive | Không còn dùng làm đầu mối hiện tại nhưng vẫn giữ lịch sử bản ghi. |
| Opportunity | new → qualified → proposal → negotiation | Đang mở và tiến triển theo một chiều. |
| Opportunity | won | Đã thành công; cần giá trị thực tế. |
| Opportunity | lost | Đã thất bại/hủy; cần lý do. |
| Product | active / inactive | Sản phẩm còn hoặc không còn được dùng trong danh mục tham chiếu. |

### 1.3. Dashboard đọc dữ liệu như thế nào?

Dashboard không chứa các con số được viết sẵn ở frontend. Nó đọc dữ liệu đã được lưu trong PostgreSQL và tính:

- **Open Opportunities**: số Opportunity đang ở new, qualified, proposal hoặc negotiation.
- **Open Pipeline Value**: tổng expected_value của các Opportunity đang mở.
- **Actual Won Value**: tổng actual_value của các Opportunity đã won.
- **Stage distribution**: số Opportunity ở từng trạng thái trong sáu trạng thái của Opportunity.

Vì vậy, khi tạo hoặc đóng một Opportunity qua API, dashboard sẽ phản ánh dữ liệu đã commit trong database ở lần tải tiếp theo.

---

## 2. Luồng chính của hệ thống

~~~mermaid
flowchart LR
    Sale["Sale active"] --> Dealer["Dealer active + primary contact"]
    Dealer --> Opportunity["Opportunity new"]
    Opportunity --> Qualified["qualified"]
    Qualified --> Proposal["proposal"]
    Proposal --> Negotiation["negotiation"]
    Negotiation --> Won["won + actual value"]
    Negotiation --> Lost["lost + reason"]
    Won --> Dashboard["Dashboard aggregates"]
    Lost --> Dashboard
~~~

Luồng này có một số điểm quan trọng:

- Dealer phải được gán cho Sale active.
- Dealer active phải có đúng một Contact active làm primary contact.
- Chỉ Dealer active mới nhận Opportunity mới.
- Opportunity không được nhảy cóc giai đoạn. Ví dụ new không được chuyển thẳng sang won.
- won và lost là trạng thái kết thúc. MVP không hỗ trợ mở lại Opportunity.
- Nếu một bước nghiệp vụ nhiều phần thất bại, transaction được rollback để không để lại dữ liệu dở dang.

---

## 3. Hệ thống xử lý thật sự như thế nào?

### 3.1. Các thành phần

~~~mermaid
flowchart LR
    User["Người dùng / Browser"] --> Frontend["React + Vite - UI và form"]
    Frontend -->|"/api/v1"| API["FastAPI - HTTP contract"]
    API --> Schema["Pydantic schemas - kiểm tra request"]
    Schema --> Service["Services - luật nghiệp vụ và transaction"]
    Service --> Repository["Repositories - truy cập dữ liệu"]
    Repository --> DB["PostgreSQL - FK, CHECK, index, trigger"]
    DB --> Repository
    Repository --> Service
    Service --> API
    API --> Frontend
~~~

| Thành phần | Trách nhiệm | Không nên hiểu nhầm là |
|---|---|---|
| React/Vite | Hiển thị màn hình, form, trạng thái loading/lỗi và gọi API thật. | Nguồn dữ liệu chính; frontend không có mock fallback. |
| FastAPI routes | Nhận request tại /api/v1, chọn service và trả response. | Nơi duy nhất bảo vệ dữ liệu. |
| Pydantic schemas | Kiểm tra kiểu dữ liệu, trường bắt buộc, giá trị hợp lệ và chuẩn hóa input. | Thay thế hoàn toàn database constraint. |
| Services | Áp dụng luật nghiệp vụ, khóa bản ghi cần thiết và xác định transaction boundary. | Chỉ là lớp format response. |
| Repositories | Đọc/ghi PostgreSQL qua SQLAlchemy. | Nơi quyết định business rule. |
| PostgreSQL/Alembic | Lưu dữ liệu, tạo schema và bảo vệ toàn vẹn ngay cả khi có ghi ngoài ORM. | Một database tạm thời không có ràng buộc. |
| scripts/seed.py | Tạo dữ liệu demo tổng hợp, có UUID cố định và chạy lặp lại được. | Dữ liệu mock được giấu trong frontend. |

### 3.2. Một request đi qua hệ thống ra sao?

Ví dụ request tạo Opportunity:

1. Frontend gửi POST /api/v1/opportunities.
2. FastAPI/Pydantic kiểm tra dealer_id, title, expected_value và expected_close_date.
3. Route chuyển payload cho OpportunityCRUDService.
4. Service kiểm tra Dealer tồn tại, đang active và khóa Dealer trong transaction.
5. Repository tạo Opportunity với trạng thái ban đầu new.
6. PostgreSQL kiểm tra foreign key, CHECK constraint và trigger.
7. Nếu mọi kiểm tra thành công, transaction commit.
8. API trả Opportunity đã lưu; frontend cập nhật danh sách hoặc chi tiết.

Nếu bất kỳ bước nào thất bại, service rollback transaction. API trả lỗi có cấu trúc chung, ví dụ:

~~~json
{
  "error": {
    "code": "business_rule_violation",
    "message": "Opportunity can only be created for an active Dealer",
    "details": null
  }
}
~~~

Các nhóm lỗi chính:

| HTTP | error.code | Khi nào xảy ra |
|---:|---|---|
| 422 | validation_error | Request sai kiểu, thiếu trường hoặc sai format. |
| 422 | business_rule_violation | Request đúng format nhưng vi phạm luật nghiệp vụ. |
| 404 | not_found | Không tìm thấy Sale, Dealer, Contact hoặc Opportunity. |
| 409 | integrity_conflict | Database từ chối do unique/FK/ràng buộc toàn vẹn. |

### 3.3. Tạo Dealer là một transaction gồm hai bản ghi

Khi tạo Dealer active, hệ thống không tạo Dealer trước rồi để người dùng nhớ thêm Contact sau. Request tạo Dealer phải có primary_contact và service thực hiện trong cùng một transaction:

1. Kiểm tra Sale được chọn tồn tại và có trạng thái active.
2. Tạo row trong dealers.
3. Tạo row trong dealer_contacts với is_primary = true và status = active.
4. PostgreSQL kiểm tra Dealer active có primary contact active.
5. Commit cả hai row hoặc rollback cả hai row.

Do đó, không có trạng thái hợp lệ kiểu “Dealer active nhưng chưa có người liên hệ chính”.

### 3.4. Chuyển Sale và kết thúc Sale

dealers.sale_id là Sale phụ trách hiện tại. Khi chuyển Dealer sang Sale khác:

1. Sale đích phải tồn tại và active.
2. Dealer được khóa và cập nhật trong transaction.
3. Nếu Sale cũ bị terminate trong lúc còn Dealer, request phải có replacement_sale_id.
4. Tất cả Dealer của Sale cũ được chuyển sang Sale thay thế trong cùng transaction.
5. Sale cũ mới được đặt thành terminated.

MVP không lưu lịch sử các lần chuyển. Vì vậy báo cáo truy vấn sau này sẽ dùng Sale hiện tại của Dealer; dữ liệu lịch sử ownership không được khôi phục từ schema hiện tại.

### 3.5. Chuyển trạng thái Opportunity

Service chỉ cho phép các chuyển trạng thái sau:

~~~text
new -> qualified -> proposal -> negotiation -> won
                                             \-> lost
~~~

Khi close-won:

- status = won;
- actual_value >= 0 và bắt buộc có;
- closed_at được ghi nhận;
- lost_reason phải là NULL.

Khi close-lost:

- status = lost;
- closed_at được ghi nhận;
- lost_reason phải có nội dung;
- actual_value phải là NULL.

Opportunity đã won hoặc lost không được sửa thành trạng thái mở và không có endpoint reopen.

---

## 4. Mô hình dữ liệu và cách các bảng liên kết

~~~mermaid
erDiagram
    SALES ||--o{ DEALERS : manages
    DEALERS ||--o{ DEALER_CONTACTS : has
    DEALERS ||--o{ OPPORTUNITIES : owns
    DEALERS ||--o{ DEALER_PRODUCTS : offers
    PRODUCTS ||--o{ DEALER_PRODUCTS : linked
~~~

### 4.1. Ý nghĩa từng bảng

| Bảng | Khóa chính | Liên kết chính | Vai trò |
|---|---|---|---|
| sales | sales.id | Một Sale có nhiều Dealer qua dealers.sale_id. | Hồ sơ nhân sự Sale và trạng thái làm việc. |
| dealers | dealers.id | sale_id trỏ đến sales.id. | Hồ sơ tổ chức/cửa hàng và Sale phụ trách hiện tại. |
| dealer_contacts | dealer_contacts.id | dealer_id trỏ đến dealers.id. | Các cá nhân thuộc Dealer. |
| opportunities | opportunities.id | dealer_id trỏ đến dealers.id. | Cơ hội bán hàng của Dealer. |
| products | products.id | Được nối với Dealer qua bảng trung gian. | Danh mục sản phẩm tham chiếu. |
| dealer_products | (dealer_id, product_id) | Hai foreign key đến Dealer và Product. | Quan hệ nhiều-nhiều, không cho trùng một cặp. |

### 4.2. Vì sao Opportunity không có owner_sale_id?

Sale phụ trách Opportunity được suy ra theo đường:

~~~text
Opportunity.dealer_id
    -> Dealer.id
    -> Dealer.sale_id
    -> Sale.id
~~~

Thêm một owner_sale_id riêng trong Opportunity sẽ tạo hai nguồn sự thật:
Opportunity.owner_sale_id và Dealer.sale_id. Hai field đó có thể lệch nhau.
MVP chọn một nguồn sự thật là Sale hiện tại của Dealer.

Đổi lại, thiết kế này không thể trả lời chính xác câu hỏi “ai từng phụ trách Opportunity tại thời điểm tháng trước?” nếu Dealer đã được chuyển Sale. Muốn hỗ trợ câu hỏi đó cần thêm bảng lịch sử assignment hoặc owner history.

---

## 5. Cách thêm và sửa dữ liệu

### 5.1. Quy tắc chung

- Mỗi bản ghi được cấp UUID khi tạo; ID không đổi.
- created_at ghi thời điểm tạo; updated_at phải đổi khi cập nhật.
- Chuỗi quan trọng được trim; email được chuẩn hóa lowercase; code được chuẩn hóa uppercase.
- Email Sale và code Dealer/Product phải duy nhất sau chuẩn hóa.
- Không cập nhật trực tiếp field trạng thái bằng PATCH thông thường nếu API đã có command status/transition riêng.
- Dùng frontend hoặc API nghiệp vụ cho các thao tác thường ngày. Ghi SQL trực tiếp có thể làm bỏ qua validation ở service và chỉ nên dùng cho migration, seed hoặc bảo trì có kiểm soát.

### 5.2. Thêm một Sale

Trên frontend: vào **Sales → Add Sale**, nhập tên và email bắt buộc. Sale mới
có thể ở active hoặc inactive; không thể tạo mới ở terminated.

API:

~~~powershell
$base = "http://127.0.0.1:8000/api/v1"
$body = @{
  name = "New Sale"
  email = "new.sale@example.com"
  phone = "+84900000099"
  area = "Ha Noi"
  experience_years = 2
  role = "Sales Executive"
  status = "active"
} | ConvertTo-Json

Invoke-RestMethod -Method Post -Uri "$base/sales" -ContentType "application/json" -Body $body
~~~

Sửa thông tin hồ sơ dùng PATCH /api/v1/sales/{sale_id}. Đổi trạng thái dùng
POST /api/v1/sales/{sale_id}/status.

### 5.3. Thêm Dealer và primary contact

Trên frontend: vào **Dealers → Add Dealer**. Danh sách Sale trong form chỉ
hiển thị Sale active.

API tạo Dealer active cần nested primary contact:

~~~powershell
$body = @{
  sale_id = "<ACTIVE_SALE_UUID>"
  code = "DLR-NEW-001"
  name = "New Dealer"
  email = "contact@new-dealer.example"
  phone = "+842400000099"
  status = "active"
  primary_contact = @{
    name = "Dealer Owner"
    role = "owner"
    email = "owner@new-dealer.example"
    phone = "+84910000099"
  }
} | ConvertTo-Json -Depth 6

Invoke-RestMethod -Method Post -Uri "$base/dealers" -ContentType "application/json" -Body $body
~~~

Request này tạo Dealer và Contact trong một transaction. Nếu Sale không active,
email/contact sai hoặc code bị trùng, operation bị từ chối và không tạo Dealer
dở dang.

Sửa thông tin Dealer dùng PATCH /api/v1/dealers/{dealer_id}. Các command riêng:

- POST /api/v1/dealers/{dealer_id}/reassign để chuyển Sale phụ trách;
- POST /api/v1/dealers/{dealer_id}/status để đặt active, inactive hoặc suspended;
- POST /api/v1/dealers/{dealer_id}/contacts để thêm Contact.

### 5.4. Thêm, đổi primary và ngừng Contact

Contact mới phải có ít nhất một trong hai thông tin email hoặc phone.

- Thêm Contact: POST /api/v1/dealers/{dealer_id}/contacts.
- Sửa Contact: PATCH /api/v1/dealers/{dealer_id}/contacts/{contact_id}.
- Đặt Contact làm primary: POST /api/v1/dealers/{dealer_id}/contacts/{contact_id}/primary.
- Ngừng Contact: POST /api/v1/dealers/{dealer_id}/contacts/{contact_id}/deactivate.

Khi đặt Contact mới làm primary, service bỏ cờ primary active của Contact cũ
trong cùng transaction. Không được deactivate primary contact duy nhất của một
Dealer đang active; cần đặt Contact khác làm primary trước.

### 5.5. Thêm và cập nhật Opportunity

Trên frontend: vào **Opportunities → Create Opportunity**. Dealer phải là
Dealer active.

API:

~~~powershell
$body = @{
  dealer_id = "<ACTIVE_DEALER_UUID>"
  title = "New sales opportunity"
  description = "Optional business context"
  expected_value = 1000.00
  expected_close_date = (Get-Date).AddDays(30).ToString("yyyy-MM-dd")
} | ConvertTo-Json

Invoke-RestMethod -Method Post -Uri "$base/opportunities" -ContentType "application/json" -Body $body
~~~

Opportunity mới luôn bắt đầu ở new. Khi còn mở, có thể sửa title,
description, expected value và expected close date qua PATCH. Không thể sửa
Opportunity đã won hoặc lost.

Chuyển stage:

~~~powershell
$body = @{ status = "qualified" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$base/opportunities/<OPPORTUNITY_UUID>/transition" -ContentType "application/json" -Body $body
~~~

Đóng thành công:

~~~powershell
$body = @{ actual_value = 950.00 } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$base/opportunities/<OPPORTUNITY_UUID>/close-won" -ContentType "application/json" -Body $body
~~~

Đóng thất bại:

~~~powershell
$body = @{ lost_reason = "Budget was postponed" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$base/opportunities/<OPPORTUNITY_UUID>/close-lost" -ContentType "application/json" -Body $body
~~~

---

## 6. Cách bớt dữ liệu: hệ thống không xóa vật lý

Trong nghiệp vụ, “bớt khỏi danh sách đang dùng” không đồng nghĩa với DELETE.
MVP cố ý không có hard-delete cho các bảng nghiệp vụ. PostgreSQL còn có
BEFORE DELETE guard để từ chối xóa trực tiếp.

| Muốn bớt đối tượng khỏi hoạt động | Cách làm đúng |
|---|---|
| Sale tạm ngừng | Đổi Sale sang inactive. |
| Sale rời hệ thống | Đổi sang terminated; nếu còn Dealer phải cung cấp Sale thay thế active để chuyển toàn bộ Dealer trong cùng transaction. |
| Dealer tạm ngừng | Đổi Dealer sang inactive hoặc suspended. Opportunity đang có vẫn được giữ; không tạo Opportunity mới. |
| Contact không còn phụ trách | Đổi Contact sang inactive; trước đó phải đặt Contact khác làm primary nếu Contact cũ đang là primary duy nhất của Dealer active. |
| Opportunity không thành công | Đóng bằng lost và ghi lost_reason. |
| Opportunity thành công | Đóng bằng won và ghi actual_value. |
| Product không còn dùng | Đổi Product sang inactive; hiện chưa có màn hình/API quản lý Product trong MVP. |

Không dùng các thao tác sau trong môi trường nghiệp vụ:

~~~sql
DELETE FROM sales ...;
DELETE FROM dealers ...;
DELETE FROM opportunities ...;
~~~

Các foreign key ON DELETE RESTRICT và trigger bảo vệ hard-delete nhằm giữ
được quan hệ và lịch sử bản ghi. Nếu cần làm sạch toàn bộ database local để
chạy lại demo, có thể dùng thao tác phá hủy volume sau khi xác nhận rõ:

~~~powershell
docker compose down --volumes
~~~

Lệnh này xóa database local; không dùng cho database có dữ liệu thật.

### 6.1. Product và dealer_products hiện được quản lý thế nào?

Product có trong schema và seed để hoàn thiện mô hình dữ liệu, nhưng MVP hiện
không có Product UI/API P0. Vì vậy:

- Dữ liệu Product demo được tạo bởi python -m scripts.seed.
- dealer_products là bảng liên kết nhiều-nhiều, mỗi cặp Dealer–Product chỉ
  xuất hiện một lần.
- Không nên trình bày Product management như một chức năng đã hoàn thiện.
- Nếu cần nghiệp vụ quản lý Product, cần thêm CRUD endpoint/UI, policy cho
  Product inactive và command thêm/bỏ quan hệ Dealer–Product.

### 6.2. Seed có ghi đè dữ liệu không?

Không. Seed dùng UUID cố định và ON CONFLICT DO NOTHING:

- chạy lần đầu: thêm dữ liệu demo;
- chạy lại: không tạo trùng các row seed;
- nếu người dùng đã sửa row seed: chạy lại seed không khôi phục giá trị ban đầu.

Đây là chủ ý để seed an toàn cho demo, nhưng cũng có nghĩa seed không phải
là công cụ reset dữ liệu. Muốn reset hoàn toàn database local, phải tạo lại
database/volume hoặc dùng môi trường test disposable.

---

## 7. Các lớp kiểm soát dữ liệu

Hệ thống kiểm soát dữ liệu theo nhiều lớp. Mỗi lớp có mục đích khác nhau.

| Lớp | Kiểm soát | Ví dụ |
|---|---|---|
| Frontend | Giúp người dùng nhập đúng và không chọn option rõ ràng là không hợp lệ. | Chỉ hiện Sale active khi tạo Dealer; input số có min/step. |
| Pydantic schema | Từ chối request sai type, thiếu field, sai enum, sai email hoặc sai giới hạn. | expected_value > 0, Contact phải có email hoặc phone. |
| Service | Bảo vệ luật cần đọc nhiều bản ghi hoặc cần transaction. | Dealer chỉ nhận Sale active; Opportunity chỉ tạo cho Dealer active. |
| Transaction/row lock | Đảm bảo nhiều thay đổi liên quan cùng thành công hoặc cùng rollback. | Terminate Sale và chuyển toàn bộ Dealer. |
| PostgreSQL FK/CHECK/index | Bảo vệ integrity kể cả khi có client khác ghi vào database. | FK, code unique, một active primary contact. |
| PostgreSQL trigger | Bảo vệ các quy tắc phụ thuộc nhiều row và lifecycle. | Dealer active phải có primary contact; Opportunity transition một chiều. |
| Error envelope | Cho frontend và người tích hợp biết lỗi thuộc nhóm nào. | validation_error, business_rule_violation, not_found, integrity_conflict. |

Ví dụ kiểm soát lỗi tạo Dealer với Sale inactive:

1. Payload có thể đúng format JSON.
2. Service tìm Sale và thấy status không phải active.
3. Service trả HTTP 422 với business_rule_violation.
4. Không insert Dealer.
5. Frontend hiển thị lỗi; frontend không tự tạo bản ghi thay thế.

---

## 8. Các giả định đang ảnh hưởng đến thiết kế

Đây là những giả định quan trọng. Nếu đề bài thực tế thay đổi, không nên chỉ
thêm một field nhỏ mà cần xem lại cả schema, service, API và dashboard.

| Giả định hiện tại | Ảnh hưởng đến thiết kế | Nếu thay đổi thì cần xem lại |
|---|---|---|
| MVP chạy dưới quyền Admin; chưa có users/auth/permissions. | Bất kỳ client nào gọi được API đều có thể thực hiện operation hợp lệ. Role của Sale/Contact chỉ là thông tin nghiệp vụ. | Thêm users, authentication, authorization, audit actor và permission check. |
| Sale phụ trách được suy ra qua Opportunity → Dealer → Sale. | Không có owner_sale_id dư thừa; chuyển Dealer làm owner hiện tại thay đổi. | Thêm assignment history hoặc opportunity owner history nếu cần báo cáo theo thời điểm. |
| area chỉ để tham khảo. | Area không ngăn việc gán Dealer cho Sale khác vùng. | Thêm bảng vùng, policy và validation assignment. |
| Tiền tệ hiện dùng một đơn vị chưa chỉ rõ. | UI không hiển thị USD/VND; dashboard chỉ cộng số. | Thêm currency_code, quy tắc quy đổi và cách aggregate đa tiền tệ. |
| Không hard-delete dữ liệu nghiệp vụ. | Dữ liệu không bị mất khỏi quan hệ; status/close là cơ chế ngừng sử dụng. | Cần retention policy, soft-delete semantics, archive hoặc quyền xóa có audit. |
| Opportunity won/lost là terminal. | Không có reopen; dữ liệu đóng được dùng cho dashboard. | Thêm command reopen, lý do, quyền hạn và lịch sử thay đổi. |
| Product là reference data, không phải P0. | Có bảng Product và liên kết nhưng chưa có Product UI/API. | Thêm CRUD, trạng thái, phân quyền và quản lý quan hệ Dealer–Product. |
| Seed chỉ thêm row chưa tồn tại. | Seed idempotent nhưng không reset hoặc cập nhật dữ liệu đã sửa. | Tách rõ seed demo, migration dữ liệu và reset fixture. |
| Danh sách tối đa 200 row và tìm kiếm ở browser. | Phù hợp MVP nhỏ; tải và lọc sẽ yếu khi dữ liệu lớn. | Server-side search, pagination thực, index/search strategy và có thể cache. |
| Dashboard query trực tiếp PostgreSQL. | Số liệu phản ánh dữ liệu commit, không cần đồng bộ thêm; nhưng mỗi lần tải đều aggregate. | Cache/materialized view, invalidation và SLA cho dữ liệu lớn. |
| PostgreSQL là database runtime. | Migration, trigger và partial unique index phụ thuộc PostgreSQL. | Nếu đổi database engine, phải thiết kế lại constraint/trigger và test integration. |
| Frontend không có mock fallback. | API hoặc database lỗi sẽ hiện lỗi thật; demo cần chạy backend đầy đủ. | Nếu có offline mode, phải tách rõ cache/demo data khỏi dữ liệu live. |

---

## 9. Những gì đã có và chưa có trong MVP

### Đã có

- Sales CRUD và đổi trạng thái.
- Dealer CRUD, đổi trạng thái và chuyển Sale phụ trách.
- Dealer Contact: thêm, sửa, đặt primary, deactivate.
- Opportunity lifecycle một chiều và close-won/close-lost.
- Dashboard aggregate từ Opportunity đã commit.
- PostgreSQL migration, foreign key, CHECK, unique index, trigger và hard-delete guard.
- Dữ liệu seed tổng hợp, deterministic.
- Test backend, frontend, build, lint và bộ integration test cho PostgreSQL.

### Chưa có và không nên tự suy diễn là đã có

- Authentication, users, authorization và audit actor.
- Lịch sử chuyển Sale, lịch sử owner Opportunity hoặc lịch sử vùng.
- Dealer merge, Opportunity parent-child và reopen Opportunity.
- Multi-currency.
- Product management UI/API.
- Hard-delete nghiệp vụ.
- Server-side search/pagination cho quy mô lớn.
- Bằng chứng runtime PostgreSQL hoặc ảnh/video demo nếu chưa chạy Docker và chưa capture thật.

---

## 10. Cách chạy và kiểm tra hệ thống

README gốc chứa hướng dẫn cài đặt đầy đủ. Luồng ngắn nhất trên Windows:

~~~powershell
Copy-Item .env.example .env
docker compose up -d db
alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --reload
~~~

Ở terminal khác:

~~~powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
~~~

Kiểm tra API:

~~~powershell
Invoke-RestMethod http://127.0.0.1:8000/health
~~~

Kiểm tra fast suite:

~~~powershell
pytest -m "not integration"
ruff check .
~~~

Integration test phải dùng database disposable và phải phân biệt rõ passed với skipped:

~~~powershell
docker compose --profile test up -d db_test
$env:TEST_DATABASE_URL = "postgresql+psycopg://crm:crm@localhost:5433/crm_test"
pytest -m integration -ra
docker compose --profile test down
~~~

Chỉ coi integration đã xác nhận khi output cho thấy đủ 15 test pass và không có
test bị skip. Demo chính dùng:

~~~powershell
powershell -ExecutionPolicy Bypass -File scripts/run_evaluation_demo.ps1
~~~

Script demo tạo record mới với hậu tố ngẫu nhiên và không xóa chúng. Chỉ chạy
trên database local/demo, không chạy trên dữ liệu khách hàng.

---

## 11. Tóm tắt cho người đánh giá

Hệ thống chứng minh một luồng CRM có kiểm soát:

~~~text
Sale active
  -> Dealer active + primary contact
  -> Opportunity new
  -> qualified -> proposal -> negotiation
  -> won/lost
  -> dashboard cập nhật từ PostgreSQL
~~~

Điểm thiết kế cốt lõi là dữ liệu được bảo vệ ở cả service và database, còn các
bản ghi nghiệp vụ không bị xóa vật lý. Đổi lại, MVP cố ý chưa giải quyết
authentication, lịch sử ownership, đa tiền tệ, Product management và tối ưu
quy mô lớn. Những giới hạn đó là phạm vi thiết kế hiện tại, không phải các
chức năng bị ẩn trong frontend.

