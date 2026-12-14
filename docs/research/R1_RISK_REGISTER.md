# R1 • Sổ rủi ro và quyết định

14/12/2026 · [Kế hoạch](R1_MASTER_IMPLEMENTATION_PLAN.md) · [Task xử lý](R1_TASK_BREAKDOWN.md)

C/H/M là nghiêm trọng/cao/trung bình. B chặn bước liên quan, NB theo dõi. Xác suất **UNKNOWN cho cả 28 mục** vì chưa có thống kê tần suất. Cột bằng chứng nêu trạng thái quan sát, không suy xác suất từ một lần tái hiện. Owner trình TL đóng từng mục theo SHA và bằng chứng.

| ID | Rủi ro và tác động | Mức | Bằng chứng hoặc cách phát hiện | Giảm thiểu và quyết định | Owner |
|---|---|---|---|---|---|
| R01 | Thiếu giá 2025, không thể DEV | C B | Probe cũ thiếu lịch sử | Xác minh ticks, DO duyệt M1 nếu đủ căn cứ | Data/PO |
| R02 | Sai giờ làm lệch tín hiệu | C B | Mapping hai chiều trong source | F08, đối chiếu UTC độc lập | Data |
| R03 | Mất ngày vì coi empty là nghỉ | C B | Source mặc định holiday | F09, đòi session evidence | Data |
| R04 | Quote vô hiệu được READY | C B | Đã tái hiện mock | F10, chặn spread âm và nonfinite | QA |
| R05 | Warm-up và coverage giả | C B | Sparse mock | F11, dựng lại bar hoàn chỉnh | QA |
| R06 | Lịch hồi tố gây leakage | C B | Flag PIT và thiếu provenance | F12, DO xét snapshot có hiệu lực | Calendar |
| R07 | Phí sai làm tăng E | C B | Thiếu evidence 2025 | F13, xác minh cost và spec lịch sử | Quant Data |
| R08 | Mất dòng làm sai fill | H B | Mock lệch count | F14, readback và reconcile | Data |
| R09 | Resume thay identity | H B | Metadata ghi trước kiểm | F15, reject trước ghi | Data |
| R10 | Lịch thiếu tin vì lỗi metadata | H B | Source bỏ qua lỗi | F16, đối chiếu mọi record | MQL5 |
| R11 | Feed CFD hạn chế suy rộng | H NB | So quote và symbol | Giới hạn kết luận theo broker, sai contract thì block | TL |
| R12 | M1 không biết thứ tự giá | H B | Path counters | Dùng rule bảo thủ, chặn nếu sai mô hình | Execution |
| R13 | Look-ahead làm sai tín hiệu | C B | Future mutation | Cô lập snapshot và tập dữ liệu | Quant QA |
| R14 | Chọn tham số hậu nghiệm | C B | Kiểm run history | Khóa baseline, không cứu bằng grid | DO |
| R15 | Đỉnh tham số thiếu bền | H B | Grid và 5 neighbors | Áp gate gốc | Quant |
| R16 | Mẫu ít, thiếu bằng chứng | H B | N và cohort | N dưới 150 trượt DEV/HOLDOUT hợp lệ | DO |
| R17 | Python/EA khác execution | C B | Matching và reconciliation | Sửa implementation, không nới ngưỡng | QA |
| R18 | Tester sinh tick bù | C B | Minute bars, quality, Journal | Preflight, thiếu căn cứ thì không mở lượt | PO/QA |
| R19 | Restart, trùng lệnh, mất quote | C B | Incident và deal history | Khôi phục state, xử lý trước nghiệm thu | MQL5 |
| R20 | Lộ dữ liệu repo public | C B | Dry-run, staged diff | Allowlist, redaction, từ chối push | TL |
| R21 | Producer tự xác nhận lỗi chung | H B | Kiểm reviewer và SHA | QA độc lập tính tay và negative tests | DO |
| R22 | Kiến trúc phức tạp gây chậm | M NB | Review dependency | Local CLI, chỉ thêm module cần thiết | Architect |
| R23 | Tăng usage, chi phí hạ tầng | H B | Kiểm task/session và dịch vụ | Tái dùng context, chi phí cần PO duyệt | TL/PO |
| R24 | Sai SHA làm mất truy xuất | H B | Báo cáo trước theo DO-007, hiện HEAD khớp | So full SHA và remote readback | TL |
| R25 | Lịch 2026 thiếu, mất lượt HOLDOUT | C B | Preflight snapshot | Đóng băng trước Tester | DO |
| R26 | M1 không parity tương đương | C B | Feasibility trước DEV | DO xét khả thi, block nếu không tương đương | DO |
| R27 | Tag chỉ thấy local | M NB | ls-remote không trả ref | Bảo tồn tag, TL quyết định riêng | TL |
| R28 | Diễn giải sai độ độc lập 2026 | H B | Đối chiếu GĐ1 | Ghi phơi nhiễm trong mọi báo cáo ngoài mẫu | Research QA |

