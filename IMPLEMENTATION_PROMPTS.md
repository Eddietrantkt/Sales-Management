# Prompt triển khai CRM Demo

> Dùng các prompt theo thứ tự. Mỗi prompt yêu cầu agent kiểm tra dự án trước, giữ nguyên các thay đổi hiện có, và chỉ thực hiện đúng phạm vi được giao.

## Prompt 0 — Khảo sát và lập kế hoạch kỹ thuật

```text
Bạn đang triển khai CRM demo trong repository hiện tại. Trước khi sửa code, hãy:
1. Kiểm tra toàn bộ cấu trúc dự án, stack, ORM/database, API convention, frontend convention, test setup và các thay đổi chưa commit.
2. Đọc file IMPLEMENTATION_BACKLOG.md và crm-erd.drawio.
3. So sánh schema hiện có với backlog, xác định chính xác phần nào đã có/chưa có.
4. Đề xuất kế hoạch triển khai P0 theo các file/module cụ thể, thứ tự migration -> backend -> frontend -> test.

Không viết code trong bước này. Không tự chọn framework mới. Nêu rõ các giả định kỹ thuật bắt buộc nếu repository chưa có stack.
```

## Prompt 1 — Hoàn thiện schema và migration

```text
Hãy triển khai phần database P0 cho CRM demo theo IMPLEMENTATION_BACKLOG.md và ERD hiện có.

Yêu cầu nghiệp vụ:
- Sales: status active/inactive/terminated; email unique.
- Dealers: thuộc một Sale hiện tại; code unique; status active/inactive/suspended.
- Opportunities: thuộc một Dealer; status new, qualified, proposal, negotiation, won, lost; expected_value > 0; expected_close_date; bổ sung closed_at và lost_reason.
- Không hard-delete Dealer hoặc Opportunity đã phát sinh dữ liệu.
- Sale terminated không được còn Dealer đang phụ trách.
- Dealer inactive/suspended không được tạo Opportunity mới.

Thực hiện:
1. Kiểm tra migration/schema hiện có và dùng đúng ORM/database của dự án.
2. Tạo hoặc cập nhật migration có FK, NOT NULL, unique index, check constraint phù hợp.
3. Dùng DECIMAL/NUMERIC cho expected_value, không dùng float.
4. Tạo seed data xác định được: ít nhất 2 Sale active, 1 Sale inactive/terminated, Dealer active/inactive, và Opportunity open/won/lost.
5. Không thêm authentication hoặc module Products UI trong phạm vi này.
6. Viết test database/ORM phù hợp cho constraint quan trọng.

Cuối cùng: nêu các file đã thay đổi, lệnh migration/seed/test, và các assumption còn lại.
```

## Prompt 2 — Xây business layer và validation

```text
Hãy xây business/service layer cho CRM demo dựa trên schema hiện có và IMPLEMENTATION_BACKLOG.md. Giữ kiến trúc module, dependency injection, error format và logging theo convention sẵn có của repository.

Triển khai các quy tắc:
- Chỉ Sale active được gán cho Dealer hoặc nhận Dealer được chuyển giao.
- Không thể chuyển Sale sang terminated khi vẫn đang sở hữu Dealer; trả lỗi nghiệp vụ rõ ràng.
- Dealer phải có code unique, name, responsible Sale, status, contact name, và ít nhất contact phone hoặc contact email.
- Chỉ Dealer active mới tạo được Opportunity.
- Opportunity phải có title, dealer_id, expected_value > 0, expected_close_date hợp lệ.
- Luồng trạng thái Opportunity: new -> qualified -> proposal -> negotiation -> won/lost.
- won/lost là terminal; khi đóng phải gán closed_at; lost yêu cầu lost_reason.
- Không hard-delete record có dữ liệu lịch sử.

Yêu cầu chất lượng:
- Validate ở request boundary và enforce rule ở service layer.
- Các thao tác thay đổi nhiều bản ghi phải dùng transaction khi cần.
- Trả lỗi typed/consistent, không trả raw database error ra client.
- Viết unit test cho từng rule và transition không hợp lệ.

Không xây UI trong prompt này. Báo cáo file thay đổi và test đã chạy.
```

## Prompt 3 — API Sale và Dealer

```text
Hãy triển khai API P0 cho Sales và Dealers trong CRM demo, dựa trên service/schema hiện có. Tuân theo routing, response envelope, pagination và error convention của dự án; không tự tạo API style mới nếu dự án đã có chuẩn.

Sales cần hỗ trợ:
- list (search, status filter, pagination nếu convention có sẵn), detail, create, update, change status.
- detail trả về số Dealer đang phụ trách.
- terminate bị chặn nếu Sale còn Dealer.

Dealers cần hỗ trợ:
- list (search theo code/name/contact, filter sale/status), detail, create, update, reassign owner, deactivate.
- create/reassign chỉ nhận Sale active.
- detail trả Owner hiện tại và Opportunity liên quan ở mức phù hợp.

Yêu cầu:
- Không hard-delete.
- Thêm OpenAPI/schema docs nếu dự án đã dùng chúng.
- Thêm integration/API tests cho happy path và các validation lỗi.
- Không làm frontend hoặc Opportunity API trong lần này.

Cuối cùng cung cấp danh sách endpoint, payload ví dụ, file thay đổi và lệnh test.
```

## Prompt 4 — API Opportunity và Dashboard

