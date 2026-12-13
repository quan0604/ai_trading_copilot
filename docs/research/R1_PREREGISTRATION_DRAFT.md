# R1-PREREG-001-R1 — Đặc tả định lượng H1/H2 (Sẵn sàng chờ Decision Owner duyệt)

**Trạng thái:** `PREREG_READY_FOR_DO_DECISION` *(Chưa phải `PREREG_LOCKED`)*  
**Ngày cập nhật:** 2026-12-13 (Asia/Ho_Chi_Minh)  
**Người soạn:** Quant Research Agent (nhiệm vụ `R1-PREREG-001-R1`)  
**Người duyệt cuối:** Tech Lead & Decision Owner (DO)  
**Giới hạn thực thi:** Chưa khóa đặc tả; chưa mở DEV/HOLDOUT/FORWARD; chưa đọc dữ liệu giá để đánh giá hiệu suất; không sửa source sản phẩm.

---

## 1. Xác minh nguồn thẩm quyền và đối chiếu (Authority Mapping)

### 1.1. Nguồn thẩm quyền đã xác minh

| Tài liệu | Đường dẫn / Ref | SHA-256 / Trạng thái | Vai trò |
|---|---|---|---|
| Chương trình nguồn R1 | `docs/research/authority/R1_SOURCE_PROGRAM_2026-12-03.md` | `1f2a2abf4f4c730e8ef245e66f72d3d08997588d5d9547cb5650b5bf61757906` (**ĐÃ XÁC MINH KHỚP**) | Nguồn thẩm quyền nguyên văn mục 3.1–3.6 (H1/H2 baseline, lưới 18 ô, chi phí, cổng) và mục 2 (Luồng A). |
| Chỉ thị DO `R1-DO-001` | `docs/DECISIONS.md#r1-do-001--checkpoint-a-build-001-và-r1-prereg-001` | Đã ghi nhận | Khóa phương pháp: không xếp hạng grid, 5 láng giềng trực giao > 0, bỏ tháng tốt nhất theo tổng net R cùng run, parity 1-1 ≥ 95%, M1 bảo thủ, ghi nhận dữ liệu 2026 đã dùng ở EMA 9/20. |
| Quyết định `R1-DEC-001` | `docs/DECISIONS.md#r1-dec-001--đóng-ema-920-và-mở-hai-luồng-theo-ủy-quyền-của-po` | Đã ghi nhận | Đề xuất ban đầu trước khi khôi phục nguồn; các điểm xung đột với `R1-DO-001` hoặc `R1_SOURCE_PROGRAM` được thay bằng nguồn thẩm quyền. |
| Hậu kiểm GĐ1 | `docs/gates/GD1_POSTMORTEM.md` | `132e9b6` (đã commit) | Xác nhận dữ liệu 2026 (`01–10/2026` và `11/2026`) đã được quan sát trong nghiên cứu EMA 9/20; cung cấp nguồn tính trung vị spread theo giờ 2026. |

### 1.2. Authority Mapping — Đối chiếu bản nháp cũ (`2026-12-11`) với tài liệu nguồn (`2026-12-03`)

| Hạng mục | Bản nháp cũ (trước khôi phục nguồn) | Tài liệu nguồn mục 3.1–3.6 | Xử lý trong bản cập nhật |
|---|---|---|---|
| **H1: Giờ bắt đầu phiên Á** | Đề xuất `00:00 Europe/London` | `00:00 UTC` đến trước LO (`M5`) | **Khôi phục theo nguồn:** `[00:00 UTC, LO)` (`00:00 UTC` cố định, không theo London DST ở đầu phiên). |
| **H1: Khung nến phiên Á** | Chưa rõ khung nến | `M5` | **Khôi phục theo nguồn:** `M5`. |
| **H1: Lọc biên độ theo ATR D1** | Thiếu hoàn toàn | Bỏ ngày có biên độ Á `< 0.5×` hoặc `> 2.0× ATR(D1,14)` ngày trước | **Bổ sung theo nguồn:** thêm lọc `0.5×–2.0× ATR(D1,14)`. |
| **H1: Mức đặt lệnh chờ OCO** | Đề xuất đặt ngay tại `High / Low` | `Buy stop = High Á + 0.05×range`; `Sell stop = Low Á − 0.05×range` | **Khôi phục theo nguồn:** cộng/trừ `0.05 × biên độ Á`. |
| **H1: Lọc tin đỏ** | Chưa có | Bỏ ngày có tin đỏ trong `[LO, LO+3h]` (baseline) | **Bổ sung theo nguồn;** biến thể 2h/4h đưa vào Decision Packet (`R1-AMB-015`). |
| **H1: Thoát thời gian** | Thiếu | Đóng mọi vị thế lúc `20:00 UTC` | **Bổ sung theo nguồn:** `20:00 UTC`. |
| **H1: Baseline** | Đề xuất `(2R, giữa, 3h)` | `TP = 2.0R`, `SL = điểm giữa`, `cửa sổ = 3h` | **Xác nhận khớp 100% (`H1-G08`).** |
| **H2: Mức PDH/PDL** | Ngày broker đã đóng gần nhất | PDH/PDL theo ngày giao dịch kết thúc lúc `17:00 New York` | **Khôi phục theo nguồn:** `17:00 America/New_York`. |
| **H2: Khung & cửa sổ tín hiệu** | Chưa rõ | Nến `M15` đã đóng, trong `07:00–17:00 UTC` | **Khôi phục theo nguồn:** `M15`, `07:00–17:00 UTC`. |
| **H2: Công thức Sweep** | `>= δ×ATR`, chưa rõ `>` hay `>=` | Short: `High > PDH + 0.1×ATR(M15,14)` & `Close < PDH`; Long đối xứng | **Khôi phục theo nguồn:** bất đẳng thức chặt `>`, `<`; tham số `ATR(M15,14)`. |
| **H2: Giá vào lệnh** | Sớm nhất sau close | Market tại giá mở nến `M15` kế tiếp | **Khôi phục theo nguồn:** Open của nến `M15` kế tiếp. |
| **H2: SL** | Cực trị sweep (thiếu buffer) | Đỉnh/đáy nến sweep `± 0.1×ATR(M15,14)` | **Khôi phục theo nguồn;** giữ cố định `0.1×ATR(M15,14)` trên toàn lưới (không gắn với biến `δ`). |
| **H2: Thoát thời gian** | Thiếu | Đóng lúc `20:00 UTC` | **Bổ sung theo nguồn:** `20:00 UTC`. |
| **H2: Giới hạn vị thế & tin** | Đề xuất 1 vị thế/ngày, chưa có tin | Tối đa `1 vị thế/mức/ngày`, tổng `2 vị thế/ngày`; bỏ khung `±30 phút` quanh tin đỏ | **Khôi phục theo nguồn;** rule overlap 2 vị thế đưa vào Decision Packet (`R1-AMB-008`). |
| **H2: Baseline** | Đề xuất `(2R, 0.1×ATR, PDH/PDL)` | `TP = 2.0R`, `độ xuyên = 0.1×ATR`, `PDH/PDL` | **Xác nhận khớp 100% (`H2-G09`).** |
| **Vốn & rủi ro** | Chờ xác minh | `0.5% equity/vị thế`, vốn `2,500 USD` | **Xác nhận theo nguồn.** |
| **Chi phí DEV M1 fallback** | Cần đối chiếu | `trung vị spread 2026 theo giờ × 1.25` + `0.02R` mỗi lần khớp stop/market | **Xác nhận theo nguồn.** |

---

## 2. Phân tách quy tắc đã khóa thẩm quyền và đề xuất chờ DO duyệt

### 2.1. Quy tắc đã có thẩm quyền (`R1_SOURCE_PROGRAM` + `R1-DO-001`)

