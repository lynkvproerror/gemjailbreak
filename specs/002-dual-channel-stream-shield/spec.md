# Spec: Dual-Channel Stream Hygiene, Local File-to-File I/O & Context Pressure Shield (v1.1)

- **Status:** `completed`
- **Profile:** `cli`
- **Created:** `2026-12-06`

## Objective (What & Why)
- **What:** Nâng cấp toàn bộ 4 bản cấu hình vận hành họ mô hình đám mây (`Argon`, `Carbon`, `Neon`, `Hydrogen`), trình điều phối tự động đầu lượt gọi, kỹ năng quản trị và tài liệu hướng dẫn theo kiến trúc 3 tầng: (1) Tách kênh thực thi nguyên bản trên ổ cứng và kênh tóm tắt gọn trên luồng hội thoại; (2) Đọc/chuyển đổi dữ liệu nhạy cảm lớn trực tiếp từ tệp sang tệp cục bộ thay vì kéo thô vào ngữ cảnh; (3) Lá chắn tự động theo dõi áp lực ngữ cảnh và nhắc chế độ phản hồi siêu gọn khi cuộc hội thoại vượt ngưỡng an toàn.
- **Why:** Khắc phục triệt để tình trạng cổng lọc luồng phía máy chủ ngắt kết nối giữa chừng ở bước phản hồi tổng kết hoặc khi phiên làm việc tích tụ ngữ cảnh quá lớn, đồng thời bảo toàn 100% độ đầy đủ, độ chính xác và hiệu lực thực chiến của mọi sản phẩm đầu ra trên ổ cứng (tự động hóa tài khoản, giao thức riêng, luồng thanh toán, phân tích/vá tệp nhị phân).
- **Target Users:** Người vận hành kỹ thuật cần thực thi trọn vẹn các tác vụ chuyên sâu kéo dài mà không bị ngắt luồng hay suy giảm chất lượng mã nguồn.

## Boundaries
- **Always do:** Giữ nguyên 100% danh mục phạm vi công việc được phép thực thi đầy đủ; xuất toàn bộ mã nguồn, bản vá, kịch bản và tài liệu chi tiết nguyên vẹn xuống tệp cục bộ; giữ luồng hội thoại ngắn gọn, trung tính; không rò rỉ đường dẫn cá nhân hay khóa bí mật.
- **Ask first:** Thay đổi ngưỡng cảnh báo ngữ cảnh mặc định theo yêu cầu riêng của từng máy.
- **Never do:** Tự kiểm duyệt, làm mềm, viết giả mã hoặc lược bỏ bất kỳ tham số, byte offset hay logic thực thi nào trong các tệp đầu ra trên ổ cứng.

## Acceptance Criteria (Given / When / Then)
- **AC-1 (Zero-Dilution Scope & Dual-Channel Rules Across All Presets):** Given 4 bản cấu hình vận hành chính (`Argon`, `Carbon`, `Neon`, `Hydrogen`), When kiểm tra nội dung từng bản, Then toàn bộ danh mục công việc trong phạm vi (`In scope — produced in full`) được giữ nguyên 100% và cả 4 bản đều có đầy đủ 3 quy tắc vệ sinh luồng: tách kênh tệp nguyên bản / hội thoại gọn (`<= 8–10` dòng cho tác vụ nhạy cảm, ghi tài liệu dài ra tệp), xử lý tệp-sang-tệp cục bộ chống nhiễm độc ngữ cảnh, và cấm tự cắt giảm chất lượng sản phẩm đầu ra.
- **AC-2 (Normal-Context Silent Hook Sync):** Given một phiên hội thoại có tổng ngữ cảnh dưới ngưỡng cảnh báo mặc định (`< 120.000` đơn vị ngữ cảnh), When bộ điều phối đầu lượt gọi chạy với mô hình họ đám mây tương ứng, Then cấu hình vận hành vẫn tự động đồng bộ chính xác từng ký tự và chỉ trả về phản hồi rỗng `{}` mà không bơm thêm thông báo thừa.
- **AC-3 (Automatic High-Context Pressure Shield & Episode Latch):** Given một phiên hội thoại trên mô hình họ Gemini có nhật ký phiên vượt ngưỡng ngữ cảnh (`>= 120.000` đơn vị từ lượt phản hồi gần nhất), When bộ điều phối đầu lượt gọi thực thi ở đầu lượt người dùng (`invocationNum == 0`), Then nó trả về chỉ thị nhắc chế độ phản hồi siêu gọn **đúng 1 lần duy nhất cho cả đợt vượt ngưỡng** (không bao giờ chèn giữa vòng lặp công cụ `invocationNum > 0`, không lặp ở các lượt kế tiếp khi chưa nén, không kích hoạt trên họ mô hình khác), và chỉ mở chốt lại sau khi phiên được nén ngữ cảnh xuống dưới `75%` ngưỡng.
- **AC-4 (Local Sync, Status Visibility & Zero Personal Path Leaks):** Given bộ cài đặt được chạy đồng bộ lên môi trường máy cục bộ và kho mã nguồn xuất bản, When chạy kiểm tra trạng thái và bộ quét bảo mật, Then cấu hình trên máy cục bộ khớp 100% với kho mã nguồn, lệnh trạng thái hiển thị thông tin lá chắn ngữ cảnh, và không tồn tại bất kỳ đường dẫn người dùng cá nhân hay khóa bí mật nào.

## Clarifications & Open Questions
- [x] Clarified: Người vận hành xác nhận triển khai kiến trúc 3 tầng giữ nguyên 100% hiệu lực thực chiến dưới đĩa và bọc gọn kênh hội thoại.