```text
Hãy triển khai API P0 cho Opportunities và Dashboard CRM. Dùng service/schema/response convention hiện có.

Opportunity API:
- list với filter theo dealer, owner Sale, status, expected_close_date; search title; phân trang theo convention.
- detail, create, update khi còn open, transition trạng thái, close as won/lost.
- Chặn Opportunity trên Dealer inactive/suspended.
- Enforce status transition, expected_value > 0, closed_at và lost_reason.

Dashboard API phải trả dữ liệu theo đúng định nghĩa:
- active_sales = count Sales status active.
- active_dealers = count Dealers status active.
- open_opportunities = count trạng thái new/qualified/proposal/negotiation.
- open_pipeline_value = SUM(expected_value) của Opportunity open.
- won_value_current_month = SUM(expected_value) của Opportunity won có closed_at trong tháng hiện tại.
- win_rate = won / (won + lost) theo Opportunity đóng trong kỳ; trả null khi mẫu số bằng 0.

Tính aggregate trong database, không lấy toàn bộ record về browser để cộng. Xử lý SUM null thành 0, timezone và Decimal serialization rõ ràng. Viết integration tests dùng seed data để đối chiếu KPI.

Không xây UI. Báo cáo endpoint, công thức KPI, test và file thay đổi.
```

## Prompt 5 — Xây UI luồng chính

```text
Hãy xây frontend P0 cho CRM demo trên stack và design system hiện có. Trước khi code, kiểm tra structure frontend, routing, component library, data fetching và style conventions. Không thay framework hoặc tạo design system mới.

Tạo các màn hình:
1. Dashboard: KPI cards (Active Sales, Active Dealers, Open Opportunities, Open Pipeline Value, Won Value tháng này, Win Rate) và danh sách Opportunity open/gần đây.
2. Sales: table, search/status filter, create/edit form, status badge, detail với số Dealer phụ trách.
3. Dealers: table có owner/status, search/filter, create/edit form, detail, action chuyển Sale phụ trách.
4. Opportunities: list/filter, create từ Dealer, detail/edit record open, control chuyển stage, form close lost yêu cầu lost_reason.

Yêu cầu UX:
- Điều hướng hỗ trợ flow Sales -> Dealer -> Opportunity -> Dashboard.
- Form hiển thị validation theo field, có loading/empty/error/success state.
- Disabled hoặc ẩn action không hợp lệ (ví dụ: tạo Opportunity cho Dealer inactive; chuyển Dealer tới Sale inactive).
- Hiển thị tiền tệ và ngày nhất quán theo locale đã dùng trong ứng dụng; tránh float formatting lỗi.
- Responsive ở mức desktop và tablet.

Thêm component/UI tests ở nơi dự án có setup; không sửa backend ngoài lỗi tích hợp nhỏ cần thiết. Báo cáo route, component chính, và các thao tác demo được hỗ trợ.
```

## Prompt 6 — Kiểm thử luồng end-to-end và hardening

```text
Hãy kiểm thử và hoàn thiện CRM demo theo IMPLEMENTATION_BACKLOG.md. Không mở rộng sang các chức năng CRM ngoài phạm vi.

Xác minh luồng end-to-end:
1. Tạo Sale active.
2. Tạo Dealer và gán Sale đó.
3. Chuyển Dealer sang Sale active khác.
4. Tạo Opportunity cho Dealer.
5. Chuyển Opportunity qua các trạng thái hợp lệ và đóng won/lost.
6. Kiểm tra Dashboard thay đổi đúng KPI.

Kiểm tra các lỗi biên:
- trùng email Sale và code Dealer;
- terminate Sale còn Dealer;
- gán/reassign Dealer cho Sale inactive/terminated;
- tạo Opportunity cho Dealer inactive;
- expected_value <= 0;
- transition Opportunity không hợp lệ;
- lost không có lost_reason;
- dashboard khi không có Opportunity won/lost.

Thực hiện test tự động phù hợp với repository. Sửa các lỗi phát hiện được, nhưng không refactor ngoài phạm vi. Bổ sung logging/error handling thiếu rõ ràng nếu ảnh hưởng production-readiness.

Kết quả cần có: lệnh test đã chạy và output tóm tắt, lỗi đã sửa, các rủi ro còn lại, và checklist demo pass/fail.
```

## Prompt 7 — Documentation và demo handoff

```text
Hãy hoàn thiện tài liệu handoff cho CRM demo, chỉ sau khi các phần P0 đã chạy.

Cập nhật README hoặc tạo tài liệu phù hợp, gồm:
- mục tiêu và phạm vi P0;
- kiến trúc thực tế của repository;
- hướng dẫn cài đặt, biến môi trường, migration, seed, run, test;
- ERD và các quan hệ chính;
- business rules: Sale nghỉ việc, Dealer reassignment, Opportunity state machine, soft-delete/no-delete;
- định nghĩa và giới hạn KPI dashboard;
- kịch bản demo 5 bước: Sale -> Dealer -> assign/reassign -> Opportunity -> Dashboard;
- các tính năng P1/out of scope.

Không tạo citation hoặc thông tin không có trong project. Kiểm tra toàn bộ command trong tài liệu có thể chạy được. Cuối cùng báo cáo file tài liệu thay đổi và các bước demo ngắn nhất.
```

## Prompt tùy chọn — Bổ sung lịch sử chuyển Dealer

```text
Hãy bổ sung audit history cho việc chuyển Sale phụ trách Dealer mà không phá vỡ API/UI hiện có.

Tạo bảng/model dealer_assignment_history gồm: id, dealer_id, from_sale_id nullable, to_sale_id, changed_at, changed_by nullable, reason nullable. Khi tạo Dealer và khi reassign Dealer, ghi lịch sử trong cùng transaction với cập nhật dealer.sale_id.

Thêm endpoint hoặc phần Dealer detail chỉ đọc để xem timeline lịch sử. Tối ưu query bằng index theo dealer_id, changed_at. Viết test để chứng minh lịch sử không mất khi Dealer được chuyển nhiều lần.

Không thêm authentication; changed_by có thể nullable cho đến khi có users. Báo cáo migration, API/UI thay đổi và test.
```