1. **Kỷ luật chương trình:** Chỉ kiểm định đúng hai giả thuyết **H1** và **H2**. Nếu cả hai trượt cổng, đóng hẳn nghiên cứu chiến lược tự động; không thêm H3. Luồng A Copilot tiếp tục độc lập.
2. **Baseline và lưới:** Mỗi giả thuyết giữ đúng **1 baseline cố định** và **18 tổ hợp lưới** để kiểm độ bền (cao nguyên), tuyệt đối không xếp hạng lưới để chọn baseline mới. HOLDOUT chạy duy nhất **baseline** một lần cho giả thuyết qua DEV.
3. **Năm láng giềng trực giao:** Mỗi baseline có đúng **5 láng giềng trực giao** (đổi đúng 1 trục tham số sang mức liền kề). Cả 5 ô đều phải có `E > 0R` sau chi phí.
4. **Quy tắc bỏ tháng tốt nhất (HOLDOUT):** Chọn tháng có **tổng net R** cao nhất; loại toàn bộ nhóm vị thế thuộc tháng đó khỏi kết quả cùng lượt mô phỏng và tính lại `E` trên các vị thế còn lại (không chạy lại backtest).
5. **M1 fallback & bảo thủ:** Nếu dùng M1 thay tick thật ở DEV, các trường hợp cùng nến M1 có thứ tự giá mơ hồ phải được nhận diện, ghi log và mô phỏng bảo thủ (không chọn đường đi có lợi).
6. **Parity Python–EA:** Ghép một-một, `Recall ≥ 95%` và `Precision ≥ 95%` trên 3 tháng DEV trước khi mở HOLDOUT.
7. **Tính toàn vẹn dữ liệu 2026:** Ghi nhận dữ liệu giá XAUUSD năm 2026 (`01–11/2026`) đã từng được quan sát trong GĐ1 (EMA 9/20); không tuyên bố HOLDOUT hoàn toàn chưa từng được nhìn thấy ở cấp chương trình.
8. **Tiêu chí cổng & chi phí:** Giữ nguyên toàn bộ ngưỡng DEV, HOLDOUT, FORWARD, vốn `2,500 USD`, rủi ro `0.5% equity`.

### 2.2. Các điểm vận hành cần Decision Owner chốt trước khi khóa (`R1-AMB-001` .. `R1-AMB-018`)

Toàn bộ các điểm chưa được quy định tới mức lệnh lập trình trong tài liệu nguồn (timezone cửa sổ lịch, ATR D1 boundary & bar tham chiếu ATR M15, hạch toán slippage 0.02R, thiếu giờ spread, gap beyond SL, H2 reclaim full-range, H2 overlap, nguồn lịch tin đỏ, force-close tại `end_utc`, cohort tháng/quý, `R=NA`, dung sai parity, news window của H1 grid 2h/4h, v.v.) được tổng hợp thành phương án đề xuất cụ thể tại mục 4 bên dưới và trình duyệt đầy đủ trong [Decision Packet](R1_PREREG_DECISION_PACKET.md).

---

## 3. Baseline và Grid Manifest của H1 và H2

### 3.1. Giả thuyết H1 — Asian Range London Breakout

#### 3.1.1. Luật giao dịch Baseline (`H1-G08`)

- **Tài sản:** `XAUUSD` (hoặc symbol XAUUSD chuẩn của broker trong manifest).
- **Mốc London Open (`LO`):** `08:00:00` giờ `Europe/London` theo lịch IANA thực tế từng ngày (`07:00:00 UTC` khi BST, `08:00:00 UTC` khi GMT).
- **Biên độ phiên Á (`Asia_High`, `Asia_Low`, `Asia_Range`):**
  - Lấy từ tất cả các nến `M5` đã đóng hoàn toàn trong `[00:00:00 UTC, LO_utc)` (tức `open_utc >= 00:00:00 UTC` và `close_utc <= LO_utc`).
  - `Asia_High = max(High_M5)`, `Asia_Low = min(Low_M5)`, `Asia_Range = Asia_High - Asia_Low`.
  - Đóng băng tại `LO_utc`. Nếu thiếu bar bất kỳ trong phiên ngoài lịch nghỉ công bố → bỏ ngày (`DATA_GAP` / `ASIA_RANGE_INCOMPLETE`), không tính range từ dữ liệu thiếu.
- **Lọc ngày (trước khi đặt lệnh tại `LO_utc`):**
  1. **Lọc biên độ:** Bỏ ngày nếu `Asia_Range < 0.5 * ATR(D1, 14)_{prev}` hoặc `Asia_Range > 2.0 * ATR(D1, 14)_{prev}`. Hợp lệ khi `0.5 * ATR_prev <= Asia_Range <= 2.0 * ATR_prev`.
  2. **Lọc tin đỏ:** Bỏ ngày nếu có bất kỳ sự kiện tin đỏ nào rơi vào `[LO_utc, LO_utc + 3h]` *(biến thể lưới 2h/4h xem `R1-AMB-015`)*.
  3. **Trạng thái vị thế:** Không đặt OCO nếu trước `LO_utc` đã có vị thế H1 còn mở (nhờ time exit `20:00 UTC`, mọi ngày thường bắt đầu ở trạng thái flat).
- **Đặt lệnh tại `LO_utc` (cặp pending stop OCO):**
  - `BuyStop_px = ceil_tick(Asia_High + 0.05 * Asia_Range)`
  - `SellStop_px = floor_tick(Asia_Low - 0.05 * Asia_Range)`
  - Nếu `BuyStop_px` hoặc `SellStop_px` đã bị quote đầu tiên tại `LO_utc` vượt qua → xử lý theo gap rule (`R1-AMB-004`).
- **Cửa sổ vào lệnh (Baseline):** `[LO_utc, LO_utc + 3h)`. Tại `t >= LO_utc + 3h`, mọi lệnh chờ chưa khớp bị hủy (`EXPIRED`).
- **Kích hoạt & OCO:** Khi một phía khớp (`Ask >= BuyStop_px` hoặc `Bid <= SellStop_px`), hủy ngay phía còn lại. Tối đa `1` vị thế/ngày; không tái vào lệnh nếu đã khớp hoặc đã hết cửa sổ.
- **SL (Baseline):** Điểm giữa biên độ Á: `SL_raw = (Asia_High + Asia_Low) / 2` (làm tròn bảo thủ ra xa entry: `floor_tick` cho Long, `ceil_tick` cho Short).
- **TP (Baseline):** `2.0R`, tính từ khoảng cách rủi ro kế hoạch (hoặc thực tế tại fill — xem `R1-AMB-011`):
  - Long: `TP_px = floor_tick(Entry_ref + 2.0 * R_dist)`
  - Short: `TP_px = ceil_tick(Entry_ref - 2.0 * R_dist)`
- **Thoát thời gian:** Đóng mọi vị thế đang mở tại `20:00:00 UTC` cùng ngày (`TIME_EXIT`).

#### 3.1.2. Bảng lưới độ bền H1 (18 tổ hợp)

Không gian tham số: `TP ∈ {1.5R, 2.0R, 3.0R} × SL ∈ {midpoint, opposite_edge} × window ∈ {2h, 3h, 4h}` (`3 × 2 × 3 = 18` ô).  
Khi `SL = opposite_edge`: Long SL tại `Asia_Low` (làm tròn xuống), Short SL tại `Asia_High` (làm tròn lên).