## Bằng chứng offline tại 5f86574

Sáu test tests/test_r1_data_export.py qua, có PermissionError khi pytest dọn thư mục tạm. Kiểm tra chẩn đoán riêng mock load_manifest, file existence, hash, calendar text và iterator của validator. Một partition khai 1 dòng, thực đọc 222 dòng gồm 210 mốc cách nhau 12 giờ từ 01/07/2024 UTC và một mốc 00 UTC ngày đầu mỗi tháng 2025. Lịch 250 ngày EUR LOW, bật cờ PIT. Bid = 2. Ba lần độc lập với Ask = 1, NaN, +Inf đều trả DATA_READY_REAL_TICKS, số ngày giờ 20 UTC bằng 0. Lần đầu có 222 spread âm. Đây là kiểm tra logic tổng hợp, chưa kiểm file MT5 thật hoặc chứng minh từng lỗi riêng lẻ. QA cần cô lập từng biến và có mẫu đối chứng hợp lệ.

## Phát hiện đề xuất, chờ TL phân loại

- **PLAN-F01** MQL5 dùng FormatIsoUtc(srv_ts) cho raw_iso_server, dễ gắn nhầm Z. Giữ server wall time và offset riêng.
- **PLAN-F02** written++ sau FileWrite chưa kiểm thành công. Đối chiếu lỗi ghi và readback.
- **PLAN-F03** symbol do CLI truyền thành expected symbol, currency chưa khóa đầy đủ. Kiểm identity XAUUSD.sml và USD.
- **PLAN-F04** example.csv.gz ngoài data/ chưa được *.csv bảo vệ. Kiểm output path, allowlist và đề xuất rule riêng.
- **PLAN-F05** Tester có thể sinh tick bù khi thiếu lịch sử. Xem [căn cứ kỹ thuật](R1_SYSTEM_ARCHITECTURE.md).
- **PLAN-F06** candidate A có risk mặc định 1% và ngưỡng tiền 50, khác source program. Trình PO trước Gate A.

## Quyết định theo tình huống

1. Thiếu tick → trình DO bằng chứng. Chỉ lấy M1 khi duyệt, kiểm đủ chi phí và khả năng parity. Cả hai không khả thi → DATA_BLOCKED.
2. Thiếu lịch biết trước → BLOCKED_DATA_AUTHORITY. Thiếu bằng chứng khác → DATA_PARTIAL hoặc DATA_BLOCKED. Không bỏ lọc tin, đổi broker hay mua dữ liệu.
3. DEV hợp lệ trượt → đóng riêng nhánh đó. Parity trượt → điều tra kỹ thuật, QA lại, khóa HOLDOUT. Chưa có mode tương đương → PARITY_BLOCKED_DATA_MODE.
4. HOLDOUT lỗi kỹ thuật → bảo toàn lượt và chuyển DO, không tự retry. HOLDOUT hoặc FORWARD hợp lệ trượt → dừng nhánh. Sự cố vận hành chưa xử lý chặn PASS.
5. Cả hai trượt → đóng tự động R1, A độc lập. Có nhánh vượt FORWARD → trình PO, chưa cấp quyền production.
