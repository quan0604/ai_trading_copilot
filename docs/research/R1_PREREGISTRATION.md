# R1-PREREGISTRATION — Đặc tả định lượng chính thức H1/H2 (Chương trình R1)

**Mã đặc tả:** `R1-PREREG-LOCK-001` (theo chỉ thị `R1-DO-003`)  
**Trạng thái:** `PREREG_LOCKED` *(chờ xác nhận review độc lập & commit khóa hợp lệ)*  
**Ngày ban hành:** 2026-12-13 (Asia/Ho_Chi_Minh)  
**Nguồn thẩm quyền:**
1. `docs/research/authority/R1_SOURCE_PROGRAM_2026-12-03.md` — SHA-256 `1f2a2abf4f4c730e8ef245e66f72d3d08997588d5d9547cb5650b5bf61757906`
2. `docs/research/R1_PREREG_DECISIONS.md` — 18 quyết định chính thức `R1-DO-003` (`R1-AMB-001`..`R1-AMB-018`) và `A-SCOPE-DEC-001`
3. `docs/DECISIONS.md` (`R1-DEC-001`, `R1-DO-001`, `R1-DO-003`)

---

## 1. Kỷ luật dữ liệu và phạm vi chương trình

1. **Giả thuyết duy nhất:** Chương trình R1 kiểm định độc lập đúng hai giả thuyết **H1** và **H2**. Không thêm giả thuyết H3. Nếu cả H1 và H2 trượt cổng, đóng hẳn nghiên cứu chiến lược tự động. Luồng A (Copilot `611cc0e`) hoạt động độc lập theo `A-SPEC-001`.
2. **Baseline cố định & lưới độ bền:** Mỗi giả thuyết giữ duy nhất **1 baseline cố định** và **18 tổ hợp lưới** để kiểm tra cao nguyên độ bền. Tuyệt đối không xếp hạng lưới để chọn tham số thay thế. HOLDOUT chỉ chạy duy nhất **baseline** một lần cho mỗi giả thuyết đủ điều kiện.
3. **Năm láng giềng trực giao:** Mỗi baseline có đúng **5 láng giềng trực giao** (đổi đúng 1 trục tham số sang mức liền kề). Tất cả 5 láng giềng đều phải đạt `E > 0R` sau chi phí.
4. **Ranh giới tập dữ liệu (UTC chuẩn theo `R1-AMB-001`):**
   - **DEV:** `[2025-01-01T00:00:00Z, 2026-01-01T00:00:00Z)` (năm lịch 2025 UTC).
   - **HOLDOUT:** `[2026-01-01T00:00:00Z, 2026-11-28T00:00:00Z)` (01/01/2026 đến hết 27/11/2026 UTC).
   - **FORWARD:** Paper trên MT5 Demo tối thiểu **8 tuần** (`>= 56` ngày liên tục) sau khi qua HOLDOUT.
   - Múi giờ Việt Nam (`Asia/Ho_Chi_Minh`) chỉ dùng để hiển thị báo cáo bổ sung; **không** dùng để thay đổi biên dữ liệu, cohort tháng/quý hay quy tắc giao dịch.
5. **Phơi nhiễm dữ liệu 2026:** Dữ liệu giá XAUUSD năm 2026 (`01–11/2026`) đã được quan sát trong GĐ1 (EMA 9/20); không tuyên bố tập 2026 là chưa từng được quan sát ở cấp chương trình.

---

## 2. Authority Mapping (Đối chiếu nguồn gốc với đặc tả khóa)

| Thành phần | Tài liệu nguồn `2026-12-03` (§3.1–3.6) | Quy tắc khóa trong `R1_PREREGISTRATION.md` | Tham chiếu quyết định |
|---|---|---|---|
| **Biên dữ liệu & cohort** | DEV 2025, HOLDOUT 01/01–27/11/2026 | Ngày lịch **UTC** `[2025-01-01Z, 2026-01-01Z)` và `[2026-01-01Z, 2026-11-28Z)`; cohort theo `signal_timestamp` UTC | `R1-AMB-001`, `R1-AMB-016` |
| **H1: London Open & Asia Range** | `LO = 08:00 Europe/London`; M5 từ `00:00 UTC` đến trước `LO` | M5 đóng hoàn toàn trong `[00:00:00 UTC, LO_utc)`, đầy đủ bar theo lịch phiên dự kiến | `R1-AMB-002`, `R1-AMB-003` |
| **H1: Lọc biên độ & lọc tin** | `0.5–2.0 × ATR(D1,14)` ngày trước; bỏ tin đỏ `[LO, LO+3h]` | `0.5 * ATR_prev <= Asia_Range <= 2.0 * ATR_prev` (D1 kết thúc `17:00 America/New_York`); tin đỏ USD High-Impact tại `[LO, LO+W]` | `R1-AMB-004`, `R1-AMB-012`, `R1-AMB-015`, `R1-AMB-018` |
| **H1: OCO, SL, TP, Exit, Cap** | BuyStop `High + 0.05×Range`, SellStop `Low − 0.05×Range`; SL `midpoint`; TP `2.0R`; hủy sau `3h`; thoát `20:00 UTC`; max 1/ngày | Baseline `H1-G08` (`2.0R, midpoint, 3h`); lưới 18 ô (`TP {1.5,2,3}R × SL {midpoint, opposite_edge} × W {2,3,4}h`); `opposite_edge = Asia_Low/High` | `R1-AMB-007`, `R1-AMB-008`, `R1-AMB-018` |
| **H2: PDH/PDL, Khung, Cửa sổ** | PDH/PDL kết thúc `17:00 NY`; M15 đóng `07:00–17:00 UTC` | 40 nến M15 (`open_utc` từ `07:00Z` đến `16:45Z`, entry cuối kế hoạch `17:00Z`); không trì hoãn entry | `R1-AMB-003`, `R1-AMB-004` |
| **H2: Sweep, Entry, SL, TP, Exit, Cap** | Short `High > Level + 0.1×ATR(M15,14)` & `Close < Level` (Long đối xứng); Market open nến sau; SL cực trị `± 0.1×ATR`; TP `2.0R`; thoát `20:00 UTC`; `1/mức/ngày`, `2/ngày`; bỏ `±30m` tin đỏ | Baseline `H2-G09` (`2.0R, 0.1×ATR, PDH/PDL`); lưới 18 ô (`TP {1.5,2,3}R × δ {0.05,0.1,0.2} × mức {PDH/PDL, +Asia}`); SL buffer cố định `0.1×ATR[i]`; max `1` vị thế mở cùng lúc | `R1-AMB-004`, `R1-AMB-010`, `R1-AMB-011`, `R1-AMB-012` |
| **Vốn, sizing & chi phí** | Vốn `2,500 USD`, risk `0.5% equity`; DEV tick thật hoặc M1 + `median_2026[h]×1.25` + `0.02R/khớp stop-market`; HOLDOUT Tester real ticks | Sizing động theo `0.5% equity`; `0.02R` chỉ cho M1 fallback (`Slippage_USD = 0.02 × Initial_Risk_USD` mỗi lần khớp stop/market); `< 30` mẫu spread giờ → `SPREAD_DATA_INSUFFICIENT` | `R1-AMB-005`, `R1-AMB-006`, `R1-AMB-007`, `R1-AMB-014` |
| **Parity & Cổng** | Parity Python–EA `>= 95%` trên 3 tháng DEV; DEV/HOLDOUT/FORWARD gates | Mặc định `01–03/2025 UTC`; `Recall >= 95%`, `Precision >= 95%`, và `>= 95%` cặp ghép đạt `<= 1 tick` & `<= 0.05R` | `R1-AMB-017` |