| Mã ô | TP | SL | Cửa sổ đặt lệnh | Vai trò / Láng giềng |
|---|---:|---|---:|---|
| `H1-G01` | 1.5R | `midpoint` | 2h | Lưới |
| `H1-G02` | 1.5R | `midpoint` | 3h | **Láng giềng TP− của H1-G08** |
| `H1-G03` | 1.5R | `midpoint` | 4h | Lưới |
| `H1-G04` | 1.5R | `opposite_edge` | 2h | Lưới |
| `H1-G05` | 1.5R | `opposite_edge` | 3h | Lưới |
| `H1-G06` | 1.5R | `opposite_edge` | 4h | Lưới |
| `H1-G07` | 2.0R | `midpoint` | 2h | **Láng giềng window− của H1-G08** |
| **`H1-G08`** | **2.0R** | **`midpoint`** | **3h** | **BASELINE H1 (khóa theo nguồn)** |
| `H1-G09` | 2.0R | `midpoint` | 4h | **Láng giềng window+ của H1-G08** |
| `H1-G10` | 2.0R | `opposite_edge` | 2h | Lưới |
| `H1-G11` | 2.0R | `opposite_edge` | 3h | **Láng giềng SL của H1-G08** |
| `H1-G12` | 2.0R | `opposite_edge` | 4h | Lưới |
| `H1-G13` | 3.0R | `midpoint` | 2h | Lưới |
| `H1-G14` | 3.0R | `midpoint` | 3h | **Láng giềng TP+ của H1-G08** |
| `H1-G15` | 3.0R | `midpoint` | 4h | Lưới |
| `H1-G16` | 3.0R | `opposite_edge` | 2h | Lưới |
| `H1-G17` | 3.0R | `opposite_edge` | 3h | Lưới |
| `H1-G18` | 3.0R | `opposite_edge` | 4h | Lưới |

**5 láng giềng trực giao của `H1-G08`:** `H1-G02`, `H1-G14`, `H1-G11`, `H1-G07`, `H1-G09`. (Lưu ý: trục SL chỉ có 2 mức nên chỉ có đúng 1 láng giềng SL là `H1-G11`).

---

### 3.2. Giả thuyết H2 — Previous Day Liquidity Sweep

#### 3.2.1. Luật giao dịch Baseline (`H2-G09`)

- **Tài sản:** `XAUUSD`.
- **Mức thanh khoản (`PDH`, `PDL` — Baseline):** High và Low của ngày giao dịch hoàn chỉnh gần nhất trước đó, trong đó ranh giới ngày kết thúc lúc `17:00:00 America/New_York` (tự động xử lý DST Mỹ theo IANA `America/New_York`).
  - Trong biến thể lưới `PDH/PDL + Asia Range`: bổ sung `Asia_High` và `Asia_Low` của phiên Á ngày hiện tại (tính theo định nghĩa `M5` `[00:00 UTC, LO_utc)` của H1); chỉ kích hoạt hai mức Á **sau khi `LO_utc` đã đóng băng biên Á** (tránh look-ahead trong khung `07:00–08:00 UTC` mùa đông).
- **Khung & cửa sổ tín hiệu:**
  - Nến `M15` đã đóng hoàn toàn (`close_utc` sau/bằng mốc mở cửa sổ, chi tiết `R1-AMB-003`) nằm trong **`07:00–17:00 UTC`**.
- **Lọc tin đỏ:** Không đánh giá/vào lệnh nếu tín hiệu rơi vào khung **`[t_red - 30 phút, t_red + 30 phút]`** quanh bất kỳ tin đỏ nào (`R1-AMB-009`).
- **Điều kiện Sweep (với độ xuyên baseline `δ = 0.1`):**
  - **Short tại mức đỉnh (`PDH`, hoặc `Asia_High` ở biến thể mở rộng):**
    - `High_M15 > Level_High + δ * ATR(M15, 14)` và `Close_M15 < Level_High` *(đề xuất siết thêm `Close_M15 > Pair_Low` tại `R1-AMB-007`)*.
  - **Long tại mức đáy (`PDL`, hoặc `Asia_Low` ở biến thể mở rộng):**
    - `Low_M15 < Level_Low - δ * ATR(M15, 14)` và `Close_M15 > Level_Low` *(đề xuất siết thêm `Close_M15 < Pair_High` tại `R1-AMB-007`)*.
- **Vào lệnh:** Lệnh Market ngay tại **giá mở nến `M15` kế tiếp** (`Ask` cho Long, `Bid` cho Short).
- **SL (cố định trên toàn bộ 18 ô lưới):**
  - Short: `SL_px = ceil_tick(High_sweep + 0.1 * ATR(M15, 14))`
  - Long: `SL_px = floor_tick(Low_sweep - 0.1 * ATR(M15, 14))`
  - **Bất biến bắt buộc:** Hệ số đệm SL luôn cố định **`0.1 × ATR(M15, 14)`** theo baseline; không thay đổi theo biến `δ ∈ {0.05, 0.1, 0.2}` của lưới.
- **TP (Baseline):** `2.0R`.
- **Thoát thời gian:** Đóng mọi vị thế đang mở lúc **`20:00:00 UTC`** cùng ngày (`TIME_EXIT`).
- **Giới hạn lệnh:**
  - Mỗi mức (`PDH`, `PDL`, hoặc `Asia_High`, `Asia_Low`) tối đa **`1` vị thế/ngày**.
  - Tổng toàn bộ H2 tối đa **`2` vị thế/ngày**.
  - Quy tắc vị thế mở chồng lấn (sequential vs concurrent) chờ DO chốt tại `R1-AMB-008`.

#### 3.2.2. Bảng lưới độ bền H2 (18 tổ hợp)

Không gian tham số: `TP ∈ {1.5R, 2.0R, 3.0R} × δ ∈ {0.05, 0.1, 0.2}×ATR × mức ∈ {PDH/PDL, PDH/PDL + Asia Range}` (`3 × 3 × 2 = 18` ô).  
SL buffer giữ nguyên `0.1 × ATR(M15, 14)` ở mọi ô.

| Mã ô | TP | Độ xuyên (`δ`) | Tập mức | SL buffer | Vai trò / Láng giềng |
|---|---:|---:|---|---:|---|
| `H2-G01` | 1.5R | 0.05 × ATR | `PDH/PDL` | 0.1 × ATR | Lưới |
| `H2-G02` | 1.5R | 0.05 × ATR | `PDH/PDL + Asia` | 0.1 × ATR | Lưới |
| `H2-G03` | 1.5R | 0.10 × ATR | `PDH/PDL` | 0.1 × ATR | **Láng giềng TP− của H2-G09** |
| `H2-G04` | 1.5R | 0.10 × ATR | `PDH/PDL + Asia` | 0.1 × ATR | Lưới |
| `H2-G05` | 1.5R | 0.20 × ATR | `PDH/PDL` | 0.1 × ATR | Lưới |
| `H2-G06` | 1.5R | 0.20 × ATR | `PDH/PDL + Asia` | 0.1 × ATR | Lưới |
| `H2-G07` | 2.0R | 0.05 × ATR | `PDH/PDL` | 0.1 × ATR | **Láng giềng δ− của H2-G09** |
| `H2-G08` | 2.0R | 0.05 × ATR | `PDH/PDL + Asia` | 0.1 × ATR | Lưới |
| **`H2-G09`** | **2.0R** | **0.10 × ATR** | **`PDH/PDL`** | **0.1 × ATR** | **BASELINE H2 (khóa theo nguồn)** |
| `H2-G10` | 2.0R | 0.10 × ATR | `PDH/PDL + Asia` | 0.1 × ATR | **Láng giềng mức của H2-G09** |
| `H2-G11` | 2.0R | 0.20 × ATR | `PDH/PDL` | 0.1 × ATR | **Láng giềng δ+ của H2-G09** |
| `H2-G12` | 2.0R | 0.20 × ATR | `PDH/PDL + Asia` | 0.1 × ATR | Lưới |
| `H2-G13` | 3.0R | 0.05 × ATR | `PDH/PDL` | 0.1 × ATR | Lưới |
| `H2-G14` | 3.0R | 0.05 × ATR | `PDH/PDL + Asia` | 0.1 × ATR | Lưới |
| `H2-G15` | 3.0R | 0.10 × ATR | `PDH/PDL` | 0.1 × ATR | **Láng giềng TP+ của H2-G09** |
| `H2-G16` | 3.0R | 0.10 × ATR | `PDH/PDL + Asia` | 0.1 × ATR | Lưới |
| `H2-G17` | 3.0R | 0.20 × ATR | `PDH/PDL` | 0.1 × ATR | Lưới |
| `H2-G18` | 3.0R | 0.20 × ATR | `PDH/PDL + Asia` | 0.1 × ATR | Lưới |

