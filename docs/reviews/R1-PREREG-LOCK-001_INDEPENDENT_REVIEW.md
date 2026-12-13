# Báo cáo Independent Specification Review — `R1-PREREG-LOCK-001` (`R1-DO-003`)

**Reviewer:** Independent Spec Reviewer (subagent độc lập `2fd9854e-5cae-401c-8d44-40b666c83590`)  
**Verdict:** `APPROVED_FOR_LOCK`  
**Findings trọng yếu (đổi PnL / số vị thế / quyết định cổng):** `0` (0 CRITICAL, 0 MAJOR, 1 MINOR đã xử lý trước khi commit)

---

## 1. Bảng kiểm 8 tiêu chí bắt buộc

| # | Tiêu chí | Kết quả | Bằng chứng đối chiếu trực tiếp |
|---|---|---|---|
| **1** | **Khớp nguồn authority & 18 quyết định `R1-DO-003` + `A-SCOPE-DEC-001`** | **PASS** | - `docs/research/authority/R1_SOURCE_PROGRAM_2026-12-03.md` xác minh SHA-256 khớp `1F2A2ABF4F4C730E8EF245E66F72D3D08997588D5D9547CB5650B5BF61757906`.<br>- `R1_PREREGISTRATION.md` (§2, §3.1, §3.2, §5) khớp 100% baseline `H1-G08` (`2.0R, midpoint, 3h`) & `H2-G09` (`2.0R, 0.10*ATR, PDH/PDL`), đủ 18 ô mỗi lưới, đúng 5 láng giềng trực giao mỗi baseline (`H1-G02/G07/G09/G11/G14` và `H2-G03/G07/G10/G11/G15`), vốn `2,500 USD` / `0.5% equity`, mô hình chi phí và toàn bộ ngưỡng cổng DEV/HOLDOUT/FORWARD.<br>- Khớp đầy đủ 18 quyết định `R1-AMB-001`..`R1-AMB-018` trong `R1_PREREG_DECISIONS.md` và `DECISIONS.md` (`R1-DO-003`). `A-SCOPE-DEC-001` được ghi nhận nhất quán ở `R1_PREREG_DECISIONS.md` §2, `DECISIONS.md` và `R1_PREREGISTRATION.md` (§1.1). |
| **2** | **Không mâu thuẫn nội tại, không "tùy DO chọn"/đa phương án, không sai Issue ID, không lỗi Markdown pipe** | **PASS** | - Toàn bộ quy tắc trong `R1_PREREGISTRATION.md` (§1–§6) là tất định, không còn cụm "tùy DO chọn" hay expected result đa phương án.<br>- Tất cả tham chiếu `R1-AMB-001`..`R1-AMB-018` trong §2–§6 khớp đúng chủ đề.<br>- Các bảng Markdown (§2, §3.1.2, §3.2.2, §6) hiển thị đúng cấu trúc cột; các biểu thức trị tuyệt đối trong bảng đều dùng `abs(...)` (`abs(Δt_signal)`, `abs(ΔR)`) thay cho ký tự pipe. |
| **3** | **Không có look-ahead rõ ràng** | **PASS** | - Chỉ dùng bar đã đóng (`close_utc <= t_decision`, §4.1).<br>- H2 dùng `ATR(M15,14)[i]` tại chính nến tín hiệu `i` đã đóng (§3.2.1.3); H1 dùng `ATR(D1,14)_{prev}` của ngày giao dịch hoàn chỉnh gần nhất (§3.1.1.3).<br>- H2 Asia Range chỉ kích hoạt với nến `open_utc >= LO_utc` (§3.2.1.1, §4.7).<br>- Time Exit / Early Close không nhìn tương lai: đóng tại quote hợp lệ đầu tiên `>= 20:00Z` hoặc từ `1` phút trước giờ đóng sớm đã biết trước (§4.1); không force-close hồi tố tại quote cuối trước `end_utc` (§4.10).<br>- M1 state machine chỉ dùng OHLC hiện tại và thanh lý cuối nến khi so sánh nhánh (§4.6). |
| **4** | **Không đổi baseline / grid / gates** | **PASS** | - Giữ nguyên baseline `H1-G08`, `H2-G09`, lưới 18 ô, 5 láng giềng trực giao và toàn bộ ngưỡng cổng (§3, §5).<br>- H2 SL buffer cố định `0.10 * ATR[i]` trên cả 18 ô, không gắn với `delta` (§3.2.1.6, §3.2.2, `R1-T19`).<br>- H2 reclaim giữ đúng công thức nguồn, không thêm full-range filter (§3.2.1.3, §4.7, `R1-T18`). |
| **5** | **Expected results xác định ở tất cả synthetic test cases (`>= 36` ca)** | **PASS** | - Bảng §6 có **40 ca** (`R1-T01`..`R1-T39` + `R1-T12B`, đạt `>= 36`).<br>- Kiểm tra riêng các ca trọng tâm (`R1-T10`, `R1-T12`, `R1-T12B`, `R1-T16`, `R1-T18`, `R1-T30`, `R1-T31`, `R1-T35`, `R1-T37`, `R1-T38`, `R1-T39`) đều có expected result đơn trị, xác định. |
| **6** | **Cost model và metric nhất quán** | **PASS** | - M1 fallback spread `< 30` mẫu/giờ UTC → `SPREAD_DATA_INSUFFICIENT` (§4.3, `R1-T25`).<br>- `0.02R` chỉ áp cho M1 fallback (`Slippage_USD = 0.02 * Initial_Risk_USD` mỗi lần khớp stop/market; Real ticks = `0R`) (§4.3, `R1-T26`, `R1-T39`).<br>- `Net_R = Net_USD / Initial_Risk_USD` thực tế (không thay bằng `0.5%` budget); `Initial_Risk_USD <= 0` hoặc thiếu SL/spec → `R=NA` & `INVALID_FOR_GATE` (§4.11, `R1-T33`).<br>- Báo cáo `Winrate` kèm **Wilson 95% CI**; Drawdown tính từ mốc ban đầu (`2,500 USD`) trên cả `cumulative net R` và `equity` (§4.11). |
| **7** | **Quy tắc xử lý dữ liệu thiếu** | **PASS** | - Outage: thiếu bar Asia Range → `ASIA_RANGE_INCOMPLETE` (§3.1.1.2, `R1-T05`); thiếu quote Time Exit → gắn lỗi dữ liệu, không tự bỏ vị thế (§4.1).<br>- Warm-up thiếu (`< 100` D1 hoặc `< 200` M15) → không chứng nhận run đủ dữ liệu (§4.2, `R1-T15`).<br>- Thiếu lịch tin / độ phủ lịch → `BLOCKED_DATA_AUTHORITY` (§4.9, `R1-T29`).<br>- Thiếu mapping server offset → `DATA_INVALID` (§4.1, `R1-T03`).<br>- Thiếu quote cuối kỳ (còn vị thế tại `end_utc`) → `INVALID_FOR_GATE` (§4.10, `R1-T30`). |
| **8** | **Kiểm tra finding khác đổi PnL / số vị thế / cổng** | **PASS** | - Không phát hiện mâu thuẫn, lỗ hổng hay điểm mơ hồ nào làm thay đổi PnL, số vị thế hoặc quyết định cổng trong `R1_PREREGISTRATION.md`, `R1_PREREG_DECISIONS.md`, `DECISIONS.md` (`R1-DO-003`) và `TASKS.md` (`R1-PREREG-001`). |