---

## 3. Baseline và Grid Manifest

### 3.1. Giả thuyết H1 — Asian Range London Breakout (`H1-G08`)

#### 3.1.1. Quy tắc giao dịch tất định (Baseline `H1-G08`)
1. **London Open (`LO_utc`):** `08:00:00` giờ `Europe/London` theo `tzdb` IANA từng ngày (`07:00:00Z` khi BST, `08:00:00Z` khi GMT) (`R1-AMB-002`).
2. **Asian Range (`M5`):** Gồm toàn bộ nến `M5` đóng hoàn toàn trong `[00:00:00 UTC, LO_utc)` (`open_utc >= 00:00:00Z` và `close_utc <= LO_utc`). Yêu cầu đủ bar theo lịch phiên dự kiến; thiếu bar ngoài lịch nghỉ → bỏ ngày (`ASIA_RANGE_INCOMPLETE`) (`R1-AMB-003`).
   - `Asia_High = max(High_M5)`, `Asia_Low = min(Low_M5)`, `Asia_Range = Asia_High - Asia_Low`.
3. **Lọc ngày tại `LO_utc`:**
   - **Lọc biên độ ATR D1:** Hợp lệ khi `0.5 * ATR(D1,14)_{prev} <= Asia_Range <= 2.0 * ATR(D1,14)_{prev}` (`R1-AMB-018`), với `ATR(D1,14)_{prev}` là Wilder RMA(14) của ngày giao dịch kết thúc `17:00 America/New_York` hoàn chỉnh gần nhất (`R1-AMB-004`).
   - **Lọc tin đỏ:** Bỏ ngày nếu lịch tin đã biết tại `LO_utc` có sự kiện High-Impact `USD` rơi vào `[LO_utc, LO_utc + W]` (`W = 3h` cho baseline) (`R1-AMB-012`, `R1-AMB-015`).
   - **Trạng thái phẳng:** Không đặt OCO nếu còn vị thế H1 mở trước `LO_utc`.
4. **Đặt cặp pending OCO tại `LO_utc`:**
   - `BuyStop_px = ceil_tick(Asia_High + 0.05 * Asia_Range)`
   - `SellStop_px = floor_tick(Asia_Low - 0.05 * Asia_Range)`
   - **SL (`midpoint`):** `SL_raw = (Asia_High + Asia_Low) / 2`; làm tròn bảo thủ: Long `floor_tick(SL_raw)`, Short `ceil_tick(SL_raw)`.
   - **Sizing & TP (`2.0R`):** Tính `Planned_Risk_Dist = abs(Pending_Entry_px - SL_px)` (kiểm tra `> 0` và `>= stops_level`). Lot làm tròn xuống `vol_step` sao cho tổn thất kế hoạch `<= 0.5% * equity` (`vol_min <= lot <= vol_max`) (`R1-AMB-007`). `TP_px`: Long `floor_tick(Pending_Entry_px + TP_mult * Planned_Risk_Dist)`, Short `ceil_tick(Pending_Entry_px - TP_mult * Planned_Risk_Dist)` (`TP_mult = 2.0` ở baseline).
   - **Gap tại `LO_utc`:** Nếu quote đầu tiên tại `LO_utc` đã vượt `BuyStop_px` (`Ask >= BuyStop_px`) hoặc `SellStop_px` (`Bid <= SellStop_px`), mô phỏng khớp market tức thời tại quote đó nếu đủ điều kiện thực thi (hủy phía còn lại); nếu gap fill thực tế làm rủi ro vượt ngân sách `0.5%`, ghi nhận vượt risk budget, không che giấu (`R1-AMB-007`).
5. **Cửa sổ vào lệnh & OCO:**
   - Hiệu lực: `[LO_utc, LO_utc + W)` (`W = 3h` ở baseline). Hủy lệnh chờ tại `t >= LO_utc + W` (`EXPIRED`).
   - Kích hoạt: Buy khi `Ask >= BuyStop_px`, Sell khi `Bid <= SellStop_px`; hủy ngay phía còn lại. Tối đa `1` vị thế H1/ngày (`R1-AMB-008`).
6. **Thoát lệnh:**
   - Chạm `TP_px` (Limit: Long `Bid >= TP_px`, Short `Ask <= TP_px`) hoặc `SL_px` (Stop: Long `Bid <= SL_px`, Short `Ask >= SL_px`).
   - **Time Exit:** Đóng mọi vị thế mở tại quote thực thi hợp lệ đầu tiên ở hoặc sau `20:00:00 UTC` (hoặc quote đầu tiên từ `1` phút trước giờ đóng cửa sớm dự kiến của phiên đã biết trước, trước khi phiên kết thúc) (`R1-AMB-003`).

#### 3.1.2. Bảng lưới 18 tổ hợp H1 (`H1-G01`..`H1-G18`)

Không gian: `TP ∈ {1.5R, 2.0R, 3.0R} × SL ∈ {midpoint, opposite_edge} × W ∈ {2h, 3h, 4h}`.  
Khi `SL = opposite_edge`: Long `SL = floor_tick(Asia_Low)`, Short `SL = ceil_tick(Asia_High)` (`R1-AMB-018`).