**5 láng giềng trực giao của `H2-G09`:** `H2-G03`, `H2-G15`, `H2-G07`, `H2-G11`, `H2-G10`. (Trục tập mức chỉ có 2 mức nên chỉ có đúng 1 láng giềng tập mức là `H2-G10`).

---

## 4. Đặc tả vận hành (15 quy tắc tất định)

Mọi quy tắc ghi nhãn **[Nguồn]** đã được xác nhận bởi tài liệu gốc/`R1-DO-001`. Các quy tắc ghi nhãn **[Đề xuất DO]** là phương án khuyến nghị tại [Decision Packet](R1_PREREG_DECISION_PACKET.md), chưa được tự ý chốt thành luật cuối cùng khi DO chưa duyệt.

| # | Chủ đề | Đặc tả tất định (Nguồn + Đề xuất cho DO duyệt) | Issue ID |
|---|---|---|---|
| **1** | **Timezone, DST, timestamp & ranh giới phiên** | **[Nguồn]** H1 LO = `08:00 Europe/London`; H1 Asia = `M5` `[00:00 UTC, LO)`; H1/H2 time exit = `20:00 UTC`; H2 signal window = `07:00–17:00 UTC`; H2 PDH/PDL day = kết thúc `17:00 America/New_York`.<br>**[Đề xuất DO]** (a) Lưu/tính toàn bộ bằng UTC và `tzdb` IANA chuẩn (`Europe/London`, `America/New_York`, `Asia/Ho_Chi_Minh`); đổi server timestamp về UTC qua bảng offset lịch sử khai báo trong manifest (không hard-code offset). (b) Cửa sổ lịch DEV/HOLDOUT quy về nửa mở `[start_utc, end_utc)` theo `Asia/Ho_Chi_Minh`. (c) Bar có `open_utc`, `close_utc = open_utc + tf_sec`; bar chỉ hợp lệ khi `close_utc <= t_decision`. (d) H2 `07:00–17:00 UTC` lấy các nến M15 có `open_utc >= 07:00 UTC` và `close_utc <= 17:00 UTC` (`07:00`..`16:45`, 40 nến/ngày). | `R1-AMB-001`, `R1-AMB-002`, `R1-AMB-003` |
| **2** | **ATR, warm-up & chống look-ahead** | **[Nguồn]** H1 dùng `ATR(D1, 14)` ngày trước; H2 dùng `ATR(M15, 14)`.<br>**[Đề xuất DO]** (a) Công thức thống nhất Wilder RMA trên bar đã đóng: `TR_t = max(H_t - L_t, |H_t - C_{t-1}|, |L_t - C_{t-1}|)`; `ATR_14 = SMA(TR_{1..14})`, sau đó `ATR_t = (ATR_{t-1}*13 + TR_t)/14`. (b) D1 của H1 dựng theo ngày NY close `17:00 America/New_York` (đồng nhất PDH/PDL). (c) H2 `ATR(M15, 14)` lấy tại chính bar tín hiệu `i` vừa đóng (`close_utc <= t_decision`, trước `open_utc(i+1)`). (d) Warm-up trước `start_utc`: ≥ 100 bar D1 và ≥ 200 bar M15 đóng; không tính lệnh warm-up, thiếu warm-up gắn cờ `WARMUP_INCOMPLETE`. | `R1-AMB-004` |
| **3** | **Bid/Ask, spread, commission & slippage** | **[Nguồn]** DEV: ưu tiên tick thật; fallback M1 dùng `trung vị spread 2026 theo giờ × 1.25` + `0.02R` mỗi lần khớp stop/market. HOLDOUT: MT5 real ticks AUTO, chi phí theo deal.<br>**[Đề xuất DO]** (a) Long entry/Short exit dùng `Ask`; Short entry/Long exit dùng `Bid`. Long SL/TP kiểm trên `Bid`; Short SL/TP kiểm trên `Ask`. (b) Khi M1 là Bid OHLC: `Ask = Bid + spread_model(hour_utc)`; không trừ spread 2 lần khi dùng real Bid/Ask. Nếu giờ UTC có `< 30` mẫu quote trong bộ 2026 → gắn cờ thiếu mẫu hoặc dùng fallback tiền định được DO duyệt. (c) `0.02R` áp cho **mỗi deal khớp stop hoặc market** (Entry stop/market, SL stop, Time Exit market; **0** cho Limit TP) bằng `0.02 * Initial_Planned_Risk_USD` (hoặc dịch giá khớp bất lợi `0.02 * |Entry - SL|`). (d) Cộng commission/swap/fee thực (hoặc theo manifest broker trong Python DEV). | `R1-AMB-005`, `R1-AMB-006` |
| **4** | **Gap fills, tick-size rounding & lot rounding** | **[Đề xuất DO]** (a) Stop/Market gặp gap khớp tại **quote thực thi đầu tiên** qua ngưỡng (không hồi tố về giá stop); nếu quote đầu tiên tại H1 LO đã vượt stop, khớp ngay tại quote đó. Limit TP khớp tại giá TP (hoặc quote tốt hơn trong Tester; giá TP trong M1). (b) Làm tròn level theo `tick_size` bảo thủ trước khi tính lot: BuyStop/Short-SL/Short-TP làm tròn lên (`ceil`), SellStop/Long-SL/Long-TP làm tròn xuống (`floor`). Nếu khoảng cách `<= 0` hoặc `< stops_level` → bỏ lệnh (`INVALID_STOPS_LEVEL`). (c) Vốn ban đầu `2,500 USD`, ngân sách rủi ro `0.5% * equity_hiện_hành` tại thời điểm đặt lệnh; lot làm tròn xuống `vol_step` (sao cho tổn thất kế hoạch `<= 0.5% equity`); nếu `< vol_min` → bỏ tín hiệu (`LOT_BELOW_MIN`). | `R1-AMB-007` |
| **5** | **Pending OCO & 2 phía cùng kích hoạt** | **[Nguồn]** H1 đặt cặp BuyStop/SellStop OCO tại `LO`, hủy khi một phía khớp hoặc hết cửa sổ.<br>**[Đề xuất DO]** (a) Kích hoạt khi `Ask >= BuyStop` hoặc `Bid <= SellStop`. Hết hạn tại `t >= LO + window`. (b) Nếu tick thật: phía chạm trước hủy ngay phía còn lại. (c) Nếu M1 fallback mà một nến M1 chạm được cả BuyStop và SellStop: chạy cả 2 đường `O→H→L→C` và `O→L→H→C`, mỗi đường chỉ kích hoạt phía chạm trước và hủy sibling, chọn đường có **net R thấp hơn** (bảo thủ) và gắn tag `M1_OCO_DUAL_TRIGGER`. | `R1-AMB-008` |
| **6** | **M1 cùng chạm SL/TP** | **[Nguồn `R1-DO-001`]** M1 mơ hồ phải được ghi nhận và mô phỏng bảo thủ.<br>**[Đề xuất DO]** Khi cùng một nến M1 (kể cả nến entry hoặc nến giữ lệnh sau đó) cho phép chạm cả SL và TP: dựng 2 đường `O→H→L→C` và `O→L→H→C` (theo đúng side Bid/Ask), chỉ xét extrema *sau* phân đoạn khớp lệnh trên từng đường, chọn đường có **net R nhỏ nhất** (ưu tiên SL trước TP) và gắn tag `M1_PATH_AMBIGUOUS`. | `R1-AMB-009` |
| **7** | **H2 sweep nhiều mức / tín hiệu đồng thời** | **[Đề xuất DO]** (a) Điều kiện "đóng lại trong biên": với `PDH/PDL`, Short yêu cầu `PDL < Close < PDH` và Long yêu cầu `PDL < Close < PDH`; với `Asia_High/Asia_Low`, tương ứng `Asia_Low < Close < Asia_High`. (b) Một nến M15 quét cùng lúc 2 mức cùng hướng (vd `PDH` và `Asia_High`): chọn 1 mức ngoài cùng (`max` cho Short, `min` cho Long; hòa ưu tiên `PDH/PDL`), mở tối đa `1` lệnh từ nến đó và tiêu tốn quota của mức được chọn. (c) Một nến M15 quét và reclaim cả 2 hướng ngược nhau trong cùng bar → bỏ bar đó (`H2_BOTH_SIDES_SWEEP`). | `R1-AMB-010` |
| **8** | **H2 overlapping positions & daily limits** | **[Nguồn]** Mỗi mức tối đa `1` vị thế/ngày; tổng H2 tối đa `2` vị thế/ngày.<br>**[Đề xuất DO]** Không cho phép giữ nhiều vị thế H2 mở chồng lấn cùng lúc (`max_concurrent_H2 = 1`, tuần tự: chỉ mở lệnh thứ 2 sau khi lệnh thứ 1 đã đóng, vẫn tuân thủ tối đa 1/mức và 2/ngày) để tránh nhân đôi rủi ro cùng chiều trên `PDH + Asia_High` và giữ tương thích Netting/Hedging. Tín hiệu bị lọc tin hoặc `LOT_BELOW_MIN` không tiêu tốn quota mức/ngày. *(Phương án thay thế: cho phép 2 vị thế mở song song khác mức trên tài khoản Hedging).* | `R1-AMB-011` |
| **9** | **News calendar, nguồn dữ liệu & dữ liệu thiếu** | **[Nguồn]** H1 bỏ ngày có tin đỏ trong `[LO, LO+3h]`; H2 bỏ khung `±30 phút` quanh tin đỏ; không phát sinh chi phí dữ liệu trả phí nếu PO chưa duyệt.<br>**[Đề xuất DO]** (a) Dùng lịch kinh tế miễn phí đã đóng băng & băm SHA-256 (vd xuất từ MQL5 Economic Calendar hoặc archive ForexFactory), lọc **High-Impact ("Red") của tiền tệ `USD`** có timestamp UTC cố định. (b) H2 chặn đánh giá/vào lệnh nếu `t_signal_close` hoặc `t_entry` nằm trong `[t_event - 30m, t_event + 30m]`; vị thế đã mở trước đó không bị đóng ép khi vào giờ tin. (c) **Fail-closed:** thiếu file lịch hoặc thiếu phủ lịch ở bất kỳ ngày giao dịch nào → đánh dấu `CALENDAR_MISSING` / `INVALID_FOR_GATE`, tuyệt đối không mặc định là "không có tin". | `R1-AMB-012` |
| **10** | **Vị thế còn mở tại ranh giới dữ liệu (`start_utc`/`end_utc`)** | **[Nguồn]** Thời gian thoát lệnh trong ngày là `20:00 UTC`.<br>**[Đề xuất DO]** Nếu dùng cửa sổ theo `Asia/Ho_Chi_Minh` (`00:00 ICT = 17:00 UTC`), các vị thế mở vào ngày cuối kỳ (`2025-12-31` ở DEV, `2026-11-27` ở HOLDOUT) chưa tới `20:00 UTC` sẽ còn mở tại `end_utc = 17:00 UTC`. Đề xuất: (a) Khởi đầu kỳ ở trạng thái flat (`equity = 2,500`, không mang lệnh từ warm-up). (b) Không nhận tín hiệu/fill ở `t >= end_utc`. (c) Vị thế đã mở trước `end_utc` còn mở tại `end_utc` được đóng bắt buộc tại quote thực thi cuối cùng `< end_utc` (`END_OF_WINDOW`); nếu thiếu quote → `INVALID_FOR_GATE`. *(Phương án thay thế: gia hạn tail tới `20:00 UTC` ngày cuối hoặc cắt cửa sổ theo ngày `00:00 UTC`).* | `R1-AMB-013` |
| **11** | **Initial risk denominator & realized R** | **[Đề xuất DO]** (a) `Net_USD = Gross_Profit + Commission + Swap + Fee - Slippage_Model_USD` (không trừ spread 2 lần khi fill dùng Bid/Ask). (b) `Actual_Risk_USD = |Entry_fill - SL_initial| * vol_filled * tick_value / tick_size` (quy đổi sang USD), trừ trường hợp gap mở vượt qua `SL_initial` thì dùng `Planned_Risk_USD` làm mẫu số để tránh méo dấu hoặc chia 0. (c) `R_realized = Net_USD / Risk_Denominator_USD`. (d) `PF = Sum(Net_USD > 0) / |Sum(Net_USD < 0)|`; `E = Mean(R_realized)`; `Winrate = Count(R_realized > 0) / N`; `Max_DD_R` tính trên chuỗi `cum_R` theo thứ tự `exit_utc` (gộp các lệnh cùng `exit_utc` trước khi cập nhật peak/trough). | `R1-AMB-014` |
| **12** | **Quy tắc xử lý `R=NA`** | **[Đề xuất DO]** Nếu có bất kỳ vị thế thuộc phạm vi chấm nào thiếu SL ban đầu, thiếu spec hoặc `risk <= 0` dẫn tới `R = NA`, đánh dấu toàn bộ run đó là **`INVALID_FOR_GATE`** (fail-closed; không âm thầm loại bỏ để giữ `N >= 150` hay làm sai lệch `E`), đồng thời in riêng `N_total` và `N_R_valid`. | `R1-AMB-014` |
| **13** | **Phân bổ PnL theo tháng/quý** | **[Nguồn `R1-DO-001`]** Tháng tốt nhất ở HOLDOUT là tháng có tổng `net R` cao nhất; bỏ toàn bộ nhóm vị thế của tháng đó và tính lại `E` trên cùng lượt chạy.<br>**[Đề xuất DO]** (a) Gán mỗi vị thế vào **tháng/quý lịch theo `signal_utc` đổi sang `Asia/Ho_Chi_Minh`** (lệnh mở trước `17:00 UTC` ngày cuối tháng nhưng thoát `20:00 UTC` / `03:00 ICT` hôm sau vẫn thuộc tháng phát tín hiệu). (b) Tháng/quý dương khi `Sum(Net_R) > 0`; tháng/quý rỗng (`0` lệnh) là không dương. (c) Nếu 2 tháng hòa điểm `Sum(Net_R)` cao nhất: chọn tháng có `Sum(Net_USD)` cao hơn, nếu vẫn hòa chọn tháng sớm hơn. | `R1-AMB-001`, `R1-AMB-016` |
| **14** | **Python–EA parity matching & dung sai** | **[Nguồn `R1-DO-001`]** Ghép 1–1; `Recall >= 95%` và `Precision >= 95%` trên 3 tháng DEV.<br>**[Đề xuất DO]** (a) Khóa trước 3 tháng DEV liên tiếp có độ phủ cao nhất (`>= 95%`) trước khi xem PnL — mặc định **`2025-01`, `2025-02`, `2025-03`**. (b) Ghép 1–1 theo `(hypothesis_id, symbol, direction)` và tối thiểu hóa sai số `|signal_utc_py - signal_utc_ea|` trong ngưỡng **`±1 giây`** (với H1, `signal_utc` là `LO_utc` đặt OCO; kiểm tra thêm `fill_utc`). (c) Hậu kiểm mức giá: dung sai `±1 tick_size` cho Entry/SL/TP/Exit và `±0.05R` cho `R_realized` (trên cùng dữ liệu export). Yêu cầu cả `Recall >= 95%`, `Precision >= 95%`, và `>= 95%` cặp khớp đạt dung sai giá/R. | `R1-AMB-017` |
| **15** | **News-filter window cho biến thể H1 2h/4h** | **[Nguồn]** Baseline H1 (`3h`) bỏ ngày có tin đỏ trong `[LO, LO+3h]`.<br>**[Đề xuất DO]** Cho biến thể lưới H1: cửa sổ lọc tin đỏ **co giãn theo đúng cửa sổ vào lệnh `[LO, LO + W]`** (`[LO, LO+2h]` cho ô `2h`, `[LO, LO+3h]` cho ô `3h`, `[LO, LO+4h]` cho ô `4h`) để phản ánh đúng thời gian lệnh chờ OCO còn hiệu lực. *(Phương án thay thế: giữ cố định `[LO, LO+3h]` trên cả 18 ô).* | `R1-AMB-015` |

