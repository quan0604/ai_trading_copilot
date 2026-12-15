# EXP-010-R2 — Báo cáo khắc phục tính toàn vẹn HistData Adapter

- **Trạng thái** READY_FOR_REVIEW
- **Ủy quyền** R1-DO-039
- **Workspace** C:\ai-trading-copilot-worktrees\r1-prereg-lock
- **Môi trường** Windows, Python 3.13.1, pytest 8.3.4
- **Remote** https://github.com/quan0604/ai_trading_copilot.git
- **Nhánh** research/r1-xauusd-quant-to-bot
**Base HEAD** d8598602fb4341cea40e3babed2a8b19949757f8

## Phạm vi và kết quả

Khắc phục sáu finding trong [QA R1](EXP-010-R1_QA_REPORT.md). Bản này sẵn sàng cho QA độc lập. Chưa có kết luận nghiệm thu hoặc quyền chạy EXP-020.

| Finding | Kết quả kiểm tra |
|---|---|
| CSV chỉ có dòng trắng | PASS. Iterator từ chối khi hết stream mà không có tick; download không công bố ZIP và manifest không thể được tạo. |
| Resume không khóa phiên bản và manifest | PASS. So sánh với hằng parser/schema hiện hành, đối chiếu các trường bất biến của manifest, gồm authority_refs, hash, member, kích thước, tháng và provenance. Manifest hiện hành phải được dựng từ archive trên đĩa bằng build_manifest trước khi gọi validate_resume. |
| Redirect và provenance | PASS. Kiểm tra HTTPS, host, port và userinfo ở từng redirect trước khi follow. Kiểm tra URL response cuối với đích đã xác thực. Lưu chuỗi URL đã bỏ query và fragment; không lưu form token. |
| Đích lưu trữ trong repository | PASS. Yêu cầu external_storage_root tồn tại; kiểm tra đường dẫn tuyệt đối, tên Windows, reparse point và containment của các worktree đã đăng ký. Cả ZIP và manifest đều dùng guard trước khi ghi và không ghi đè. |
| Duplicate không liền kề | PASS. Theo dõi các bộ Bid/Ask/Volume trong cùng timestamp, dùng Decimal để nhận diện giá trị tương đương. Giới hạn số tick mỗi nhóm; vượt giới hạn thì dừng. Timestamp đi ngược bị từ chối. |
| Status TXT nạp toàn bộ | PASS. Hash status theo block; ghi tên, kích thước và hash vào manifest. Không dùng ZipFile.read để nạp trọn member. |

Parser version tăng lên 1.2.0 vì hành vi kiểm tra dữ liệu thay đổi. Schema tick giữ nguyên histdata-generic-ascii-tick-v1. Tham số tháng nguồn, external root và authority refs được truyền tường minh tại các điểm ghi hoặc kiểm tra tương ứng. URL provenance lưu route đã bỏ query nên không phân biệt các query khác nhau trên cùng route.

## File bàn giao

| File | Nội dung |
|---|---|
| src/exploratory/histdata/adapter.py | Các guard, parser, provenance, manifest và resume |
| tests/test_exp010_histdata.py | Kiểm tra hợp đồng và roundtrip manifest |
| tests/test_exp010_r1_independent_qa.py | Chuyển characterization thành regression, bổ sung trường hợp đối kháng |
| docs/reviews/EXP-010-R2_REMEDIATION_REPORT.md | Báo cáo này |
| docs/reviews/EXP-010-R2_TEST_EVIDENCE.md | Lệnh, kết quả và giới hạn kiểm thử |
| CHANGELOG.md | Ghi nhận thay đổi và SHA-256 |

## SHA-256 baseline

| File | SHA-256 đã kiểm tra |
|---|---|
| baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine | c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4 |
| baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5 | 55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07 |
| configs/02_CONFIG_PRESETS.json | 146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e |

Protocol v1.1, baseline, P01/R1 tooling không thay đổi. Không tải dữ liệu, chuẩn hóa timezone, chạy backtest, truy cập DEV/HOLDOUT hoặc chạy MT5 runtime.

## Giới hạn và bước tiếp theo

- Windows không cấp quyền tạo symbolic link cho tài khoản kiểm thử, nên test symbolic link được skip. Test junction Windows đã chạy. Guard kiểm tra reparse point trên từng thành phần đường dẫn và kiểm tra lại trước khi công bố file.
- Kiểm tra đường dẫn không bảo đảm chống một tiến trình có quyền ghi cố tình thay junction giữa hai thao tác filesystem. Nên dùng thư mục lưu trữ do người vận hành kiểm soát. Guard cần Git và danh sách worktree đọc được, nếu không sẽ từ chối ghi.
- HTTP chỉ được mô phỏng trong kiểm thử. Chuỗi redirect HistData thực tế và đặc tính filesystem lưu raw chưa được xác minh bằng acquisition.
- Đề nghị QA độc lập rà lại sáu finding và evidence. Chỉ chuyển sang bước tiếp theo khi có quyết định phù hợp.

Git được kiểm tra remote sau khi push commit chứa báo cáo này. SHA commit bàn giao được ghi trong kết quả bàn giao của phiên làm việc.