| Mã ô | TP | SL | Cửa sổ `W` | Vai trò / Láng giềng |
|---|---:|---|---:|---|
| `H1-G01` | 1.5R | `midpoint` | 2h | Lưới |
| `H1-G02` | 1.5R | `midpoint` | 3h | **Láng giềng TP− của H1-G08** |
| `H1-G03` | 1.5R | `midpoint` | 4h | Lưới |
| `H1-G04` | 1.5R | `opposite_edge` | 2h | Lưới |
| `H1-G05` | 1.5R | `opposite_edge` | 3h | Lưới |
| `H1-G06` | 1.5R | `opposite_edge` | 4h | Lưới |
| `H1-G07` | 2.0R | `midpoint` | 2h | **Láng giềng W− của H1-G08** |
| **`H1-G08`** | **2.0R** | **`midpoint`** | **3h** | **BASELINE H1 (khóa theo nguồn)** |
| `H1-G09` | 2.0R | `midpoint` | 4h | **Láng giềng W+ của H1-G08** |
| `H1-G10` | 2.0R | `opposite_edge` | 2h | Lưới |
| `H1-G11` | 2.0R | `opposite_edge` | 3h | **Láng giềng SL của H1-G08** |
| `H1-G12` | 2.0R | `opposite_edge` | 4h | Lưới |
| `H1-G13` | 3.0R | `midpoint` | 2h | Lưới |
| `H1-G14` | 3.0R | `midpoint` | 3h | **Láng giềng TP+ của H1-G08** |
| `H1-G15` | 3.0R | `midpoint` | 4h | Lưới |
| `H1-G16` | 3.0R | `opposite_edge` | 2h | Lưới |
| `H1-G17` | 3.0R | `opposite_edge` | 3h | Lưới |
| `H1-G18` | 3.0R | `opposite_edge` | 4h | Lưới |

**5 láng giềng trực giao của `H1-G08`:** `H1-G02`, `H1-G14`, `H1-G11`, `H1-G07`, `H1-G09`.

---

### 3.2. Giả thuyết H2 — Previous Day Liquidity Sweep (`H2-G09`)

#### 3.2.1. Quy tắc giao dịch tất định (Baseline `H2-G09`)
1. **Mức thanh khoản (`PDH/PDL`):** High và Low của ngày giao dịch hoàn chỉnh gần nhất kết thúc lúc `17:00:00 America/New_York` (`R1-AMB-004`). Trong biến thể lưới `PDH/PDL + Asia Range`, bổ sung `Asia_High`/`Asia_Low` (tính như H1) nhưng chỉ hoạt động đối với các nến `M15` có `open_utc >= LO_utc` (`R1-AMB-010`).
2. **Khung & cửa sổ tín hiệu (`M15`):** Gồm **40 nến `M15`** đã đóng nằm hoàn toàn trong `07:00–17:00 UTC` (`open_utc` từ `07:00:00Z` đến `16:45:00Z`; thời điểm entry kế hoạch của nến cuối là `17:00:00Z`) (`R1-AMB-003`).
3. **Điều kiện Sweep & Reclaim (không lọc full-range):** Tại nến `M15` `i` vừa đóng, dùng `ATR(M15,14)[i]` (Wilder RMA) (`R1-AMB-004`):
   - **Short tại mức đỉnh (`Level_High`):** `High[i] > Level_High + delta * ATR[i]` và `Close[i] < Level_High` (`delta = 0.1` ở baseline).
   - **Long tại mức đáy (`Level_Low`):** `Low[i] < Level_Low - delta * ATR[i]` và `Close[i] > Level_Low`.
   - **Đa mức / hai hướng (`R1-AMB-010`):** Nếu 1 nến thỏa nhiều mức cùng hướng → chọn **mức ngoài cùng** (`max` cho Short, `min` cho Long; hòa giá ưu tiên `PDH/PDL`); nếu mức được chọn đã hết quota ngày → bỏ tín hiệu (không chuyển sang mức trong). Nếu 1 nến thỏa cả Long lẫn Short → bỏ nến.
4. **Lọc tin đỏ (`R1-AMB-012`):** Chặn tín hiệu nếu `close_utc(i)` hoặc `entry_time` (`open_utc(i+1)`) rơi vào đoạn đóng `[t_red - 30 phút, t_red + 30 phút]` của sự kiện High-Impact `USD`.
5. **Vào lệnh & Gap check (`R1-AMB-007`):**
   - Lệnh Market tại mở nến `M15` kế tiếp (`open_utc(i+1)`): Long dùng `Ask`, Short dùng `Bid`. Không trì hoãn entry sang nến `M15` khác nếu bỏ lỡ (`R1-AMB-003`).
   - **Gap check trước khi mở:** Nếu quote entry tại `open_utc(i+1)` đã nằm ở hoặc vượt phía bất hợp lệ của `SL_px` → **không mở vị thế**, ghi `ENTRY_INVALIDATED_BY_GAP` (`R1-AMB-007`).
6. **SL (cố định trên toàn bộ 18 ô) & TP:**
   - **SL:** Short `SL_px = ceil_tick(High[i] + 0.1 * ATR[i])`; Long `SL_px = floor_tick(Low[i] - 0.1 * ATR[i])`. Buffer `0.1 * ATR[i]` cố định cho cả 18 ô.
   - **TP (`2.0R` ở baseline):** Tính từ `Planned_Risk_Dist = abs(Entry_quote - SL_px)` tại thời điểm vào lệnh: Long `floor_tick(Entry_quote + TP_mult * Planned_Risk_Dist)`, Short `ceil_tick(Entry_quote - TP_mult * Planned_Risk_Dist)`. Lot làm tròn xuống `vol_step` với ngân sách `0.5% * equity`.
7. **Thoát lệnh & Giới hạn (`R1-AMB-011`):**
   - Chạm `TP_px`, `SL_px`, hoặc Time Exit lúc `20:00:00 UTC` (hoặc quy tắc đóng cửa sớm `R1-AMB-003`). Vị thế đã mở trước tin không bị đóng ép vì tin tức (`R1-AMB-012`).
   - Tối đa **`1` vị thế đang mở** cùng lúc (`max_concurrent_H2 = 1`), tối đa **`1` vị thế/mức/ngày**, tối đa **`2` vị thế/ngày** (reset theo ngày **UTC**). Quota chỉ tiêu tốn khi có entry fill thực tế. Tín hiệu xuất hiện khi đang có vị thế mở bị bỏ qua, không xếp hàng hay replay.