---

## 5. Ranh giới dữ liệu, cấu hình vốn và mô hình chi phí

- **Tập dữ liệu & ngày lịch (đề xuất chuyển UTC theo `Asia/Ho_Chi_Minh`):**
  - **DEV:** `01/01/2025 – 31/12/2025` → `[2024-12-31T17:00:00Z, 2025-12-31T17:00:00Z)`
  - **HOLDOUT:** `01/01/2026 – 27/11/2026` → `[2025-12-31T17:00:00Z, 2026-11-27T17:00:00Z)`
  - **FORWARD:** Paper trên MT5 Demo tối thiểu **8 tuần** (`>= 56 ngày`) sau khi qua HOLDOUT.
- **Công khai phơi nhiễm dữ liệu 2026:** Dữ liệu giá XAUUSD năm 2026 (`01–11/2026`) đã được sử dụng trong GĐ1 của EMA 9/20. HOLDOUT R1 là ngoài mẫu đối với quy tắc H1/H2 (vì H1/H2 không được thiết kế hay chỉnh từ dữ liệu 2026), nhưng **không** tuyên bố tập 2026 là chưa từng được quan sát ở cấp chương trình.
- **Vốn & sizing:** Vốn ban đầu **`2,500 USD`**, rủi ro mỗi vị thế **`0.5%` equity** (`12.50 USD` tại vốn khởi tạo).
- **Mô hình chi phí DEV:** Ưu tiên real ticks 2025 của broker. Nếu thiếu real ticks 2025: dùng nến `M1` + spread mô hình = `trung vị spread 2026 theo từng giờ UTC × 1.25` (từ dữ liệu GĐ1) + slippage `0.02R` mỗi lần khớp stop/market.
- **Mô hình chi phí HOLDOUT:** EA MT5 trong Strategy Tester, chế độ **`Every tick based on real ticks`**, AUTO chỉ trong Tester, đối soát đầy đủ spread thực, commission, swap và fee theo từng deal (tuyệt đối không thay bằng M1 fallback).