---

## 2. Danh sách Findings chi tiết

- **CRITICAL:** `0`
- **MAJOR:** `0`
- **MINOR (1 — Đã khắc phục trước commit khóa):**
  - **[MINOR-01] Chênh lệch số đếm ở tiêu đề §6 của `docs/research/R1_PREREGISTRATION.md`:** Tiêu đề ban đầu ghi `39 ca chuẩn hóa` trong khi bảng chứa **40 ca** (`R1-T01`..`R1-T39` và `R1-T12B`). Đã cập nhật thành `40 ca chuẩn hóa — CHƯA THỰC THI`.

---

## 3. Kết luận

Đặc tả `docs/research/R1_PREREGISTRATION.md` (`R1-PREREG-LOCK-001`) đã khớp hoàn toàn tài liệu nguồn `R1_SOURCE_PROGRAM_2026-12-03.md` và 18 quyết định chính thức `R1-DO-003` (`R1-AMB-001`..`R1-AMB-018`) cùng `A-SCOPE-DEC-001`, không còn mâu thuẫn nội tại hay look-ahead.

**Đề xuất:** `APPROVED_FOR_LOCK` — Đủ điều kiện commit khóa đặc tả R1 trên research branch riêng trong worktree sạch trước khi mở `R1-DATA-001`.