#### 3.2.2. Bảng lưới 18 tổ hợp H2 (`H2-G01`..`H2-G18`)

Không gian: `TP ∈ {1.5R, 2.0R, 3.0R} × delta ∈ {0.05, 0.10, 0.20}×ATR × mức ∈ {PDH/PDL, PDH/PDL + Asia}`. SL buffer cố định `0.10 × ATR[i]`.

| Mã ô | TP | Độ xuyên (`delta`) | Tập mức | SL buffer | Vai trò / Láng giềng |
|---|---:|---:|---|---:|---|
| `H2-G01` | 1.5R | 0.05 × ATR | `PDH/PDL` | 0.10 × ATR | Lưới |
| `H2-G02` | 1.5R | 0.05 × ATR | `PDH/PDL + Asia` | 0.10 × ATR | Lưới |
| `H2-G03` | 1.5R | 0.10 × ATR | `PDH/PDL` | 0.10 × ATR | **Láng giềng TP− của H2-G09** |
| `H2-G04` | 1.5R | 0.10 × ATR | `PDH/PDL + Asia` | 0.10 × ATR | Lưới |
| `H2-G05` | 1.5R | 0.20 × ATR | `PDH/PDL` | 0.10 × ATR | Lưới |
| `H2-G06` | 1.5R | 0.20 × ATR | `PDH/PDL + Asia` | 0.10 × ATR | Lưới |
| `H2-G07` | 2.0R | 0.05 × ATR | `PDH/PDL` | 0.10 × ATR | **Láng giềng delta− của H2-G09** |
| `H2-G08` | 2.0R | 0.05 × ATR | `PDH/PDL + Asia` | 0.10 × ATR | Lưới |
| **`H2-G09`** | **2.0R** | **0.10 × ATR** | **`PDH/PDL`** | **0.10 × ATR** | **BASELINE H2 (khóa theo nguồn)** |
| `H2-G10` | 2.0R | 0.10 × ATR | `PDH/PDL + Asia` | 0.10 × ATR | **Láng giềng mức của H2-G09** |
| `H2-G11` | 2.0R | 0.20 × ATR | `PDH/PDL` | 0.10 × ATR | **Láng giềng delta+ của H2-G09** |
| `H2-G12` | 2.0R | 0.20 × ATR | `PDH/PDL + Asia` | 0.10 × ATR | Lưới |
| `H2-G13` | 3.0R | 0.05 × ATR | `PDH/PDL` | 0.10 × ATR | Lưới |
| `H2-G14` | 3.0R | 0.05 × ATR | `PDH/PDL + Asia` | 0.10 × ATR | Lưới |
| `H2-G15` | 3.0R | 0.10 × ATR | `PDH/PDL` | 0.10 × ATR | **Láng giềng TP+ của H2-G09** |
| `H2-G16` | 3.0R | 0.10 × ATR | `PDH/PDL + Asia` | 0.10 × ATR | Lưới |
| `H2-G17` | 3.0R | 0.20 × ATR | `PDH/PDL` | 0.10 × ATR | Lưới |
| `H2-G18` | 3.0R | 0.20 × ATR | `PDH/PDL + Asia` | 0.10 × ATR | Lưới |

**5 láng giềng trực giao của `H2-G09`:** `H2-G03`, `H2-G15`, `H2-G07`, `H2-G11`, `H2-G10`.

---

## 4. Đặc tả vận hành đã khóa (15 nhóm quy tắc)

1. **Timezone, DST, Timestamp & Ranh giới phiên (`R1-AMB-001`, `R1-AMB-002`, `R1-AMB-003`):**
   - Toàn bộ dữ liệu quy về UTC theo `tzdb` IANA và bảng offset lịch sử trong manifest (phân biệt epoch UTC vs server timestamp; cấm đổi offset 2 lần; thiếu mapping → `DATA_INVALID`).
   - Bar lưu `open_utc`, `close_utc = open_utc + tf_sec`; chỉ dùng bar có `close_utc <= t_decision`.
   - Time Exit tại quote thực thi hợp lệ đầu tiên `>= 20:00:00 UTC`; nếu phiên đóng sớm đã biết trước `< 20:00Z`, đóng tại quote đầu tiên từ `1` phút trước giờ đóng cửa dự kiến, trước khi phiên kết thúc (không nhìn tương lai). Thiếu quote do outage → đánh dấu lỗi dữ liệu, không tự bỏ vị thế.
2. **ATR, Warm-up & Chống Look-Ahead (`R1-AMB-004`):**
   - Wilder RMA(14) seed bằng SMA của 14 TR hoàn chỉnh đầu tiên: `TR_t = max(H_t - L_t, abs(H_t - C_{t-1}), abs(L_t - C_{t-1}))`, `ATR_t = (ATR_{t-1} * 13 + TR_t) / 14`.
   - D1 kết thúc `17:00 America/New_York` (dùng chung cho `PDH/PDL` và `ATR(D1,14)`; phiên Chủ nhật mở cửa gộp vào ngày giao dịch tương ứng, không tạo D1 stub).
   - Warm-up tối thiểu: `100` D1 + `200` M15 đã đóng; khóa điểm seed, `prevClose` và nguồn warm-up trong manifest. Thiếu warm-up → không chứng nhận run đủ dữ liệu.
3. **Bid/Ask, Spread, Commission & Slippage (`R1-AMB-005`, `R1-AMB-006`):**
   - Long entry / Short exit = `Ask`; Short entry / Long exit = `Bid`. Long SL/TP kiểm trên `Bid`; Short SL/TP kiểm trên `Ask`.
   - OHLC là Bid (hoặc nguồn tương đương có chứng minh trong manifest). M1 fallback: `Ask = Bid + median_spread_2026[hour_utc] * 1.25`. Không tính spread 2 lần. Bất kỳ giờ UTC cần thực thi nào có `< 30` mẫu spread hợp lệ hoặc nguồn thiếu đại diện → `SPREAD_DATA_INSUFFICIENT`.
   - Slippage mô hình `0.02R` **chỉ áp dụng cho M1 fallback**: `Slippage_USD = 0.02 * Initial_Risk_USD` cho mỗi lần khớp Stop/Market (Entry Stop/Market, Exit SL/Time Exit; `0R` cho Limit TP). Không dịch giá fill đồng thời với trừ chi phí. Real ticks không trừ slippage M1 fallback.