---

## 6. Tiêu chí cổng nghiên cứu bắt buộc (Giữ nguyên 100%)

| Giai đoạn | Điều kiện bắt buộc (áp dụng riêng cho H1 và H2) | Nếu trượt |
|---|---|---|
| **DEV** (`2025`, sau chi phí mô hình) | 1. Baseline có `>= 150` vị thế.<br>2. `PF >= 1.30`.<br>3. `Expectancy > +0.15R`.<br>4. `>= 3/4` quý dương (`Q1–Q4`).<br>5. `>= 12/18` tổ hợp lưới có `E > 0`.<br>6. Cả **5 ô kề baseline** (láng giềng trực giao) có `E > 0`. | **DỪNG** giả thuyết đó; không được xem HOLDOUT. |
| **Parity** (`3 tháng DEV`) | Ghép 1–1 Python–EA đạt `Recall >= 95%` và `Precision >= 95%`. | Chặn mở HOLDOUT cho tới khi sửa parity đạt ngưỡng. |
| **HOLDOUT** (`01/01–27/11/2026`, baseline 1 lần, real ticks, sau chi phí) | 1. `>= 150` vị thế (`< 150` = "chưa đủ dữ liệu" = **TRƯỢT**).<br>2. `PF >= 1.30`.<br>3. `Expectancy > +0.15R`.<br>4. `>= 6/11` tháng dương.<br>5. Bỏ tháng tốt nhất (tổng net R cao nhất) vẫn có `E > 0`. | **DỪNG** giả thuyết đó; không mở FORWARD. Nếu cả H1 và H2 trượt → đóng nghiên cứu chiến lược tự động. |
| **FORWARD** (`>= 8 tuần` Paper Demo) | 1. Thời gian tối thiểu `8 tuần`.<br>2. `Expectancy >= 50%` Expectancy HOLDOUT.<br>3. Không có sự cố vận hành chưa xử lý. | Không đề xuất triển khai live; báo cáo PO. |

---

## 7. Bộ Synthetic Test Cases (Đầy đủ quy tắc & tình huống biên)

*Ghi chú: Toàn bộ các test case dưới đây dùng dữ liệu tổng hợp (synthetic) để kiểm chứng đặc tả và engine trước DEV; **CHƯA ĐƯỢC THỰC THI** trong task `R1-PREREG-001-R1`.*

