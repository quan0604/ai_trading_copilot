# GD0-QUANT-001 — Diff review

## Phạm vi diff

| File | Thay đổi | Giới hạn |
|---|---|---|
| `src/pine/EMA_9_20_Cross_Pro_v3.1.1.pine` | Thêm lựa chọn Preset; giữ nguyên input v3.1 thành các input Custom; thêm resolver A/B cho đủ 59 trường JSON và resolver mặc định cho 9 tham số research bị JSON lược bỏ; cập nhật metadata/tên phiên bản; nối `CONFIG_ID` vào cuối META và POSITION. | Phần xử lý sau khối `INDICATORS` so với baseline chỉ khác ở dòng META, trường CONFIG_ID cuối POSITION và nhãn phiên bản trong alert. |
| `docs/contracts/pine_audit2_v311.md` | Hợp đồng cấu trúc AUDIT2 cho Data Engineer. | Tài liệu mới. |
| `docs/reviews/GD0-QUANT-001_preset_mapping.md` | Mapping đủ trường JSON, giá trị A/B, Pine variable và Strategy Properties. | Tài liệu mới. |
| `docs/reviews/GD0-QUANT-001_diff_review.md` | Bản ghi review diff này. | Tài liệu mới. |
| `docs/reviews/GD0-QUANT-001_handover.md` | Bàn giao, checklist PO, changelog riêng task. | Tài liệu mới. |
| `tests/fixtures/synthetic/pine_audit_v311_SYNTHETIC.txt` | Ví dụ dòng AUDIT2 v3.1.1 với dữ liệu bịa đặt. | Không phải TradingView output hay bằng chứng giao dịch; META 18, POSITION 32 trường sau `AUDIT2`. |

`CHANGELOG.md`, baseline Pine, baseline MQL5, preset JSON, ORDER/FILL/LEG, và thuật toán CANDIDATE không bị sửa. Các trường AUDIT2 cũ giữ nguyên thứ tự và ý nghĩa; POSITION chỉ có trường mới ở cuối.

## Kết quả đối chiếu tĩnh

- So sánh literal resolver với JSON: đủ 59 trường mỗi preset A/B, cùng tên và kiểu Pine phù hợp.
- So sánh toàn bộ 83 khai báo input Custom với baseline: mặc định, giới hạn, bước, tùy chọn, tooltip và group được giữ nguyên.
- Các tham số research không xuất hiện trong JSON được dùng theo mặc định Pine v3.1 khi chọn A/B; Custom dùng input gốc.
- Rà soát 24 input ngoài JSON: 9 input research ảnh hưởng hành vi bị khóa về default v3.1 trong A/B; 15 input còn lại chỉ điều khiển log/chart/alert. UI Custom không thể làm đổi các giá trị hiệu lực A/B.
- Fixture SYNTHETIC khớp thứ tự/độ dài AUDIT2 v3.1.1: META 18, ORDER 19, FILL 13, LEG 18, POSITION 32 trường sau `AUDIT2`; CONFIG_ID là trường cuối META/POSITION.
- Checklist PO ghi nhận Strategy Properties, audit window, tickerid/feed, chart history và trạng thái đầu kỳ tại auditFrom.
- So sánh mã từ `INDICATORS` đến cuối sau khi loại ba khác biệt cho phép (META version/ID, POSITION trailing ID, alert version) cho kết quả giống baseline.
- Strategy Properties trong khai báo Pine giữ nguyên và khớp JSON: capital 2500 USD; pyramiding 0; process orders on close; slippage 5 ticks; commission 0; calc on every tick; bar magnifier off.
- SHA-256 ba file baseline khớp `baseline/SHA256SUMS.txt`.

## Pine qualifier và trạng thái compile

`selectedPreset` là `input string`. Các nhánh literal A/B và input Custom vì vậy tạo giá trị hiệu lực ở qualifier `input`, vẫn đáp ứng yêu cầu `simple` của các length như EMA; `htfTF`/`sessStr` cũng giữ qualifier input cho tham số timeframe/session. Cách dùng này phù hợp mô tả input qualifier trong tài liệu Pine v6 của TradingView. Dù vậy, chưa có compile thực tế trong TradingView: trạng thái vẫn là **UNVERIFIED** đến khi PO compile trên máy của PO.

Không có kiểm thử Pine compiler trong môi trường này. Các kiểm tra đã thực hiện là đối chiếu tĩnh theo yêu cầu task, không thay cho compile hoặc chạy Strategy Tester.

### Leader Review R1

Tại reviewed HEAD `c0d6732f26c7ac7929eb4b442d172c56bf7d435b`, Leader cho CONDITIONAL PASS. Follow-up R1 chỉ bổ sung/cập nhật tài liệu và fixture SYNTHETIC; Pine giữ nguyên byte-for-byte (SHA-256 `d59fcd5adcf2f8005074a03e2bdfe19b480705f82298db636bbea965332ae682`). PR #1 tiếp tục Draft; Auto-fix, auto-merge và merge không được bật/thực hiện.

## Backlog — không sửa trong task này

- Xác minh hành vi pivot S/R khi các high/low bằng nhau giữa Pine và EA (điểm chưa chốt trong checklist kỹ thuật requirements §6, mục 8).
- Đối chiếu độc lập các mức fill/SL/TP khi `process_orders_on_close`, slippage và feed TradingView khác MT5; không điều chỉnh Pine trong task preset.
- Theo dõi giới hạn/độ đầy đủ Pine Logs qua META, GAP, SUMMARY và kiểm tra PO compile/run trước khi Data Engineer dùng file.