4. **Gap Fills, Tick-Size & Lot Rounding (`R1-AMB-007`):**
   - Gap fill bất lợi tại quote thực thi khả dụng, không hồi tố giá stop.
   - H1: tại `LO`, nếu quote đầu tiên đã vượt stop → khớp market tức thời nếu đủ điều kiện; sizing pending theo planned risk, nếu gap fill làm vượt ngân sách `0.5%`, ghi nhận vượt risk budget.
   - H2: entry hợp lệ khi `Entry_Ask > SL` (Long) hoặc `Entry_Bid < SL` (Short), thỏa `stops_level`, và executable exit quote (`Bid` cho Long, `Ask` cho Short) chưa chạm/xuyên `SL`; nếu vi phạm trước khi vào lệnh → không mở vị thế, ghi `ENTRY_INVALIDATED_BY_GAP`. Vị thế đã mở mà gap xuyên SL ghi theo giá thực thi thực tế.
   - Sizing `0.5% equity` tại lúc tính lot, làm tròn xuống `vol_step`, kiểm `vol_min/max`, `stops_level`, `tick_size`, contract spec; không ép lot min khi vượt ngân sách. Làm tròn Long/Short đối xứng.
5. **Pending OCO & Dual Trigger (`R1-AMB-008`):**
   - H1: `Ask >= BuyStop`, `Bid <= SellStop`; hủy sibling sau entry; hết hạn tại `t >= LO + W`; tối đa 1 vị thế H1/ngày.
   - Real ticks xử lý tuần tự theo timestamp & thứ tự nguồn; nếu 2 trigger đồng thời không rõ thứ tự → ghi ambiguity, áp quy tắc bảo thủ. M1 xử lý theo mục 6 dưới đây.
6. **Mô phỏng Event-State Machine trên M1 (`R1-AMB-009`):**
   - Chỉ dùng OHLC nến hiện tại và trạng thái trước nến.
   - Mô phỏng 2 canonical path `O→H→L→C` và `O→L→H→C`, **đồng thời** kiểm tra khả năng tồn tại trình tự `entry → SL` trong biên OHLC dù 2 canonical path không thể hiện trình tự đó; nếu trình tự bất lợi này khả thi về giá, trạng thái và trigger thì không mặc định cả 2 canonical path thắng = chắc chắn thắng.
   - Chọn kết quả bất lợi nhất trong tập trình tự khả thi đã đặc tả. Nếu một nhánh đã đóng và nhánh khác còn mở tại cuối nến, so sánh `net R` cuối nến theo giá thanh lý Bid/Ask tương ứng (không dùng nến tương lai). Tie-break cố định: ưu tiên kết quả có `net R` thấp hơn; nếu bằng nhau ưu tiên trạng thái đã đóng SL.
   - Báo riêng: `M1_PATH_AMBIGUOUS`, `M1_OCO_DUAL_TRIGGER`, số lượng và tỷ lệ % vị thế chịu ảnh hưởng.
7. **H2 Đa Mức / Hai Hướng (`R1-AMB-010`):**
   - Đúng công thức reclaim nguồn (không thêm full-range filter). Asia Range chỉ mở với `open_utc >= LO_utc`. Đa mức cùng hướng chọn mức ngoài cùng (hòa ưu tiên `PDH/PDL`); nếu hết quota thì bỏ tín hiệu. Hai hướng đối nghịch cùng bar → bỏ bar.
8. **H2 Overlapping & Daily Limits (`R1-AMB-011`):**
   - Tối đa `1` vị thế mở cùng lúc (`max_concurrent_H2 = 1`), `1/mức/ngày`, `2/ngày` (reset UTC). Chỉ tiêu tốn quota khi entry fill thực tế; không xếp hàng/replay.
9. **News Calendar & Dữ liệu thiếu (`R1-AMB-012`):**
   - Lọc High-Impact `USD` từ một nguồn miễn phí có taxonomy rõ ràng; lưu manifest, timezone, event ID, scheduled timestamp, SHA-256; chỉ dùng lịch biết được tại thời điểm quyết định.
   - H1 kiểm tại `LO` trên `[LO, LO+W]`; H2 kiểm cả `signal_close` và `entry` trên `[t-30m, t+30m]`. Vị thế đã mở trước tin không bị đóng ép. Thiếu xác minh độ phủ lịch hoặc timestamp trọng yếu → `BLOCKED_DATA_AUTHORITY`.
10. **Ranh giới dữ liệu & cuối kỳ (`R1-AMB-013`):**
    - Biên UTC (`R1-AMB-001`). Bắt đầu flat `2,500 USD`; warm-up không tạo lệnh/đổi equity; không giao dịch ngoài cửa sổ; áp time exit `20:00Z` / phiên đóng sớm; **không** force-close hồi tố tại quote cuối trước `end_utc`. Nếu còn vị thế tại `end_utc` do thiếu dữ liệu/lỗi thực thi → `INVALID_FOR_GATE`.
11. **Initial Risk, Net R, Metrics & `R=NA` (`R1-AMB-014`):**
    - `Initial_Risk_USD` = khoảng cách giá entry thực tế bình quân theo volume tới SL ban đầu × volume thực tế × contract spec (quy đổi USD, đối chiếu tương đương `OrderCalcProfit`).
    - `Net_USD = Gross_Profit + Commission + Swap + Fee - Modeled_Slippage` (đúng dấu). `Net_R = Net_USD / Initial_Risk_USD`.
    - `Initial_Risk_USD <= 0` hoặc thiếu SL/spec → `R=NA` và `INVALID_FOR_GATE`.
    - Metrics: `PF = Sum(Net_USD > 0) / abs(Sum(Net_USD < 0))` (0 lỗ có lãi = `+Infinity`; 0 lệnh = không xác định, ô không dương); `E = Mean(Net_R)`; `Winrate = Count(Net_R > 0) / N` kèm **Wilson 95% CI**; báo thêm `avg_win_R`, `avg_loss_R`, `realized_payoff_ratio`; báo drawdown trên `cumulative net R` và `equity` (gồm mốc ban đầu `2,500 USD`); báo riêng `closed-position DD` và `mark-to-market DD` nếu dữ liệu hỗ trợ.