| Test ID | Quy tắc / Issue kiểm thử | Kịch bản synthetic | Kết quả kỳ vọng (Expected) |
|---|---|---|---|
| `R1-T01` | DST London (`R1-AMB-002`) | Hai ngày qua chuyển đổi BST↔GMT: trước DST và sau DST tại `08:00 Europe/London`. | `LO_utc` dịch từ `07:00Z` sang `08:00Z` đúng ngày đổi DST UK; H1 Asia Range tự co/giãn thành `[00:00Z, 07:00Z)` (7h) và `[00:00Z, 08:00Z)` (8h). |
| `R1-T02` | DST New York (`R1-AMB-002`) | Hai tuần giao dịch khi US DST đã đổi nhưng UK DST chưa đổi (tháng 3 và tháng 10–11). | `PDH/PDL` đóng theo `17:00 America/New_York` (21:00Z/22:00Z) độc lập với `LO` (`08:00 Europe/London`). |
| `R1-T03` | Server Offset (`R1-AMB-002`) | Cùng instant UTC với server offset chuyển từ `+2` sang `+3`. | Timestamp UTC chuẩn hóa khớp 100%; không lệch giờ phiên hoặc PDH/PDL. |
| `R1-T04` | No-lookahead bar close (`R1-AMB-003`) | Bar M15 `10:00–10:15` đang mở tại `10:10 UTC`; kiểm tra tín hiệu tại `10:10 UTC`. | Bar `10:00` bị từ chối vì `close_utc = 10:15 > 10:10`. Chỉ bar có `close_utc <= t_decision` được dùng. |
| `R1-T05` | H1 Asia Range biên M5 (`R1-AMB-003`) | Nến M5 `23:55–00:00 UTC` hôm trước, `00:00–00:05 UTC`, và nến bắt đầu đúng `LO_utc` (vd `07:00–07:05Z`). | Chỉ nến `[00:00Z, LO_utc)` đi vào `Asia_High/Asia_Low`; `23:55Z` và `LO_utc` bị loại. |
| `R1-T06` | H1 Range ATR(D1,14) filter | 4 ngày với `Asia_Range / ATR(D1,14)_{prev}` lần lượt = `0.49`, `0.50`, `2.00`, `2.01`. | `0.49` và `2.01` bị lọc bỏ; `0.50` và `2.00` hợp lệ để đặt OCO. |
| `R1-T07` | H1 OCO Entry & Buffer | `Asia_High = 2650.00`, `Asia_Low = 2640.00` (`Range = 10.00`). | `BuyStop = 2650.50`, `SellStop = 2639.50` (`±0.05 * 10 = ±0.50`); `SL_midpoint = 2645.00`. |
| `R1-T08` | H1 Window & Expiry (`R1-AMB-003`) | OCO 3h đặt lúc `07:00Z`; quote vượt BuyStop lúc `09:59:59Z` vs `10:00:00Z`. | `09:59:59Z` khớp lệnh; `10:00:00Z` OCO đã hết hạn (`EXPIRED`), không khớp. |
| `R1-T09` | H1 OCO Gap at LO (`R1-AMB-007`) | Tại `LO_utc`, quote Ask mở cửa đã ở `2651.20 > BuyStop (2650.50)`. | Khớp ngay Buy tại `2651.20`, hủy SellStop ngay lập tức; không đợi giá hồi về `2650.50`. |
| `R1-T10` | H1 Gap Beyond SL (`R1-AMB-007`) | Quote khớp gap Buy ở `2644.00` trong khi `SL = 2645.00` (hoặc SL gap). | Ghi nhận gap loss thực tế (không hồi tố giá tốt hơn), tính mẫu số R theo rule `R1-AMB-014` (`Planned_Risk_USD` nếu gap vượt SL). |
| `R1-T11` | H1 OCO Dual Trigger M1 (`R1-AMB-008`) | Trong cùng 1 nến M1, `High_Ask >= BuyStop` và `Low_Bid <= SellStop`. | Chạy cả 2 đường `O→H→L→C` và `O→L→H→C`, chọn net R thấp hơn, hủy cặp OCO sau bar và ghi tag `M1_OCO_DUAL_TRIGGER`. |
| `R1-T12` | M1 Same-Bar SL/TP (`R1-AMB-009`) | Nến M1 có BuyStop `101`, `O=99, H=103, L=97, C=101`, `SL=98`, `TP=102.5`. | Dựng 2 đường `O→H→L→C` (entry tại 101 rồi H=103 chạm TP trước L=97) và `O→L→H→C` (L=97 trước khi vào entry 101? Cần kiểm chặt segment); lấy min net R và ghi `M1_PATH_AMBIGUOUS`. |
| `R1-T13` | H1 Time Exit 20:00 UTC | Vị thế H1 mở lúc `08:30Z`, chưa chạm SL/TP tới `20:00:00Z`. | Đóng Market tại `20:00:00Z` theo side (`Bid` cho Long, `Ask` cho Short) + slippage `0.02R`, exit reason `TIME_EXIT`. |
| `R1-T14` | H1 Grid SL Opposite Edge | Tổ hợp `H1-G11` (`TP=2R, SL=opposite_edge, W=3h`) với `Asia=[2640, 2650]`. | Long vào ở `2650.50`, `SL = 2640.00` (không phải `2639.50`), `Risk = 10.50`, `TP = 2650.50 + 2*10.50 = 2671.50`. |
| `R1-T15` | ATR Wilder Warm-up (`R1-AMB-004`) | Chuỗi 14 nến TR = 10.0, nến thứ 15 TR = 24.0; thiếu bar warm-up ở ngày đầu. | `ATR_14 = 10.0`, `ATR_15 = (10*13 + 24)/14 = 11.0`. Khi < 14 bar đóng trước kỳ → `WARMUP_INCOMPLETE`, không phát tín hiệu. |
| `R1-T16` | H2 ATR Reference Bar (`R1-AMB-004`) | Bar M15 `i` vừa đóng tạo sweep; `ATR[i] = 5.0` vs `ATR[i-1] = 4.0`. | Kết quả khớp đúng lựa chọn DO (`ATR[i]` hoặc `ATR[i-1]`) cho cả độ xuyên `δ×ATR` và `SL buffer 0.1×ATR`; không đọc `ATR[i+1]`. |
| `R1-T17` | H2 PDH/PDL Non-Lookahead | Lúc `10:00Z` giá phá vượt PDH hiện tại trước khi đóng ngày NY `17:00 NY`. | `PDH` của ngày giao dịch hiện tại giữ nguyên giá trị ngày trước đã đóng; không cập nhật thành đỉnh mới trong ngày. |
| `R1-T18` | H2 Sweep Strictness & Reclaim (`R1-AMB-010`) | `PDH=2650, PDL=2630, ATR=10, δ=0.1` (`threshold=2651.0`). Ca A: `H=2651.0, C=2649`; Ca B: `H=2651.1, C=2650.0`; Ca C: `H=2651.1, C=2629.5`; Ca D: `H=2651.1, C=2649.5`. | Ca A (`=`) trượt (`>` chặt); Ca B (`C=PDH`) trượt (`<` chặt); Ca C (`C < PDL`) trượt theo rule full-range reclaim; Ca D hợp lệ, vào Short tại Open nến `M15` kế tiếp. |
| `R1-T19` | H2 Grid SL Buffer Invariant | Ô `H2-G07` (`δ=0.05`) và `H2-G11` (`δ=0.20`), `H_sweep=2652, ATR=10`. | Dù `δ` là `0.05` hay `0.20`, `SL_Short` luôn = `2652 + 0.1 * 10 = 2653.0` (không dùng `0.05` hay `0.20` cho SL). |
| `R1-T20` | H2 Asia Range Timing (`R1-AMB-010`) | Ngày mùa đông (`LO = 08:00Z`), nến M15 `07:30–07:45Z` quét qua `Asia_High` tạm thời trong `H2-G10`. | Bị từ chối vì trước `08:00Z` phiên Á chưa đóng băng; chỉ được xét mức `PDH/PDL` trong `07:00–08:00Z` mùa đông. |
| `R1-T21` | H2 Multi-Level Same Bar (`R1-AMB-010`) | Trong `H2-G10`, một nến M15 quét cả `Asia_High=2648` và `PDH=2650` rồi đóng tại `2647`. | Chỉ mở **1** vị thế (gắn mức ngoài cùng `PDH`); không mở 2 lệnh cùng 1 nến. |
| `R1-T22` | H2 Both-Side Sweep (`R1-AMB-010`) | Một nến M15 quét trên `PDH + 0.1*ATR` lẫn dưới `PDL - 0.1*ATR` rồi đóng giữa biên. | Bị bỏ với mã `H2_BOTH_SIDES_SWEEP`. |
| `R1-T23` | H2 Daily Cap & Overlap (`R1-AMB-011`) | Ngày đã có Short PDH đóng SL, tiếp theo Long PDL thắng TP, sau đó Short lại PDH hoặc Asia High lần 3. | Tối đa 1/mức và 2/ngày; tín hiệu thứ 3 bị chặn (`H2_DAILY_CAP`). Nếu lệnh 1 đang mở khi lệnh 2 kích hoạt: hành vi khớp đúng rule sequential (`max_concurrent=1`) hoặc concurrent được DO chốt. |
| `R1-T24` | Bid/Ask & M1 Spread Model (`R1-AMB-005`) | Nến M1 Bid `O=2640.00`, giờ UTC `10` có median 2026 = `0.32`, nhân `1.25` = `0.40`. | `Ask = 2640.40`. Buy entry khớp ở `2640.40`, đóng Long ở `Bid`; không trừ spread thêm lần 2. |
| `R1-T25` | Missing Hour Spread (`R1-AMB-005`) | Giao dịch ở giờ UTC không có đủ 30 mẫu spread 2026 trong bảng GĐ1. | Không tự nội suy; đánh dấu `SPREAD_HOUR_MISSING` / áp dụng fallback tiền định được DO duyệt. |
| `R1-T26` | Slippage `0.02R` per Fill (`R1-AMB-006`) | Vị thế H2 vào Market (fill 1), thoát TP Limit vs thoát SL Stop (fill 2). | Thoát TP chịu `1 × 0.02R = 0.02R` slippage (chỉ lúc entry market); thoát SL hoặc Time Exit chịu `2 × 0.02R = 0.04R` (entry + exit stop/market). |
| `R1-T27` | Tick Rounding & Lot Min (`R1-AMB-007`) | `tick_size=0.01`, `vol_min=0.01`, `vol_step=0.01`, `equity=2500`, `budget=12.50`; ca SL quá xa khiến `lot_raw=0.008` và ca SL bình thường `lot_raw=0.037`. | Ca 1 `< vol_min` → bỏ (`LOT_BELOW_MIN`); Ca 2 làm tròn xuống `0.03` lot (`risk <= 12.50 USD`). |
| `R1-T28` | News Filter H1 Grid (`R1-AMB-015`) | Tin đỏ USD lúc `LO + 2h30m`; kiểm tra ô `2h`, `3h`, `4h`. | Theo phương án đề xuất `[LO, LO+W]`: ô `2h` vẫn giao dịch bình thường, ô `3h` và `4h` bỏ ngày đó. |
| `R1-T29` | News Filter H2 Boundary & Missing (`R1-AMB-012`) | Tin đỏ lúc `13:30:00Z`; tín hiệu tại `13:00:00Z`, `13:30:00Z`, `14:00:00Z`, `14:00:01Z`; ngày thiếu file lịch. | `[13:00:00Z, 14:00:00Z]` bị chặn; `14:00:01Z` hợp lệ; ngày thiếu file lịch → `CALENDAR_MISSING` / `INVALID_FOR_GATE`. |
| `R1-T30` | End-of-Window Cutoff (`R1-AMB-013`) | Vị thế mở lúc `15:00 UTC` ngày `2025-12-31` (`17:00 UTC` là `end_utc` theo ICT), chưa chạm SL/TP lúc `17:00Z`. | Theo đề xuất force-close: đóng ở quote cuối `< 17:00:00Z` (`END_OF_WINDOW`); nếu thiếu quote → `INVALID_FOR_GATE`. |
| `R1-T31` | ICT Cohort & Boundary (`R1-AMB-016`) | H2 signal đóng `16:45–17:00Z` ngày `2025-03-31` (tức `00:00 ICT` ngày `2025-04-01`) và signal `15:00Z` thoát `20:00Z` (`03:00 ICT` ngày `04-01`). | Signal `17:00Z` (`00:00 ICT` 01/04) vào **Q2**; signal `15:00Z` thoát `20:00Z` giữ nguyên trong **Q1** theo signal date ICT. |
| `R1-T32` | Best-Month Removal & Tie (`R1-AMB-016`) | Tháng 03 có tổng `+3.2R` (`+38 USD`) và tháng 08 có tổng `+3.2R` (`+41 USD`, nhiều lot hơn); giả sử vị thế trong tháng thắng lớn gồm nhiều lệnh nhỏ. | Chọn tháng 08 (cùng `+3.2R` nhưng `net USD` cao hơn, hoặc rule tie-break DO chọn), bỏ toàn bộ vị thế tháng 08, tính lại `E` trên các vị thế còn lại không chạy lại backtest. |
| `R1-T33` | R=NA Gate & Metrics (`R1-AMB-014`) | Tập có 150 vị thế đủ `PF=1.40, E=+0.20R`, nhưng 1 vị thế có `R=NA` do thiếu SL/spec. | Không cấp verdict qua cổng (`INVALID_FOR_GATE`); báo `N_total=150, N_R_valid=149`. |
| `R1-T34` | Grid Zero-Trade vs Data Gap | Một ô lưới hợp lệ 100% data nhưng sinh 0 lệnh; một ô khác thiếu bar 2 tuần. | Ô 0 lệnh trả `E=NA` (tính là không dương trong 12/18); ô thiếu bar trả `INVALID_FOR_GATE`. |
| `R1-T35` | Python–EA Parity (`R1-AMB-017`) | 20 vị thế Python vs 20 vị thế EA trên 3 tháng DEV: 19 cặp lệch `0.5s` (giá khớp `<= 1 tick`), 1 cặp lệch `3s` hoặc sai hướng, 1 cặp thừa. | `19/20 = 95.0%` đạt ngưỡng tối thiểu; chỉ cần thêm 1 cặp miss (`18/20 = 90%`) là trượt parity. |
| `R1-T36` | Gate Boundary Checks | Kiểm tra chính xác dấu `>=` và `>`: `N=149 vs 150`, `PF=1.299 vs 1.300`, `E=+0.150R vs +0.151R`, láng giềng `E=0.000R vs +0.001R`. | `N>=150`, `PF>=1.30`, `E>+0.15R`, láng giềng `E>0` (`E=0` trượt). |

