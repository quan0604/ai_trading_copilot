# EXP-010-R3 — Báo cáo khắc phục Archive & HTTP Integrity

- Trạng thái: READY_FOR_REVIEW
- Ủy quyền: R1-DO-041
- Workspace: C:\ai-trading-copilot-worktrees\r1-prereg-lock
- Môi trường: Windows, Python 3.13.1, pytest 8.3.4
- Remote: https://github.com/quan0604/ai_trading_copilot.git
- Nhánh: research/r1-xauusd-quant-to-bot
- Base HEAD: a795cb4f1e5595a8f5f51b7bafebc8650f2252b4

## Kết quả

Hai finding trong [QA R2](EXP-010-R2_QA_REPORT.md) đã có regression test. Kết quả kiểm thử chi tiết nằm trong [test evidence](EXP-010-R3_TEST_EVIDENCE.md).

| Finding | Kết quả | Cách xử lý |
|---|---|---|
| QA-01 | PASS | Sao chép archive theo block vào file tạm riêng và tính SHA-256, số byte khi sao chép. CRC, member metadata, hash member và tick đều đọc từ snapshot này. Manifest lấy hash và số byte từ snapshot, không mở lại đường dẫn nguồn để tính hash sau khi đếm dòng. |
| QA-02 | PASS | Kiểm Content-Length khi có, từ chối giá trị sai định dạng, trùng lặp hoặc mâu thuẫn với Transfer-Encoding. Kiểm số byte nhận trước khi công bố; response bị cắt hoặc vượt độ dài khai báo bị từ chối. |

Download đối chiếu hash và kích thước snapshot với byte nhận qua HTTP. Sau khi kiểm tra tick, adapter sao chép sang file staging mới theo block, xác minh lại hash và kích thước rồi công bố bằng hard-link không ghi đè. File tạm được dọn trong nhánh thành công và thất bại. Parser version tăng từ 1.2.0 lên 1.2.1. Schema tick giữ nguyên.

Ba probe strict xfail của QA R2 đã chuyển thành test thường và giữ nguyên điều kiện kiểm tra. Bổ sung trường hợp ghi đè tại chỗ, thay file sau snapshot trước publication, Content-Length sai, trùng, mâu thuẫn, vượt giới hạn và response hợp lệ có hoặc không có header.

## File thay đổi

| File | Nội dung |
|---|---|
| src/exploratory/histdata/adapter.py | Snapshot, đối chiếu publication và kiểm tra độ dài HTTP |
| tests/test_exp010_r2_final_qa.py | Bỏ strict xfail, bổ sung probe tổng hợp |
| docs/reviews/EXP-010-R3_REMEDIATION_REPORT.md | Báo cáo này |
| docs/reviews/EXP-010-R3_TEST_EVIDENCE.md | Kết quả focused và full regression |
| CHANGELOG.md | Lý do và SHA-256 trước/sau |

## SHA-256 và phạm vi

Ba file baseline/preset khớp baseline/SHA256SUMS.txt.

| File | SHA-256 |
|---|---|
| baseline/pine/03_EMA_9_20_Cross_Pro_v3.1.pine | c8401236b913d483e2679917b2c3154f10a85f600cc77deed1d4dce11922f6f4 |
| baseline/mql5/04_EMA920_Pro_v31_Bot_v1.0.mq5 | 55612334122e982e21f741cd071c7ccbbb5f9994b79ff90eb064031bd43bba07 |
| configs/02_CONFIG_PRESETS.json | 146face21a1d5c827f07035846c5e2a7ff1fe9cbae7c838fd7a76c73cd640f5e |
| docs/research/exploratory/RESEARCH_PROTOCOL.md | 9fbf2ae84e10966fecc9b5c70b86d90847c65d7b6e24743c15c3334662b0b907 |

Protocol v1.1, P01/R1 tooling và baseline không thay đổi. Không acquisition, backtest hoặc MT5 runtime.

## Giới hạn

Snapshot dùng dung lượng đĩa tạm theo kích thước archive. File tạm nằm ngoài các worktree, dữ liệu được sao chép theo block. Khi download, cần thêm dung lượng cho file staging. Chưa đo dung lượng hoặc thời gian trên archive HistData thật.

Việc công bố dùng hard-link trên filesystem hỗ trợ thao tác này. Thư mục lưu trữ cần do người vận hành kiểm soát. Một tiến trình có quyền sửa trực tiếp file staging vẫn có thể gây race ở thao tác filesystem cuối. Kiểm thử xác minh các trường hợp thay và khôi phục đường dẫn nguồn.

Windows không cấp quyền tạo symbolic link cho tài khoản kiểm thử. Test junction và reparse được thực hiện. HTTP đều dùng response tổng hợp, chưa kiểm chứng kết nối thật.

## Bàn giao

Dừng tại READY_FOR_REVIEW. Đề nghị QA độc lập xác minh lại QA-01 và QA-02 tại commit bàn giao. SHA commit và kết quả xác minh remote được cung cấp trong thông báo bàn giao.