12. **Cohort Tháng/Quý UTC & Best Month (`R1-AMB-016`):**
    - Gán theo `signal_timestamp` UTC (`LO` với H1, `close_time` nến tín hiệu với H2). Tháng/quý dương khi `sum(Net_R) > 0`; tháng/quý rỗng là không dương.
    - Best month = `sum(Net_R)` cao nhất (tie-break: `sum(Net_USD)` cao hơn, rồi tháng sớm hơn). Bỏ toàn bộ cohort best month và tính lại `E` trên cùng run.
13. **Python–EA Parity (`R1-AMB-017`):**
    - Mặc định `01–03/2025 UTC`; chỉ dịch nếu manifest trước DEV chứng minh Q1 thiếu coverage/dữ liệu thực thi tương đương. Nếu DEV dùng M1 mà không tạo được môi trường EA tương đương → `PARITY_BLOCKED_DATA_MODE`.
    - Ghép 1–1 max cardinality theo `(hypothesis_id, symbol, direction, signal_identity)`, `abs(Δt_signal) <= 1s`, tie-break deterministic.
    - Ngưỡng: `Recall >= 95%`, `Precision >= 95%`, **và** `>= 95%` cặp ghép đạt dung sai giá `<= 1 tick` (trên dữ liệu tương đương) & `abs(ΔR) <= 0.05R`.

---

## 5. Tiêu chí cổng bắt buộc (Giữ nguyên 100%)

- **DEV (`2025` UTC, sau chi phí mô hình):** Baseline `N >= 150`; `PF >= 1.30`; `E > +0.15R`; `>= 3/4` quý UTC dương; `>= 12/18` ô lưới `E > 0`; cả `5` láng giềng trực giao `E > 0`. Trượt → dừng giả thuyết, không xem HOLDOUT.
- **HOLDOUT (`01/01–27/11/2026` UTC, baseline 1 lần, real ticks, sau chi phí thật):** `N >= 150` (`< 150` = trượt); `PF >= 1.30`; `E > +0.15R`; `>= 6/11` tháng UTC dương; bỏ tháng tốt nhất vẫn `E > 0`. Trượt → dừng.
- **FORWARD (`>= 8 tuần` Paper Demo):** `E >= 50%` `E` HOLDOUT; không sự cố vận hành chưa xử lý.

---

## 6. Bộ Synthetic Test Specification (40 ca chuẩn hóa — CHƯA THỰC THI)

*Ghi chú: Toàn bộ các ca dưới đây dùng dữ liệu tổng hợp; **CHƯA ĐƯỢC THỰC THI** trong nhiệm vụ tài liệu `R1-PREREG-LOCK-001`.*

