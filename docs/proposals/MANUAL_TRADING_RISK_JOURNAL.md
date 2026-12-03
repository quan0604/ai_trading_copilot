# Đề xuất 1 — Công cụ quản lý rủi ro và nhật ký giao dịch tay

**Để PO xem xét. Triển khai cần quyết định riêng bằng văn bản.** Công cụ dùng với quyết định giao dịch do PO thực hiện và độc lập với preset A/B/C.

| Phạm vi tối thiểu | Cách thực hiện dự kiến |
|---|---|
| Tính lot trước lệnh | Từ equity, % rủi ro, Entry, SL và đặc tả symbol. Hiển thị số tiền rủi ro và làm tròn xuống bước lot. Giá trị thiếu hoặc dưới min lot thì báo lý do. |
| Giới hạn lỗ ngày | Theo dõi PnL ròng trên phạm vi tài khoản và mốc ngày do PO chọn. Khi chạm ngưỡng, khóa luồng đề xuất/nhập lệnh do công cụ kiểm soát và cảnh báo rõ. Lệnh nhập trực tiếp ở nơi khác trong MT5 có thể đi ngoài luồng này. Can thiệp tự động hoặc đóng vị thế cần quyết định riêng. |
| Khoảng giờ tin | Cho PO khai báo sự kiện, múi giờ và khoảng cấm. Khóa luồng của công cụ trong khoảng đó. Lịch thủ công là phương án ban đầu để tránh phụ thuộc dữ liệu trả phí. |
| Nhật ký mọi lệnh MT5 | Thu giao dịch trên tài khoản đã được phép bằng sự kiện MT5 và bù từ lịch sử sau gián đoạn. Ghép vào/ra theo position ID, xử lý partial close, báo trường thiếu. Lưu dữ liệu local. |
| Báo cáo giao dịch thực tế của PO | Tính winrate theo vị thế, expectancy theo R sau chi phí và drawdown dựa trên chuỗi equity khi có đủ mẫu. Chỉ tính R khi ghi nhận được SL hoặc số tiền rủi ro lúc vào. |

**Tái sử dụng.** Kiểm đặc tả symbol và làm tròn lot từ EA, mô hình audit DEALS/ORDERS, ghép vòng đời theo ticket, phép tính expectancy sau chi phí, fixtures và checklist nghiệm thu của GĐ1.

**Phần mới.** Giao diện tính lot và nhập quy tắc rủi ro, nhật ký đa symbol cho lệnh tay, lưu checkpoint để chống ghi trùng, lịch tin do PO quản lý và báo cáo lịch sử/equity. Kiểm nguyên mẫu chỉ đọc trên Demo nếu được phê duyệt.

**Rủi ro cần PO chốt.** Xác định ranh giới ngày, cách xử lý lỗ thả nổi, phạm vi tài khoản/symbol, nơi lưu nhật ký và mức khóa thực tế với lệnh tay. Lệnh thiếu SL không có mẫu số R đáng tin cậy. Drawdown theo số dư đã đóng sẽ được ghi riêng nếu thiếu chuỗi equity.
