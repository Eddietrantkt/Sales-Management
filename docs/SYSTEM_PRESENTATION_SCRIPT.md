# CRM MVP — Kịch bản trình bày hệ thống

**Thời lượng:** khoảng 2–3 phút  
**Mục đích:** dùng khi giới thiệu hệ thống cho người nghe chưa biết code hoặc CRM.

## Bản thoại

Xin chào, đây là CRM MVP dùng để quản lý quan hệ giữa Sale, Dealer và các cơ hội bán hàng.

Về nghiệp vụ, hệ thống trả lời một câu hỏi đơn giản: Sale nào đang phụ trách Dealer nào, Dealer có những người liên hệ nào, và các cơ hội bán hàng đang tiến triển đến đâu?

Luồng chính bắt đầu bằng việc tạo một Sale đang active. Sau đó, hệ thống tạo một Dealer và gán Dealer cho Sale đó. Khi tạo Dealer active, hệ thống bắt buộc phải có một primary contact, tức là một người liên hệ chính có email hoặc số điện thoại.

Từ Dealer active, người dùng có thể tạo Opportunity. Opportunity bắt đầu ở trạng thái new và chỉ được chuyển tuần tự qua qualified, proposal, negotiation. Từ negotiation, Opportunity có thể đóng thành won với actual value, hoặc lost với lost reason.

Dashboard không dùng số liệu viết cứng trong frontend. Dashboard đọc dữ liệu đã commit trong PostgreSQL để tính số cơ hội đang mở, tổng giá trị pipeline kỳ vọng, tổng giá trị đã won và số lượng Opportunity theo từng stage.

Về kiến trúc, người dùng thao tác trên frontend React và Vite. Frontend gọi các API thật dưới prefix /api/v1. FastAPI nhận request và Pydantic kiểm tra format, kiểu dữ liệu và các trường bắt buộc. Sau đó service áp dụng luật nghiệp vụ và transaction. Repository dùng SQLAlchemy để truy cập PostgreSQL. Cuối cùng, PostgreSQL tiếp tục bảo vệ dữ liệu bằng foreign key, CHECK constraint, unique index và trigger.

Điểm quan trọng là hệ thống có nhiều lớp kiểm soát. Ví dụ, Sale inactive không thể nhận Dealer mới; Dealer active phải có primary contact active; Opportunity chỉ được tạo cho Dealer active; và Opportunity không được nhảy cóc trạng thái. Khi một thao tác gồm nhiều thay đổi, chẳng hạn terminate Sale và chuyển toàn bộ Dealer sang Sale thay thế, các thay đổi được thực hiện trong cùng một transaction. Nếu có lỗi, toàn bộ thao tác được rollback.

Hệ thống không hard-delete dữ liệu nghiệp vụ. Khi Sale hoặc Dealer không còn hoạt động, hệ thống dùng status như inactive, suspended hoặc terminated. Contact cũ được chuyển sang inactive. Opportunity được đóng bằng won hoặc lost để vẫn giữ lại thông tin cho báo cáo.

Phạm vi MVP cố ý chưa bao gồm authentication, users, phân quyền, lịch sử chuyển Sale, lịch sử ownership, đa tiền tệ, Dealer merge, reopen Opportunity và Product management UI/API. Ownership của Opportunity hiện được suy ra theo quan hệ Opportunity → Dealer → Sale, nên nếu Dealer được chuyển Sale thì Sale phụ trách hiện tại trong báo cáo cũng thay đổi.

Tóm lại, hệ thống tập trung chứng minh một luồng CRM nhỏ nhưng có dữ liệu quan hệ rõ ràng, validation, transaction, database constraints và dashboard lấy dữ liệu thật. Các giới hạn còn lại được ghi rõ để không nhầm phạm vi MVP với một CRM production đầy đủ.

## Khi demo trực tiếp

1. Mở Dashboard và nói đây là số liệu đọc từ PostgreSQL.
2. Mở Dealer detail, chỉ rõ trạng thái Dealer, Sale phụ trách và primary contact.
3. Mở Opportunity ở negotiation, chỉ rõ hai hướng close-won và close-lost.
4. Đóng Opportunity won và cho thấy Actual Won Value thay đổi.
5. Thử gán Dealer vào Sale inactive để minh họa lỗi HTTP 422.
6. Kết thúc bằng các giới hạn: chưa có auth, ownership history, multi-currency và hard-delete.

## Ba câu hỏi thường gặp

**Vì sao không có owner_sale_id trong Opportunity?**  
Vì Sale phụ trách được suy ra qua Opportunity → Dealer → Sale. Thêm field thứ hai có thể tạo hai nguồn dữ liệu mâu thuẫn.

**Vì sao không xóa bản ghi?**  
Vì dữ liệu bán hàng cần giữ lại cho quan hệ và báo cáo. MVP dùng lifecycle status hoặc close state thay cho hard-delete.

**Dữ liệu demo có phải mock ở frontend không?**  
Không. Seed tạo dữ liệu tổng hợp trong PostgreSQL; frontend không có mock fallback. Nếu API hoặc database lỗi, giao diện hiển thị lỗi thật.