| Test ID | Quy tắc kiểm thử | Kịch bản synthetic | Kết quả kỳ vọng (Expected — duy nhất) |
|---|---|---|---|
| `R1-T01` | DST London (`R1-AMB-002`) | Ngày trước và sau chuyển DST UK tại `08:00 Europe/London`. | `LO_utc` chuyển đúng từ `07:00Z` sang `08:00Z`; Asia Range `[00:00Z, LO_utc)` đổi từ 7h sang 8h. |
| `R1-T02` | DST New York (`R1-AMB-002`) | Ngày giữa giai đoạn US đã DST còn UK chưa DST. | `LO = 08:00Z` (UK chưa DST) trong khi ngày NY đóng lúc `21:00Z` (US đã DST). |
| `R1-T03` | Server Offset (`R1-AMB-002`) | Cùng instant UTC với server offset đổi `+2` → `+3`, và dữ liệu epoch UTC sẵn. | Không đổi offset 2 lần; timestamp UTC khớp nhau; thiếu mapping trả `DATA_INVALID`. |
| `R1-T04` | Closed Bar (`R1-AMB-003`) | Nến M15 `10:00–10:15Z` đang mở tại `10:10Z`; H2 `06:45Z`, `07:00Z`, `16:45Z`, `17:00Z`. | Bar `10:00Z` bị từ chối tại `10:10Z`. H2 chỉ dùng 40 nến `07:00Z..16:45Z` (entry cuối `17:00Z`). |
| `R1-T05` | Asia Range M5 (`R1-AMB-003`) | Nến `23:55Z` hôm trước, `00:00Z..LO_utc`, nến tại `LO_utc`, và ngày thiếu 1 bar M5 outage. | Chỉ nến `[00:00Z, LO_utc)` vào range; ngày thiếu bar outage bị bỏ (`ASIA_RANGE_INCOMPLETE`). |
| `R1-T06` | H1 ATR D1 Filter (`R1-AMB-018`) | Tỷ lệ `Asia_Range / ATR_prev` = `0.49`, `0.50`, `2.00`, `2.01`. | `0.49` và `2.01` bị loại; `0.50` và `2.00` hợp lệ. |
| `R1-T07` | H1 OCO Buffer (`3.1.1`) | `Asia_High=2650.00`, `Asia_Low=2640.00` (`Range=10.00`). | `BuyStop=2650.50`, `SellStop=2639.50`, `SL_midpoint=2645.00`. |
| `R1-T08` | H1 Expiry (`R1-AMB-008`) | `LO=07:00Z, W=3h`; quote vượt BuyStop lúc `09:59:59Z` vs `10:00:00Z`. | `09:59:59Z` khớp lệnh; `10:00:00Z` hết hạn (`EXPIRED`). |
| `R1-T09` | H1 Gap tại LO (`R1-AMB-007`) | Tại `LO_utc`, `Ask` mở cửa = `2651.20 > BuyStop (2650.50)`. | Khớp market tức thời tại `2651.20`, hủy SellStop; ghi nhận vượt risk budget nếu rủi ro thực > `0.5%`. |
| `R1-T10` | Gap Entry vs Open-Position Gap (`R1-AMB-007`) | **Long hợp lệ:** `Entry_Ask > SL`; **Short hợp lệ:** `Entry_Bid < SL`; kiểm tra broker `stops_level`. Kiểm 5 ca cho cả Long & Short: (1) entry nằm phía hợp lệ của SL (`> stops_level`), (2) entry `== SL` (`Entry_Ask <= SL` hoặc `Entry_Bid >= SL`), (3) entry xuyên SL, (4) `Entry_Ask > SL` (Long) / `Entry_Bid < SL` (Short) nhưng executable exit quote (`Bid` cho Long, `Ask` cho Short) đã chạm/xuyên SL do spread, (5) vị thế đã mở trước khi xảy ra gap xuyên SL. | Ca (1) mở vị thế bình thường. Các ca (2), (3), (4) **không mở vị thế**, ghi `ENTRY_INVALIDATED_BY_GAP` (không tạo vị thế hay lỗ giả). Ca (5) vị thế đã thực sự mở trước gap → ghi nhận lỗ gap thực tế tại quote thực thi đầu tiên; phân biệt rõ entry invalidation với gap loss của vị thế đã mở. |
| `R1-T11` | H1 OCO Dual Trigger (`R1-AMB-008`, `R1-AMB-009`) | Nến M1 chứa cả `BuyStop` và `SellStop`. | Đánh giá event-state machine trên `O→H→L→C`, `O→L→H→C` và trình tự khả thi; chọn net R thấp nhất, hủy cặp OCO, ghi `M1_OCO_DUAL_TRIGGER`. |
| `R1-T12` | M1 Canonical SL/TP (`R1-AMB-009`) | Nến M1: `O=102, H=103, L=97, C=102`, `BuyStop=101, SL=98, TP=102.5`. | `O→L→H→C` chạm SL trước TP; chọn kết quả SL (`net R` thấp hơn) và ghi `M1_PATH_AMBIGUOUS`. |
| `R1-T12B` | M1 Hidden Reversal `entry → SL` (`R1-AMB-009`) | Giả định spread = 0 trong fixture: `O=99, H=103, L=97, C=102`, `BuyStop=101, SL=98, TP=102.5`. Cả `O→H→L→C` và `O→L→H→C` đều cho TP trước SL, nhưng tồn tại đường đi hoàn chỉnh tương thích OHLC: `99 → 101 (entry) → 98 (SL) → 97 → 103 → 102`. | State machine phát hiện trình tự `entry → SL` khả thi trong biên OHLC đầy đủ (`99 → 101 → 98 → 97 → 103 → 102`), **không** mặc định vị thế thắng TP, chọn kết quả bất lợi nhất (`SL`) và ghi `M1_PATH_AMBIGUOUS`. |
| `R1-T13` | Time Exit & Early Close (`R1-AMB-003`) | **Ca A:** ngày thường tới `20:00:00Z`. **Ca B:** ngày lễ đóng sớm đã biết trước lúc `18:00:00Z`. | **Ca A:** đóng tại quote đầu tiên `>= 20:00:00Z`. **Ca B:** đóng tại quote đầu tiên trong `[17:59:00Z, 18:00:00Z)`. |
| `R1-T14` | H1 `SL=opposite_edge` (`R1-AMB-018`) | Ô `H1-G11` (`2R, opposite_edge, 3h`), `Asia=[2640, 2650]`. | Long BuyStop `2650.50` đặt `SL=2640.00` (không phải `2639.50`), `Planned_Risk_Dist=10.50`, `TP=2671.50`. |
| `R1-T15` | ATR Wilder Warm-up (`R1-AMB-004`) | 14 TR đầu = `10.0`, TR thứ 15 = `24.0`; thiếu warm-up `< 100` D1 hoặc `< 200` M15. | `ATR_14=10.0`, `ATR_15=11.0`; thiếu warm-up không chứng nhận run đủ dữ liệu. |
| `R1-T16` | H2 `ATR[i]` Reference (`R1-AMB-004`) | Bar M15 `i` vừa đóng tạo sweep với `ATR[i]=5.0` (khác `ATR[i-1]=4.0`). | Dùng cố định `ATR[i]=5.0` cho cả độ xuyên `delta * ATR[i]` và SL buffer `0.1 * ATR[i]`. |
| `R1-T17` | H2 PDH/PDL NY Close (`R1-AMB-004`) | Phiên Chủ nhật mở cửa + đỉnh mới trong ngày trước `17:00 NY`. | Phiên Chủ nhật gộp vào ngày giao dịch tương ứng (không tạo D1 stub); `PDH` giữ nguyên của ngày hoàn chỉnh trước. |
| `R1-T18` | H2 Reclaim Baseline (`R1-AMB-010`) | `PDH=2650, PDL=2630, ATR=10, delta=0.1` (`2651.0`). Ca A: `H=2651.0, C=2649`; Ca B: `H=2651.1, C=2650.0`; Ca C: `H=2651.1, C=2629.5`. | Ca A (`=`) trượt; Ca B (`C=PDH`) trượt; **Ca C (`C < PDH` dù `< PDL`) HỢP LỆ Short** đúng công thức nguồn (không áp full-range filter). |
| `R1-T19` | H2 SL Buffer Invariant (`3.2.1`) | Ô `H2-G07` (`delta=0.05`) và `H2-G11` (`delta=0.20`), `H_sweep=2652, ATR=10`. | `SL_Short` luôn = `2652 + 0.1 * 10 = 2653.0` ở cả hai ô. |
| `R1-T20` | H2 Asia Range Activation (`R1-AMB-010`) | Ngày mùa đông (`LO=08:00Z`), nến M15 `07:30–07:45Z` quét `Asia_High` tạm thời ở `H2-G10`. | Bị từ chối mức Á vì `open_utc < LO_utc`; chỉ xét `PDH/PDL` trước `08:00Z`. |
| `R1-T21` | H2 Multi-Level & Quota (`R1-AMB-010`) | 1 nến M15 quét cả `Asia_High=2648` và `PDH=2650`; giả sử `PDH` đã hết quota 1/ngày. | Chọn mức ngoài cùng `PDH`; vì `PDH` hết quota nên **bỏ tín hiệu**, không chuyển xuống `Asia_High`. |
| `R1-T22` | H2 Opposite Sweeps (`R1-AMB-010`) | 1 nến M15 thỏa đồng thời Long PDL và Short PDH. | Bỏ toàn bộ nến đó. |
| `R1-T23` | H2 Sequential Cap (`R1-AMB-011`) | Lệnh 1 Short PDH đang mở khi Long PDL kích hoạt; sau khi lệnh 1 đóng, tín hiệu thứ 2 rồi thứ 3 xuất hiện. | Tín hiệu khi đang có lệnh mở bị bỏ (không xếp hàng/replay); tối đa `1/mức/ngày` và `2/ngày` (reset UTC). |
| `R1-T24` | Bid/Ask & M1 Spread (`R1-AMB-005`) | M1 Bid `O=2640.00`, `median_spread_2026[10] = 0.32`, nhân `1.25 = 0.40`. | `Ask = 2640.40`; Long entry khớp `2640.40`, Long SL/TP kiểm trên `Bid`. |
| `R1-T25` | Missing Hour Spread (`R1-AMB-005`) | Giờ UTC cần thực thi chỉ có `29` mẫu quote trong bảng 2026. | Trả `SPREAD_DATA_INSUFFICIENT`; không dùng trung vị cả ngày, không nội suy. |
| `R1-T26` | Slippage M1 Fallback (`R1-AMB-006`) | Vị thế M1 thoát TP Limit vs thoát SL Stop; vị thế Real Ticks. | M1 TP chịu `0.02R`, M1 SL/Time Exit chịu `0.04R` (tách thành `Slippage_USD`, không dịch giá); Real Ticks chịu `0R` slippage M1. |
| `R1-T27` | Sizing & Rounding (`R1-AMB-007`) | `equity=2500`, `budget=12.50`, `vol_min=0.01`, `vol_step=0.01`; ca `lot_raw=0.008` và `0.037`. | `0.008 < vol_min` bị bỏ (không ép lên `0.01`); `0.037` làm tròn xuống `0.03`. |
| `R1-T28` | H1 Grid News `[LO, LO+W]` (`R1-AMB-015`) | Tin đỏ `USD` tại `LO + 2h30m` trên `2h`, `3h`, `4h`. | `2h` giao dịch bình thường; `3h` và `4h` bỏ ngày đó. |
| `R1-T29` | H2 News & Missing Cal (`R1-AMB-012`) | Tin đỏ `USD` lúc `13:30:00Z`; kiểm `13:00:00Z`, `14:00:00Z`, `14:00:01Z`; ngày thiếu lịch. | `[13:00:00Z, 14:00:00Z]` bị chặn; `14:00:01Z` hợp lệ; thiếu lịch trả `BLOCKED_DATA_AUTHORITY`. |
| `R1-T30` | End-of-Window UTC (`R1-AMB-013`) | **Ca A:** `2025-12-31` thoát `20:00Z` bình thường trước `2026-01-01T00:00:00Z`. **Ca B:** còn vị thế mở tại `end_utc` do thiếu quote `20:00Z`. | **Ca A:** hợp lệ. **Ca B:** không force-close hồi tố, trả `INVALID_FOR_GATE`. |
| `R1-T31` | UTC Cohort (`R1-AMB-016`) | Signal đóng `2025-03-31T16:45Z` (tức `23:45 ICT`) và signal `2025-03-31T17:00Z` (`00:00 ICT` 01/04), đều thoát `20:00Z`. | Cả hai thuộc tháng `03/2025` (`Q1`) theo **UTC**; hiển thị ICT không đổi cohort. |
| `R1-T32` | Best-Month Removal & Tie (`R1-AMB-016`) | Tháng 03 và tháng 08 cùng tổng `+3.2R`, tháng 08 có `Net_USD` cao hơn. | Chọn tháng 08 (tie-break `Net_USD` cao hơn), loại toàn bộ cohort tháng 08 và tính lại `E` trên cùng run. |
| `R1-T33` | `R=NA` & Metrics (`R1-AMB-014`) | Tập 150 lệnh có 1 lệnh thiếu SL (`R=NA`); tập chuẩn `(+2R, -1R, 0R)` với `Initial_Risk_USD=10`. | Run có `R=NA` trả `INVALID_FOR_GATE`. Tập chuẩn tính `E=+1/3R`, `Winrate=1/3` kèm Wilson 95% CI, `PF=2.0`, DD tính từ mốc đầu. |
| `R1-T34` | Zero-Trade vs Gap (`R1-AMB-014`) | Ô lưới hợp lệ 0 lệnh vs ô lưới 0 lỗ có lãi vs ô thiếu dữ liệu. | 0 lệnh: `E/PF` không xác định, không tính dương. 0 lỗ có lãi: `PF=+Infinity`. Thiếu data: `INVALID_FOR_GATE`. |
| `R1-T35` | Parity Denominators (`R1-AMB-017`) | Python `20` vị thế, EA `20` vị thế trên `01–03/2025 UTC`: `19` cặp ghép `<= 1s` (`1` Python unmatched, `1` EA unmatched); trong `19` cặp ghép có `18` cặp đạt `<= 1 tick` & `<= 0.05R`, `1` cặp lệch `0.08R`. | `Recall = 19/20 = 95.0%`, `Precision = 19/20 = 95.0%`; tỷ lệ đạt chất lượng khớp = `18/19 = 94.74% < 95%` → **CHƯA ĐẠT** điều kiện sẵn sàng kỹ thuật trước HOLDOUT. |
| `R1-T36` | Gate Boundary Checks (`5`) | Kiểm tra `N=149 vs 150`, `PF=1.299 vs 1.300`, `E=+0.150R vs +0.151R`, láng giềng `E=0.000R vs +0.001R`. | Đúng dấu `>=` cho `N`, `PF`; `>` cho `E` và 5 láng giềng (`E=0` trượt). |
| `R1-T37` | Look-Ahead Detection (`R1-AMB-003`, `R1-AMB-004`) | Thay đổi giá High/Low của nến tương lai `i+1` (sau `t_decision`) trong dữ liệu tổng hợp. | Tín hiệu, `ATR[i]`, `PDH/PDL` và `Asia_Range` tại nến `i` không thay đổi từng bit; bất kỳ sai khác nào chứng tỏ lỗi look-ahead. |
| `R1-T38` | Spread Reconciliation & No Double Spread (`R1-AMB-005`) | Fixture gồm 2 trường hợp có cùng entry/exit quotes, volume, commission và contract specification: (A) Real Bid/Ask với `spread = 0.30`; (B) Modeled Bid/Ask (`Ask = Bid + 0.30`). Kiểm tra PnL trước modeled slippage và modeled slippage tách riêng. | PnL trước modeled slippage của (A) và (B) **bằng nhau chính xác**; spread `0.30` chỉ phản ánh đúng 1 lần qua giá khớp (`Ask`/`Bid`), không trừ spread lần thứ hai vào `Net_USD`; modeled slippage (`0.02R`) chỉ áp riêng ở (B) và bằng `0` ở (A). |
| `R1-T39` | No Double Slippage (`R1-AMB-006`) | Lệnh M1 fallback vào Market bị trừ `Slippage_USD = 0.02 * Initial_Risk_USD`. | Giá `Entry_fill` giữ nguyên ở quote thực thi (không dịch giá thêm `0.02R`), `Initial_Risk_USD` không bị biến dạng và không trừ `0.02R` hai lần. |