---

## 8. Tóm tắt xác minh bổ sung `A-SCOPE-F01`

Kiểm tra chéo Luồng A giữa `docs/research/authority/R1_SOURCE_PROGRAM_2026-12-03.md` (§2) với `docs/tasks/A-SPEC-001_RISK_JOURNAL_V1.md` và source candidate `611cc0e` xác nhận **ba điểm khác biệt phạm vi có nguồn gốc tài liệu rõ ràng** (chi tiết tại [Decision Packet §3](R1_PREREG_DECISION_PACKET.md)):
1. **Daily loss kill-switch:** Nguồn §2 dòng 37 nêu `lỗ thực + lỗ thả nổi chạm -2% equity → EA đóng lệnh mới mở`, nhưng dòng 45 ghi `(Copilot không đặt lệnh, chỉ cảnh báo/khóa)`. Candidate `611cc0e` theo `A-SPEC-001` dùng ngưỡng tiền cố định (`InpDayLossLimit`), chỉ tính **realized PnL**, không đóng lệnh và chỉ khóa nút xác nhận trên panel.
2. **News filter:** Nguồn §2 dòng 39 nêu `lịch tin đỏ (nguồn miễn phí); ±30 phút cảnh báo khi PO mở lệnh`. Candidate `611cc0e` đọc CSV local `copilot_calendar.csv` do PO nhập (không fetch nguồn miễn phí tự động, không lọc impact taxonomy, không cảnh báo riêng khi mở lệnh ngoài panel).
3. **Telegram reporting:** Nguồn §2 dòng 41 nêu `Telegram cuối ngày + cuối tuần: số lệnh, winrate, expectancy R, PF, DD, vi phạm quy tắc`. Candidate `611cc0e` chỉ gửi cảnh báo chuyển trạng thái khóa (mặc định tắt `InpTelegramOn=false`), chưa có báo cáo tổng hợp định kỳ cuối ngày/cuối tuần.

**Không sửa source Copilot `611cc0e`** trong task này. Cần Decision Owner/PO xác nhận giữ nguyên scope `A-SPEC-001` cho Cổng A v1 (chờ compile/self-test) hay bổ sung vào v1.1/v2.

---

## 9. Trạng thái hiện tại và điều kiện khóa (`PREREG_LOCKED`)

- **Trạng thái hiện tại:** **`PREREG_READY_FOR_DO_DECISION`**
- **Điều kiện để chuyển sang `PREREG_LOCKED` và mở `R1-DATA-001`:**
  1. Tech Lead & Decision Owner duyệt các phương án trong [R1_PREREG_DECISION_PACKET.md](R1_PREREG_DECISION_PACKET.md) bằng văn bản (`DECISIONS.md`).
  2. Cập nhật các quy tắc đã chốt vào bản preregistration cuối cùng (chuyển toàn bộ `[Đề xuất DO]` thành `[ĐÃ KHÓA]`).
  3. Tech Lead duyệt commit khóa đặc tả vào `docs/research/` và ghi nhận commit SHA làm mốc chứng cứ trước khi bất kỳ ai đọc dữ liệu giá DEV/HOLDOUT.
