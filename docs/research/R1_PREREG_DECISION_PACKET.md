# R1-PREREG-001-R1 — Gói quyết định đặc tả nghiên cứu (Decision Packet)

**Trạng thái:** `PREREG_READY_FOR_DO_DECISION`  
**Ngày lập:** 2026-12-13 (Asia/Ho_Chi_Minh)  
**Người lập:** Quant Research Agent  
**Người quyết định:** Tech Lead & Decision Owner (DO)  
**Tài liệu liên quan:**
- Nguồn thẩm quyền: `docs/research/authority/R1_SOURCE_PROGRAM_2026-12-03.md` (SHA-256 `1f2a2abf4f4c730e8ef245e66f72d3d08997588d5d9547cb5650b5bf61757906`)
- Đặc tả: `docs/research/R1_PREREGISTRATION_DRAFT.md`

---

## 1. Tóm tắt điều hành cho Decision Owner

Tài liệu nguồn `R1_SOURCE_PROGRAM_2026-12-03.md` đã được xác minh khớp SHA-256 và khôi phục đầy đủ mục 3.1–3.6. Các thành phần baseline và lưới 18 tổ hợp của H1/H2 đã được xác định từ nguồn, không còn thiếu nguồn thẩm quyền.

Tuy nhiên, để triển khai đồng nhất bằng Python và MQL5 mà **không phải suy diễn khi backtest**, còn **18 điểm vận hành (`R1-AMB-001`..`R1-AMB-018`)** và **1 quyết định phạm vi Luồng A (`A-SCOPE-DEC-001`)** cần Tech Lead / Decision Owner phê duyệt bằng văn bản trước khi chuyển trạng thái sang `PREREG_LOCKED`.

---

## 2. Danh mục các Ambiguity cần chốt (`R1-AMB-001` .. `R1-AMB-018`)

### `R1-AMB-001` — Múi giờ đổi ngày lịch DEV & HOLDOUT sang UTC
- **Source reference:** `R1_SOURCE_PROGRAM` §3.1 (DEV `01/01/2025–31/12/2025`, HOLDOUT `01/01/2026–27/11/2026`); `docs/DECISIONS.md` `R1-DO-001`.
- **Vấn đề chưa được xác định:** Tài liệu nguồn ghi ngày lịch nhưng không ghi múi giờ cắt biên `[start_utc, end_utc)`.
- **Recommended resolution:** Dùng múi giờ PO `Asia/Ho_Chi_Minh` (UTC+7 cố định): DEV `[2024-12-31T17:00:00Z, 2025-12-31T17:00:00Z)`, HOLDOUT `[2025-12-31T17:00:00Z, 2026-11-27T17:00:00Z)`.
- **Alternative resolution:** Dùng ngày lịch `UTC` (`[2025-01-01T00:00:00Z, 2026-01-01T00:00:00Z)` và `[2026-01-01T00:00:00Z, 2026-11-28T00:00:00Z)`).
- **Quantitative impact:** Chênh 7 giờ ở đầu kỳ và cuối kỳ (0–2 vị thế ở ranh giới năm/tháng 11). Đáng chú ý: `17:00 UTC` cắt ngang trước giờ thoát `20:00 UTC` ở ngày cuối kỳ (liên kết `R1-AMB-013`).
- **Rationale:** Nhất quán với múi giờ báo cáo toàn dự án (`AGENTS.md`, `GD1_POSTMORTEM.md` §5, `R1-DO-001`).
- **Synthetic test case:** `R1-T31` — Signal H2 lúc `2025-03-31T17:00:00Z` (nến đóng `17:00Z` = `00:00 ICT` ngày `01/04`).
- **Expected result:** Signal được gán vào `2025-04-01` (`Q2`), không nằm trong `Q1`.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-002` — Mapping múi giờ server broker & lệch DST London/New York
- **Source reference:** `R1_SOURCE_PROGRAM` §3.2 (`08:00 Europe/London`), §3.3 (`17:00 New York`); `docs/DECISIONS.md` `GD0-DEC-008`.
- **Vấn đề chưa được xác định:** Server MT5 (vd OANDA `UTC+2/+3` theo DST Mỹ) lệch pha với DST Anh (`Europe/London`) khoảng 2–3 tuần vào tháng 3 và 1 tuần vào tháng 10–11; nguồn dữ liệu 2025 có thể đổi server/offset.
- **Recommended resolution:** Quy đổi toàn bộ dữ liệu đầu vào về **UTC chuẩn** thông qua bảng offset lịch sử theo từng khoảng thời gian trong data manifest dùng `tzdb` IANA (`Europe/London`, `America/New_York`, `Asia/Ho_Chi_Minh`); từ chối chạy (`DATA_INVALID`) nếu thiếu mapping offset cho bất kỳ khoảng thời gian nào.
- **Alternative resolution:** Dùng offset cố định `UTC+2/+3` suy ra từ cấu hình hiện tại.
- **Quantitative impact:** Nếu suy sai pha DST (3–4 tuần/năm), `LO` bị lệch 1 giờ (~15–25 giao dịch H1/năm) và `PDH/PDL` dịch 1 giờ trên toàn kỳ.
- **Rationale:** Loại bỏ hoàn toàn lỗi lệch pha DST Anh–Mỹ và không phụ thuộc hardcoded offset.
- **Synthetic test case:** `R1-T01`, `R1-T02`, `R1-T03` — Ngày giao dịch giữa giai đoạn Mỹ đã vào DST còn Anh chưa vào DST.
- **Expected result:** `LO = 08:00 UTC` (London chưa DST) trong khi ngày NY đóng lúc `21:00 UTC` (NY đã DST).
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-003` — Quy ước timestamp nến, biên cửa sổ `07:00–17:00 UTC`, `20:00 UTC` & thiếu nến phiên Á
- **Source reference:** `R1_SOURCE_PROGRAM` §3.2–3.3.
- **Vấn đề chưa được xác định:** (a) Bar tính theo `open_utc` hay `close_utc`? (b) H2 `07:00–17:00 UTC` có lấy nến `06:45–07:00` (đóng `07:00`) hay nến `07:00–07:15`? (c) Nếu phiên Á `[00:00 UTC, LO)` thiếu bar (outage/lễ) thì xử lý thế nào?
- **Recommended resolution:** (a) Mỗi bar lưu `open_utc`, `close_utc = open_utc + tf_sec`; chỉ dùng bar khi `close_utc <= t_decision`. (b) H2 `07:00–17:00 UTC` chọn các nến M15 có `open_utc >= 07:00:00Z` và `close_utc <= 17:00:00Z` (`07:00`..`16:45`, 40 nến/ngày; vào lệnh đầu sớm nhất `07:15Z`, muộn nhất `17:00Z`). (c) H1 Asian Range yêu cầu đầy đủ nến M5 dự kiến mở cửa trong `[00:00 UTC, LO_utc)`; nếu thiếu bar ngoài lịch nghỉ công bố → bỏ ngày (`ASIA_RANGE_INCOMPLETE`), không dựng range từ dữ liệu cụt. (d) Time Exit `20:00 UTC` đóng tại quote đầu tiên `>= 20:00:00Z` (hoặc quote cuối `< 20:00:00Z` nếu phiên đóng sớm theo lịch).
- **Alternative resolution:** H2 chọn theo `close_utc in [07:00Z, 17:00Z]` (gồm nến `06:45–07:00`, bỏ nến `16:45–17:00`).
- **Quantitative impact:** Thay đổi 1 nến M15 đầu/cuối mỗi ngày (~5% số nến hợp lệ/ngày), có thể thêm/bớt ~5–15 lệnh/năm ở rìa phiên.
- **Rationale:** `07:00 UTC` là London summer open; nến `06:45–07:00` thuộc phiên tiền London, còn `16:45–17:00` đóng đúng lúc NY trưa kết thúc cửa sổ London/NY overlap.
- **Synthetic test case:** `R1-T04`, `R1-T05`, `R1-T08` — Nến `06:45Z`, `07:00Z`, `16:45Z`, `17:00Z`.
- **Expected result:** Chỉ `07:00Z..16:45Z` (close `07:15Z..17:00Z`) được xét tín hiệu H2; `06:45Z` và `17:00Z` bị loại.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-004` — Công thức ATR, ranh giới D1 của H1, bar tham chiếu ATR H2 & warm-up
- **Source reference:** `R1_SOURCE_PROGRAM` §3.2 (`ATR(D1,14)` ngày trước), §3.3 (`ATR(M15,14)`).
- **Vấn đề chưa được xác định:** (a) Cách tính Wilder RMA vs SMA? (b) D1 của H1 cắt theo `17:00 New York` hay `00:00 UTC`? (c) `ATR(M15,14)` của H2 lấy tại bar tín hiệu `i` vừa đóng hay bar `i-1`? (d) Số bar warm-up tối thiểu?
- **Recommended resolution:** (a) Dùng Wilder RMA chuẩn (`SMA(TR, 14)` làm seed, sau đó `ATR_t = (ATR_{t-1}*13 + TR_t)/14`) trên nến đã đóng. (b) D1 cho H1 dùng ngày giao dịch kết thúc `17:00 America/New_York` (đồng nhất với `PDH/PDL` của H2, loại bỏ nến Chủ nhật ngắn bằng lịch phiên chuẩn broker). (c) H2 lấy `ATR(M15,14)[i]` tại chính bar M15 `i` vừa đóng (không có look-ahead vì quyết định diễn ra tại `close_utc(i)` để mở lệnh tại `open_utc(i+1)`). (d) Warm-up tối thiểu `>= 100` nến D1 đóng và `>= 200` nến M15 đóng trước `start_utc`.
- **Alternative resolution:** D1 cắt `00:00 UTC` cho H1; H2 dùng `ATR(M15,14)[i-1]`.
- **Quantitative impact:** `ATR(D1)` theo `17:00 NY` vs `00:00 UTC` có thể đảo trạng thái lọc `0.5–2.0×` ở ~3–6% số ngày sát ngưỡng. `ATR[i]` vs `ATR[i-1]` làm thay đổi ngưỡng `δ×ATR` khi nến sweep có biên độ lớn.
- **Rationale:** Trong Pine Script (`ta.atr(14)`), tại nến đóng `i` thì `ta.atr(14)[0]` chính là ATR cập nhật hết nến `i`; đồng bộ `17:00 NY` giúp chỉ dùng một định nghĩa ngày giao dịch D1 toàn chương trình.
- **Synthetic test case:** `R1-T15`, `R1-T16` — Chuỗi TR có biến động mạnh tại bar `i`, kiểm tra `ATR[i]` vs `ATR[i-1]` và `WARMUP_INCOMPLETE`.
- **Expected result:** `ATR_15` khớp đúng công thức Wilder RMA tại bar `i`; thiếu bar warm-up trả `WARMUP_INCOMPLETE`.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-005` — Bid/Ask, dựng Ask từ M1 Bid & xử lý giờ thiếu mẫu spread 2026
- **Source reference:** `R1_SOURCE_PROGRAM` §3.4 (`median spread 2026 theo giờ × 1.25`).
- **Vấn đề chưa được xác định:** Nến M1 thường chỉ có Bid OHLC; thiếu quy định trường hợp giờ UTC nào đó trong dữ liệu 2026 có quá ít hoặc 0 mẫu quote, và cách tránh tính trùng spread.
- **Recommended resolution:** (a) Quy ước side chuẩn: Long entry / Short exit dùng `Ask`; Short entry / Long exit dùng `Bid`. Long SL/TP kiểm trên `Bid`; Short SL/TP kiểm trên `Ask`. (b) Khi dùng real Bid/Ask: giá thực thi đã gồm spread, **không** trừ spread mô hình lần 2. (c) Khi dùng M1 Bid OHLC: `Ask = Bid + median_spread_2026[hour_utc] * 1.25`. Nếu một giờ UTC trong khung hoạt động `[00:00, 20:00]` có `< 30` mẫu quote hợp lệ trong bộ 2026 → gắn cờ `SPREAD_HOUR_MISSING` và **dùng trung vị gộp toàn khung `[00:00, 20:00]` năm 2026 × 1.25** (không nội suy tuyến tính), ghi rõ trong data manifest trước khi chạy DEV.
- **Alternative resolution:** Đánh dấu `DATA_INSUFFICIENT` (không chạy được DEV bằng M1) nếu bất kỳ giờ nào trong `[00:00, 20:00]` có `< 30` mẫu.
- **Quantitative impact:** Giờ `[00:00, 20:00]` là phiên giao dịch chính nên khả năng cao đều có đủ mẫu; quy tắc fallback chỉ bảo vệ các giờ thanh khoản mỏng (như quanh 00:00 UTC hoặc rollover) không làm tắc toàn bộ pipeline DEV.
- **Rationale:** Khóa sẵn phương án xử lý thiếu mẫu trong manifest trước khi chạy DEV, tránh sửa luật giữa chừng.
- **Synthetic test case:** `R1-T24`, `R1-T25` — Giờ có đủ mẫu và giờ giả lập có `0` mẫu trong bảng 2026.
- **Expected result:** Giờ đủ mẫu áp đúng `median[h] * 1.25`; giờ thiếu mẫu dùng đúng fallback tiền định và ghi log cảnh báo.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-006` — Phạm vi áp dụng và cách hạch toán slippage `0.02R` trong DEV M1 fallback
- **Source reference:** `R1_SOURCE_PROGRAM` §3.4 ("cộng slippage 0.02R mỗi lần khớp stop/market").
- **Vấn đề chưa được xác định:** (a) Thoát TP là lệnh Limit — có chịu `0.02R` hay chỉ Entry stop/market, SL stop và Time Exit market mới chịu? (b) Quy đổi `0.02R` bằng cách dời giá fill hay trừ thẳng tiền tệ theo R vào PnL ròng?
- **Recommended resolution:** (a) Áp **`0.02R`** cho **mỗi lần khớp lệnh loại Stop hoặc Market**:
  - Vị thế thoát **TP (Limit)**: `1 × 0.02R = 0.02R` (chỉ ở lần khớp vào lệnh).
  - Vị thế thoát **SL (Stop)** hoặc **20:00 UTC (Market)**: `2 × 0.02R = 0.04R` (cả vào lệnh và thoát lệnh).
  (b) Hạch toán thành khoản chi phí slippage riêng = `0.02 * Initial_Planned_Risk_USD` (hoặc `Actual_Risk_USD` — dùng `Planned_Risk_USD` để đồng bộ chi phí) trừ vào `Net_USD` của từng deal stop/market, giữ nguyên giá kích hoạt trigger để không làm nhiễu điều kiện chạm SL/TP trong bar.
- **Alternative resolution:** Dịch giá khớp bất lợi thêm `0.02 * |Entry_planned - SL_planned|` (có thể làm giá khớp nằm sâu hơn hoặc gây méo mẫu số `Actual_Risk_USD` nếu áp vào entry).
- **Quantitative impact:** Tổng chi phí slippage mỗi lệnh = `0.02R` (thắng TP) hoặc `0.04R` (thua SL / time exit). Với `winrate ~40–50%`, trung bình ~`0.03R/vị thế` (trên 150 lệnh ≈ `4.5R`).
- **Rationale:** Tách bạch slippage thành chi phí thực hiện theo đúng văn bản ("0.02R mỗi lần khớp stop/market"), tránh làm sai lệch trigger hình học của điểm vào/SL.
- **Synthetic test case:** `R1-T26` — So sánh 1 lệnh thắng TP vs 1 lệnh thua SL trong H2.
- **Expected result:** Thắng TP bị trừ `0.02R` slippage; thua SL bị trừ `0.04R` slippage.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-007` — Gap fill, làm tròn tick, equity sizing động & lot dưới min
- **Source reference:** `R1_SOURCE_PROGRAM` §3.4 (`0.5% equity`, vốn `2,500 USD`); `docs/DECISIONS.md` `GD1-DEC-002`.
- **Vấn đề chưa được xác định:** (a) Nếu quote mở cửa lúc `LO` đã vượt BuyStop/SellStop hoặc gap vượt SL thì xử lý ra sao? (b) Equity `0.5%` dùng vốn tĩnh `2,500 USD` hay equity lũy kế hiện hành? (c) Thứ tự làm tròn level và lot?
- **Recommended resolution:** (a) Gap qua Stop Entry hoặc SL: khớp tại **quote thực thi đầu tiên** qua ngưỡng (nếu tại `LO` quote đầu tiên đã vượt BuyStop/SellStop, khớp ngay không chờ hồi; nếu quote mở gap đã vượt luôn qua SL, vẫn hạch toán lỗ gap thực tế chứ không hồi tố). (b) Làm tròn level theo `tick_size` bảo thủ trước khi tính lot: BuyStop/Short-SL/Short-TP `ceil_tick`; SellStop/Long-SL/Long-TP `floor_tick`. Nếu khoảng cách `<= 0` hoặc `< stops_level` → bỏ (`INVALID_STOPS_LEVEL`). (c) Sizing theo **equity thực tế hiện hành** tại lúc đặt lệnh (`2,500 + cumulative_realized_net_pnl`), ngân sách `0.5% * equity`, làm tròn lot xuống (`floor`) theo `vol_step`; nếu `< vol_min` → bỏ tín hiệu (`LOT_BELOW_MIN`).
- **Alternative resolution:** Tính `0.5%` cố định trên `2,500 USD` (`12.50 USD`/lệnh); hủy lệnh nếu tại `LO` giá mở đã vượt Stop Entry.
- **Quantitative impact:** Sizing động thay đổi kích thước lot theo đường vốn (tăng khi lãi, giảm khi lỗ) nhưng giữ `R` gần như bất biến (`±0.01–0.02R` do làm tròn bước lot 0.01); hủy khi gap tại `LO` có thể bỏ lỡ các phiên breakout mạnh đầu giờ London.
- **Rationale:** Tuân thủ đúng cụm từ `0.5% equity` và logic `GD1-DEC-002` / `CopilotCore.mqh`.
- **Synthetic test case:** `R1-T09`, `R1-T10`, `R1-T27` — Gap tại LO, gap qua SL, lot `< 0.01`.
- **Expected result:** Khớp quote đầu tiên khi gap tại LO; `lot_raw < 0.01` bị bỏ không vào lệnh.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-008` — H1 Pending OCO: điều kiện kích hoạt & hai phía cùng chạm trong 1 nến M1
- **Source reference:** `R1_SOURCE_PROGRAM` §3.2; `R1-DO-001`.
- **Vấn đề chưa được xác định:** (a) Kích hoạt bằng `>=` hay `>`? (b) Trong M1 fallback, nếu 1 nến M1 có biên `[Low_Bid, High_Ask]` chạm cả `BuyStop` lẫn `SellStop` thì xử lý sao?
- **Recommended resolution:** (a) Dùng `Ask >= BuyStop` và `Bid <= SellStop` (khớp chuẩn MT5 pending stop). Hủy phía còn lại ngay khi một phía khớp; hết hạn ở `t >= LO + window`. (b) Nếu một nến M1 cho phép cả 2 phía khớp: mô phỏng cả hai đường `O→H→L→C` và `O→L→H→C` (mỗi đường kích hoạt phía gặp trước, hủy sibling ngay), chọn kết quả có **net R thấp hơn** (bảo thủ) và gắn tag `M1_OCO_DUAL_TRIGGER`.
- **Alternative resolution:** Bỏ qua (không vào lệnh) bất kỳ nến M1 nào chạm cả 2 phía OCO (`M1_OCO_AMBIGUOUS_SKIP`).
- **Quantitative impact:** Nếu `Asia_Range` hẹp (`0.5×ATR_D1`), một nến tin bất ngờ có thể quét 2 đầu trong 1 phút. Chọn worst-case tránh lạc quan giả và tránh mất mẫu giao dịch thật.
- **Rationale:** Phù hợp trực tiếp yêu cầu mô phỏng bảo thủ của `R1-DO-001`.
- **Synthetic test case:** `R1-T11` — Nến M1 phủ cả `BuyStop` và `SellStop`.
- **Expected result:** Cả 2 đường được đánh giá; đường có net R tệ hơn được chọn và có log `M1_OCO_DUAL_TRIGGER`.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-009` — M1 cùng chạm SL và TP trong một nến
- **Source reference:** `R1_SOURCE_PROGRAM` §3.4; `R1-DO-001`.
- **Vấn đề chưa được xác định:** Dữ liệu M1 không có thứ tự tick nội nến khi một nến chứa cả SL và TP (hoặc cả Entry và SL/TP).
- **Recommended resolution:** Với mọi nến M1 có khả năng xảy ra nhiều sự kiện: dựng 2 path `O→H→L→C` và `O→L→H→C` (đã áp side Bid/Ask). Chỉ cho phép extrema *sau* phân đoạn entry mới được chạm SL/TP (nếu entry ngay trong nến đó). Chọn path khả dĩ cho **net R nhỏ nhất** (ví dụ SL trước TP) và gắn tag `M1_PATH_AMBIGUOUS`.
- **Alternative resolution:** Luôn ép SL thắng ngay lập tức không xét thứ tự segment trên `O→H→L→C` / `O→L→H→C` (kể cả khi BuyStop=101, SL=98, O=100, H=102, L=97 chỉ chạm SL *sau* H nếu đi `O→H→L→C`, hoặc *trước* entry nếu đi `O→L→H→C`).
- **Quantitative impact:** Giảm nguy cơ ảo tưởng winrate trên M1; tách rõ trường hợp SL thực sự không thể xảy ra trước entry.
- **Rationale:** Chặt chẽ toán học hơn so với rule thô nhưng vẫn đảm bảo tính bảo thủ tuyệt đối (`R1-DO-001`).
- **Synthetic test case:** `R1-T12` — `BuyStop=101, SL=98, TP=102.5, O=99, H=103, L=97, C=101`.
- **Expected result:** Đánh giá tuần tự theo segment trên 2 path; chọn path có net R nhỏ nhất và gắn `M1_PATH_AMBIGUOUS`.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-010` — H2: điều kiện đóng lại trong biên, kích hoạt mức Á, quét nhiều mức & hai chiều
- **Source reference:** `R1_SOURCE_PROGRAM` §3.3.
- **Vấn đề chưa được xác định:** (a) Nếu nến quét trên `PDH` nhưng đóng thủng luôn xuống dưới `PDL` thì có hợp lệ Short không? (b) Ở biến thể lưới `PDH/PDL + Asia Range`, trước giờ `LO` mùa đông (`07:00–08:00 UTC`), mức Á chưa đóng băng — có được dùng không? (c) Một nến M15 quét cùng lúc 2 mức cùng chiều (vd `Asia_High` và `PDH`) hoặc cả 2 chiều ngược nhau thì xử lý sao?
- **Recommended resolution:** (a) Reclaim yêu cầu đóng cửa quay vào **bên trong cặp biên tương ứng**: `PDL < Close < PDH` cho cặp `PDH/PDL`, và `Asia_Low < Close < Asia_High` cho cặp `Asia`. (b) Ở lưới `PDH/PDL + Asia Range`, mức `Asia_High/Asia_Low` chỉ được kích hoạt cho các nến M15 có `open_utc >= LO_utc` (khi biên Á đã đóng băng; loại bỏ hoàn toàn rủi ro look-ahead ở `07:00–08:00 UTC` mùa đông). (c) Nếu 1 nến M15 thỏa điều kiện quét cùng lúc 2 mức cùng chiều (vd `Asia_High` và `PDH`): chọn **1 mức ngoài cùng** (`max` cho Short, `min` cho Long; nếu bằng giá ưu tiên `PDH/PDL`), mở tối đa 1 lệnh, tiêu tốn quota của mức được chọn. (d) Nếu 1 nến M15 quét và reclaim cả 2 chiều đối nghịch trong cùng 1 bar → bỏ bar (`H2_BOTH_SIDES_SWEEP`).
- **Alternative resolution:** Chỉ kiểm tra `Close < swept_level` (không cần `> opposite_level`); cho phép mở 2 lệnh cùng lúc khi quét cả `Asia_High` và `PDH` trong 1 bar.
- **Quantitative impact:** Nếu bỏ qua rule đóng băng `LO` ở `07:00–08:00 UTC` mùa đông sẽ gây lỗi look-ahead nặng ở ô láng giềng `H2-G10` (một trong 5 láng giềng bắt buộc phải `E > 0`!).
- **Rationale:** Đảm bảo không look-ahead trên ô láng giềng `H2-G10` và giữ đúng giả thuyết "breakout thất bại quay lại trong biên".
- **Synthetic test case:** `R1-T18`, `R1-T20`, `R1-T21`, `R1-T22` — Reclaim xuyên đáy, bar `07:30Z` mùa đông, nến quét kép.
- **Expected result:** `Close < PDL` bị loại; `07:30Z` mùa đông không dùng mức Á; quét kép cùng chiều chỉ mở 1 lệnh ở mức ngoài cùng.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-011` — H2: vị thế mở chồng lấn (overlapping) & tiêu tốn quota ngày
- **Source reference:** `R1_SOURCE_PROGRAM` §3.3 ("Mỗi mức tối đa 1 vị thế/ngày; tối đa 2 vị thế/ngày").
- **Vấn đề chưa được xác định:** Khi vị thế H2 thứ nhất vẫn đang mở, nếu xuất hiện tín hiệu H2 hợp lệ ở một mức khác thì có được mở vị thế thứ hai song song (tổng rủi ro mở = `1.0%`) hay phải đợi vị thế thứ nhất đóng? Tín hiệu bị chặn bởi tin đỏ có làm mất lượt của mức đó không?
- **Recommended resolution:** (a) **Không cho phép chồng lấn (`max_concurrent_H2 = 1`)**: vị thế thứ 2 trong ngày chỉ được mở sau khi vị thế thứ 1 đã đóng (vẫn giữ trần `1/mức/ngày` và `2/ngày`). (b) Chỉ lệnh thực sự được gửi/khớp mới tiêu tốn quota của mức và ngày; tín hiệu bị bỏ qua do tin đỏ hoặc `LOT_BELOW_MIN` không tiêu tốn quota.
- **Alternative resolution:** Cho phép tối đa 2 vị thế mở song song trên các mức khác nhau (`max_concurrent_H2 = 2`, yêu cầu tài khoản Hedging khi mở ngược chiều).
- **Quantitative impact:** Trên `PDH/PDL` (baseline), hai cực cách xa nhau nên hầu hết lệnh thứ 1 đã đóng trước khi giá chạm cực kia; nhưng trên `H2-G10` (`PDH/PDL + Asia`), `Asia_High` và `PDH` thường nằm gần nhau — cho phép chồng lấn sẽ nhân đôi rủi ro `1.0%` cùng hướng trên một nhịp phá vỡ mạnh.
- **Rationale:** Giữ rủi ro mở tối đa nhất quán `0.5%` và đảm bảo tương thích tuyệt đối giữa Backtester Python và cả tài khoản Netting/Hedging MT5.
- **Synthetic test case:** `R1-T23` — Vị thế 1 Short `Asia_High` đang mở, 30 phút sau giá quét Short `PDH`.
- **Expected result:** Tín hiệu `PDH` bị bỏ qua vì đang có vị thế mở (`H2_POSITION_OPEN`); sau khi vị thế 1 đóng, tín hiệu mới tại `PDH` vẫn hợp lệ nếu chưa hết quota.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-012` — Nguồn lịch tin đỏ miễn phí, tiền tệ áp dụng, biên `±30 phút` & thiếu lịch
- **Source reference:** `R1_SOURCE_PROGRAM` §3.2 (`[LO, LO+3h]`), §3.3 (`±30 phút`), §5 (không chi phí).
- **Vấn đề chưa được xác định:** Chưa chốt nguồn lịch kinh tế lịch sử 2025–2026 (miễn phí), phạm vi tiền tệ ("tin đỏ" của `USD` hay mọi đồng tiền), tính chất biên `±30 phút`, và xử lý khi thiếu dữ liệu lịch.
- **Recommended resolution:** (a) Dùng dữ liệu lịch sử miễn phí đã đóng băng & băm SHA-256 (ưu tiên xuất từ **MQL5 Economic Calendar** tích hợp sẵn trong MT5, hoặc archive công khai ForexFactory có đối chiếu) lưu trong manifest trước khi chạy DEV. (b) Lọc các sự kiện **High-Impact ("Red") của `USD`** có timestamp cố định (FOMC, NFP, CPI, PPI, GDP, Retail Sales, ISM, Unemployment Claims, phát biểu Fed có lịch giờ cố định). (c) H2 chặn khi `t_signal_close` hoặc `t_entry` rơi vào đoạn đóng `[t_event - 30m, t_event + 30m]`; lệnh đã mở trước giờ tin không bị đóng ép. (d) **Fail-closed:** thiếu file lịch hoặc thiếu bất kỳ ngày giao dịch nào trong cửa sổ → trả `CALENDAR_MISSING` / `INVALID_FOR_GATE`.
- **Alternative resolution:** Lọc High-Impact của cả `USD` + `EUR` + `GBP` (làm tăng đáng kể số ngày H1 bị bỏ vào giờ London sáng vì tin UK/EU thường ra lúc 07:00–10:00 UTC!).
- **Quantitative impact:** Nếu lọc cả tin `EUR`/`GBP`, H1 có thể mất 30–40% số ngày giao dịch (có thể làm trượt ngưỡng `>= 150` vị thế/năm!). Với `USD` only, các tin đỏ Mỹ chủ yếu ra lúc `12:30–19:00 UTC` (tác động trực tiếp lên H2, ít chặn nhầm phiên mở cửa London của H1 trừ ngày có tin sớm).
- **Rationale:** XAUUSD định giá bằng USD và biến động mạnh nhất theo tin vĩ mô USD; giữ chi phí bằng 0 và dùng fail-closed bảo vệ kỷ luật preregistration.
- **Synthetic test case:** `R1-T29` — Tin đỏ `13:30:00Z`; kiểm tra `13:00:00Z`, `14:00:00Z`, `14:00:01Z`, và ngày thiếu lịch.
- **Expected result:** `13:00:00Z` và `14:00:00Z` bị chặn; `14:00:01Z` hợp lệ; thiếu lịch gây `INVALID_FOR_GATE`.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-013` — Xung đột ranh giới ngày ICT (`17:00 UTC`) với giờ thoát lệnh (`20:00 UTC`)
- **Source reference:** `R1_SOURCE_PROGRAM` §3.1, §3.2, §3.3.
- **Vấn đề chưa được xác định:** Nếu cửa sổ DEV/HOLDOUT cắt theo `00:00 Asia/Ho_Chi_Minh` (`17:00:00 UTC`), trong khi H1/H2 đều có Time Exit lúc `20:00:00 UTC`, thì vị thế mở trong ngày cuối cùng (`2025-12-31` ở DEV hoặc `2026-11-27` ở HOLDOUT) sẽ vẫn còn mở tại `end_utc = 17:00:00 UTC`!
- **Recommended resolution:** (a) Đầu kỳ bắt đầu ở trạng thái **flat** (`equity = 2,500 USD`, không mang lệnh hoặc pending từ warm-up). (b) Không nhận tín hiệu hoặc khớp lệnh mới tại `t >= end_utc`. (c) Vị thế đã mở hợp lệ trước `end_utc` nhưng chưa đóng tại `end_utc` → **đóng bắt buộc tại quote thực thi cuối cùng `< end_utc`** (`END_OF_WINDOW`); nếu thiếu quote → `INVALID_FOR_GATE`.
- **Alternative resolution:** Cắt ranh giới ngày lịch DEV/HOLDOUT theo **`00:00 UTC`** (hoặc nới riêng `end_utc` của lệnh đã mở trước `17:00Z` thêm 3 giờ tới `20:00Z` ngày cuối để mọi lệnh đều hoàn tất chu kỳ trong ngày `20:00 UTC`).
- **Quantitative impact:** Chỉ tác động tối đa 1–2 vị thế ở đúng ngày cuối cùng của DEV (`2025-12-31`) và HOLDOUT (`2026-11-27`), nhưng nếu không định nghĩa trước, Python và MT5 Strategy Tester (vốn cắt ngày Tester theo giờ server!) sẽ xử lý ngày cuối khác nhau!
- **Rationale:** Đóng cưỡng bức trước `end_utc` giữ tuyệt đối bất biến không đọc/giao dịch vượt `end_utc` và tái lập dễ dàng trên cả Python lẫn MT5.
- **Synthetic test case:** `R1-T30` — Lệnh mở lúc `2025-12-31T14:00:00Z`, chưa chạm SL/TP tại `2025-12-31T17:00:00Z`.
- **Expected result:** Đóng tại quote cuối `< 17:00:00Z` với mã `END_OF_WINDOW`.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-014` — Mẫu số rủi ro ban đầu (1R), công thức chỉ số & quy tắc `R=NA`
- **Source reference:** `R1_SOURCE_PROGRAM` §3.4–3.5; `docs/gates/GD1_POSTMORTEM.md` §1; `R1-DO-001`.
- **Vấn đề chưa được xác định:** (a) Dùng `Planned_Risk` hay `Actual_Filled_Risk` làm mẫu số `1R` (nhất là khi gap entry vượt qua hoặc sát SL)? (b) Nếu có vị thế `R = NA` ở sát ngưỡng `N = 150` thì loại bỏ âm thầm hay chặn cổng?
- **Recommended resolution:** (a) `Net_USD = Gross_Profit + Commission + Swap + Fee - Slippage_Model_USD`. (b) Mẫu số `1R` = **`Actual_Filled_Risk_USD`** (`|Entry_fill - SL_initial| * vol_filled * tick_val / tick_size`), **ngoại trừ trường hợp gap mở vượt qua hoặc bằng `SL_initial`** thì dùng `Planned_Risk_USD` (để `R` phản ánh đúng mức lỗ âm > `1R`, không bị chia 0 hay đảo dấu). (c) `PF = Sum(Net_USD > 0) / |Sum(Net_USD < 0)|`; `E = Mean(Net_R)`; `Winrate = Count(Net_R > 0) / N` (hòa = không thắng); `Max_DD_R` tính trên `cum_R` theo `exit_utc` (gộp cùng `exit_utc` trước khi cập nhật peak/trough). (d) **Quy tắc `R=NA`:** Bất kỳ vị thế hợp lệ nào trong cửa sổ có `R = NA` (thiếu SL, thiếu spec, risk `<= 0`) đều làm toàn bộ run nhận verdict **`INVALID_FOR_GATE`** (fail-closed, báo riêng `N_total` và `N_R_valid`).
- **Alternative resolution:** Dùng cố định `Planned_Risk_USD` (`0.5% equity` trước làm tròn lot) cho mọi lệnh; loại bỏ vị thế `R=NA` khỏi `E` nếu `N_R_valid >= 150`.
- **Quantitative impact:** Khi lot làm tròn xuống bước `0.01`, `Actual_Filled_Risk` có thể nhỏ hơn `0.5% equity` (vd `0.42%` thay vì `0.50%`), nên dùng `Actual_Filled_Risk` giữ đúng tỷ lệ hình học `TP = 2.0R` và khớp chuẩn với `GD1_POSTMORTEM.md` §1.
- **Rationale:** Nhất quán với chuẩn GĐ1 và ngăn tình trạng đạt `N >= 150` nhưng loại bỏ lệnh lỗi để nâng `E`.
- **Synthetic test case:** `R1-T33`, `R1-T36` — Tập `150` lệnh có `1` lệnh `R=NA`; lệnh thắng `2R`, thua `-1R`, hòa `0R`.
- **Expected result:** Run có `1` lệnh `R=NA` trả `INVALID_FOR_GATE`; tập `(+2, -1, 0)` trả `E = +1/3R`, `Winrate = 1/3`, `MaxDD = 1R`.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-015` — Cửa sổ lọc tin đỏ của biến thể lưới H1 `2h` và `4h`
- **Source reference:** `R1_SOURCE_PROGRAM` §3.2 ("bỏ ngày có tin đỏ trong `[LO, LO+3h]`"; lưới cửa sổ `∈ {2h, 3h, 4h}`).
- **Vấn đề chưa được xác định:** Với các ô lưới H1 dùng cửa sổ vào lệnh `2h` (`H1-G01, G04, G07, G10, G13, G16`) và `4h` (`H1-G03, G06, G09, G12, G15, G18`), khoảng kiểm tra tin đỏ có thay đổi thành `[LO, LO+2h]` và `[LO, LO+4h]` hay giữ nguyên cố định `[LO, LO+3h]`?
- **Recommended resolution:** **Co giãn theo cửa sổ của từng ô lưới: `[LO_utc, LO_utc + W]`** (ô `2h` dùng `[LO, LO+2h]`, ô `3h` dùng `[LO, LO+3h]`, ô `4h` dùng `[LO, LO+4h]`).
- **Alternative resolution:** Giữ cố định `[LO_utc, LO_utc + 3h]` cho toàn bộ 18 ô lưới H1.
- **Quantitative impact:** Nếu giữ cố định `[LO, LO+3h]`, ô `2h` (vốn đã hủy OCO lúc `LO+2h`) sẽ bị loại bỏ vô lý những ngày có tin lúc `LO+2h30`, còn ô `4h` sẽ lọt lưới tin đỏ lúc `LO+3h30` khi OCO vẫn đang treo! Với `USD` high-impact news (thường ra `12:30–14:00 UTC`), độ chênh ngày giao dịch rất nhỏ (chỉ ảnh hưởng các ngày có phát biểu/tin bất thường khung `10:00–12:00 UTC`).
- **Rationale:** Đúng bản chất kinh tế của bộ lọc: không treo pending breakout trong lúc tin đỏ nổ ra.
- **Synthetic test case:** `R1-T28` — Tin đỏ tại `LO + 2h30m` chạy trên `H1-G07 (2h)`, `H1-G08 (3h)`, `H1-G09 (4h)`.
- **Expected result:** `H1-G07 (2h)` vẫn đặt OCO; `H1-G08 (3h)` và `H1-G09 (4h)` bỏ ngày đó.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-016` — Gán vị thế vào tháng/quý, tháng rỗng & tie-break tháng tốt nhất
- **Source reference:** `R1_SOURCE_PROGRAM` §3.5; `docs/DECISIONS.md` `R1-DO-001`.
- **Vấn đề chưa được xác định:** `R1-DO-001` đã chốt chọn tháng tốt nhất HOLDOUT theo tổng `net R`, loại toàn bộ cohort và tính lại `E` trên cùng run. Chưa chốt: (a) key thời gian gán tháng/quý (`signal_utc` vs `exit_utc`, theo `Asia/Ho_Chi_Minh` vs `UTC`), (b) trạng thái tháng/quý có `0` lệnh, (c) tie-break khi 2 tháng bằng nhau tổng `net R`.
- **Recommended resolution:** (a) Gán toàn bộ vị thế vào **tháng/quý lịch theo `signal_utc` quy đổi sang `Asia/Ho_Chi_Minh`** (mọi partial/exit sau đó quy về cùng cohort tín hiệu). (b) Tháng/quý dương khi `Sum(Net_R) > 0`; tháng/quý có `0` vị thế (`empty`) là **không dương**. (c) Nếu 2 tháng đồng hạng tổng `net R` cao nhất: chọn tháng có tổng `Net_USD` cao hơn; nếu vẫn hòa, chọn tháng **sớm hơn**.
- **Alternative resolution:** Gán theo `exit_utc` ở `UTC`; tháng `0` lệnh tính là hòa hoặc loại khỏi mẫu số.
- **Quantitative impact:** Gán theo `signal_utc` ICT giữ nguyên toàn bộ ngày giao dịch `07:00–17:00 UTC` (tức `14:00–00:00 ICT`) và giờ thoát `20:00 UTC` (`03:00 ICT` hôm sau) trong cùng một tháng/quý tín hiệu (trừ nến H2 cuối `16:45–17:00 UTC` ngày cuối tháng rơi đúng `00:00 ICT` tháng sau).
- **Rationale:** Nhất quán với `GD1_POSTMORTEM.md` §5 ("Tháng xác định theo thời điểm đóng nến tín hiệu ở giờ Việt Nam").
- **Synthetic test case:** `R1-T31`, `R1-T32` — Hai tháng cùng `+3.2R` khác `Net_USD`; lệnh cuối tháng thoát lúc `20:00Z`.
- **Expected result:** Lệnh thoát `20:00Z` giữ nguyên trong tháng phát tín hiệu; tie-break chọn tháng có `Net_USD` cao hơn.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-017` — Ba tháng DEV cho Python–EA Parity & dung sai khớp lệnh/giá
- **Source reference:** `R1_SOURCE_PROGRAM` §3.4 ("đối chiếu Python với EA trên 3 tháng DEV: khớp ≥ 95%"); `R1-DO-001`.
- **Vấn đề chưa được xác định:** (a) Chọn 3 tháng DEV nào (khóa trước khi chạy DEV để tránh chọn cherry-pick)? (b) Ghép 1–1 theo khóa và dung sai nào? (c) Lệch giá/R sau khi ghép có ảnh hưởng tỷ lệ 95% không?
- **Recommended resolution:** (a) Khóa cứng **`2025-01`, `2025-02`, `2025-03`** (`Q1/2025` theo ICT) làm 3 tháng parity mặc định; chỉ dịch sang cụm 3 tháng liên tiếp sớm nhất kế tiếp nếu data manifest trước DEV chứng minh Q1 có tỷ lệ coverage `< 95%`. (b) Ghép tối đa 1–1 (bipartite min-time-delta) theo `(hypothesis_id, symbol, direction)` trong dung sai **`|signal_utc_py - signal_utc_ea| <= 1 giây`** (với H1, `signal_utc` = `LO_utc`; kiểm riêng `fill_utc`). (c) Sau khi ghép, kiểm dung sai mức giá Entry/SL/TP/Exit **`<= 1 tick_size`** (trên cùng dữ liệu broker) và **`|R_py - R_ea| <= 0.05R`**. Cổng parity yêu cầu đồng thời: `Recall >= 95%`, `Precision >= 95%`, **và** `>= 95%` số cặp ghép đạt dung sai giá & R.
- **Alternative resolution:** Chỉ kiểm `Recall/Precision >= 95%` theo thời gian/hướng; sai lệch giá chỉ ghi nhận log cảnh báo không chặn parity.
- **Quantitative impact:** Nếu Python và EA khớp `100%` tín hiệu nhưng lệch công thức ATR/SL/lot làm sai `R` trên 10% số lệnh, việc buộc kiểm thêm dung sai giá/R sẽ phát hiện lỗi port trước khi đốt lượt chạy duy nhất của HOLDOUT!
- **Rationale:** Phòng ngừa rủi ro "sai số thực thi ẩn sau khớp thời điểm" từng gặp ở GĐ0 (`01_BOI_CANH_DU_AN.md`).
- **Synthetic test case:** `R1-T35` — 20 vị thế, 19 cặp khớp thời gian nhưng 1 cặp lệch giá `5 ticks`.
- **Expected result:** Đúng `19/20 = 95%` cho phần ghép thời gian; tỷ lệ đạt giá/R `18/20 = 90%` sẽ cảnh báo/chặn tùy rule DO chọn.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

### `R1-AMB-018` — H1 Grid `SL = cạnh đối diện` & ranh giới lọc ATR D1
- **Source reference:** `R1_SOURCE_PROGRAM` §3.2 (`SL ∈ {giữa, cạnh đối diện}`; lọc `0.5×–2.0× ATR(D1,14)`).
- **Vấn đề chưa được xác định:** (a) Trong lưới H1, `SL = cạnh đối diện` đặt tại `Asia_Low` (cho Buy) / `Asia_High` (cho Sell), hay đặt tại `SellStop` (`Asia_Low - 0.05*Range`)? (b) Biên `0.5×` và `2.0×` là đóng `[0.5, 2.0]` hay mở `(0.5, 2.0)`?
- **Recommended resolution:** (a) `SL = cạnh đối diện` đặt tại chính **cạnh biên độ Á** (`Asia_Low` cho Buy, `Asia_High` cho Sell, làm tròn tick bảo thủ). (b) Lọc ngày giữ biên đóng **`0.5 * ATR_prev <= Asia_Range <= 2.0 * ATR_prev`** (vì nguồn ghi "Bỏ ngày có biên độ Á `< 0.5×` hoặc `> 2.0×`").
- **Alternative resolution:** Đặt SL cạnh đối diện tại mức entry đối diện (`± 0.05 * Range`).
- **Quantitative impact:** Chênh lệch độ rộng `1R` là `5%` (`1.05 * Range` vs `1.10 * Range`), làm đổi nhẹ mức `TP` (1.5R/2R/3R) của 9 ô lưới dùng `opposite_edge` (bao gồm láng giềng `H1-G11`).
- **Rationale:** Đúng nghĩa đen "cạnh đối diện" của biên độ phiên Á (`Asia_High/Asia_Low`) và phép phủ định trực tiếp của `< 0.5×` / `> 2.0×`.
- **Synthetic test case:** `R1-T06`, `R1-T14` — Kiểm tra biên `0.50` / `2.00` và `SL_opposite_edge` với `Asia=[2640, 2650]`.
- **Expected result:** `0.50` và `2.00` hợp lệ; Long BuyStop `2650.50` có `SL = 2640.00`, `1R = 10.50`.
- **Decision status:** `PROPOSED_FOR_DO_DECISION`

---

## 3. Kết quả xác minh bổ sung `A-SCOPE-F01` (Luồng A — Copilot)

Đối chiếu tài liệu thẩm quyền `docs/research/authority/R1_SOURCE_PROGRAM_2026-12-03.md` (§2) với đặc tả `docs/tasks/A-SPEC-001_RISK_JOURNAL_V1.md`, `docs/DECISIONS.md` và mã nguồn candidate `611cc0e078fcfbd2d6f91ae3af130eddfeed233d` (worktree `.claude/worktrees/gd0-r1-spread-tester-1b31fd`, **không chỉnh sửa bất kỳ dòng code nào**):

| Hạng mục | Yêu cầu tại `R1_SOURCE_PROGRAM` (§2) | Hiện trạng ở `A-SPEC-001` & candidate `611cc0e` | Bằng chứng nguồn gốc quyết định dẫn tới khác biệt |
|---|---|---|---|
| **1. Daily loss kill-switch** | **Dòng 37:** "Lỗ thực + lỗ thả nổi chạm ngưỡng (mặc định −2% equity) → EA đóng lệnh mới mở và cảnh báo; tuỳ chọn khóa đến hết ngày".<br>*(Lưu ý: chính **dòng 45** của nguồn cũng viết "(Copilot không đặt lệnh, chỉ cảnh báo/khóa)").* | - `Copilot.mq5:12`: ngưỡng tiền tệ cố định `InpDayLossLimit = 50.0` (không phải `-2% equity`).<br>- `CopilotCore.mqh:402, 494-501` (`CpDayPnl`, `CpEvalLock`): **chỉ tính realized PnL** từ deal trong ngày VN (`profit+comm+swap+fee`), **không tính lỗ thả nổi**.<br>- `Copilot.mq5:3, 243-267`: **không đóng lệnh mới mở** (không dùng `Trade`/gửi/đóng lệnh), chỉ khóa nút xác nhận kế hoạch trên panel (`CP_BTN_CONFIRM`) và lưu latch hết ngày VN. | 1. `docs/DECISIONS.md` (`R1-DEC-001`, dòng 128): bản gửi 03/12 ban đầu thiếu bảng "Phạm vi tối thiểu (v1)" nên Tech Lead tạm dùng `MANUAL_TRADING_RISK_JOURNAL.md` để soạn `A-SPEC-001`.<br>2. `docs/proposals/MANUAL_TRADING_RISK_JOURNAL.md` (dòng 8, 17): ghi rõ can thiệp/đóng vị thế và lỗ thả nổi cần quyết định riêng.<br>3. `docs/tasks/A-SPEC-001_RISK_JOURNAL_V1.md` (dòng 10, 16-19) & `docs/reviews/A-V1-001_TECH_LEAD_REVIEW.md` (G1/G2): khóa phạm vi v1 chỉ dùng realized PnL, không đóng lệnh.<br>4. `docs/DECISIONS.md` (`R1-DO-001`, dòng 141): xác nhận lại phạm vi khóa chỉ chặn xác nhận panel. |
| **2. News filter** | **Dòng 39:** "Lịch tin đỏ (nguồn miễn phí); ±30 phút cảnh báo khi PO mở lệnh \| Kiểm với lịch tuần". | - `CopilotIO.mqh:7, 70-88` (`CpLoadCalendar`): đọc file CSV local `copilot_calendar.csv` do PO nhập (`id,time_utc,label,before_min,after_min`).<br>- Không có kết nối nguồn lịch miễn phí tự động, không có cột/bộ lọc impact "tin đỏ".<br>- Khóa xác nhận panel trong `[t-before, t+after)` và cảnh báo khi trạng thái khóa bật (`Copilot.mq5:216`), **không** phát cảnh báo riêng khi PO tự mở lệnh trực tiếp ngoài panel trong giờ tin. | 1. `docs/proposals/MANUAL_TRADING_RISK_JOURNAL.md` (dòng 9): chọn lịch thủ công để tránh phụ thuộc dữ liệu ngoài/trả phí.<br>2. `docs/tasks/A-SPEC-001_RISK_JOURNAL_V1.md` (dòng 10, 18, 33): quy định danh sách local do PO nhập.<br>3. `docs/reviews/A-BUILD-001_OFFLINE_VERIFICATION.md` (§4, dòng 67) & `R1-DO-001` (dòng 141): xác nhận không có red-news feed tự động. |
| **3. Telegram reporting** | **Dòng 41:** "Telegram cuối ngày + cuối tuần: số lệnh, winrate, expectancy R, PF, DD, vi phạm quy tắc \| Báo cáo 2 tuần demo khớp nhật ký". | - `Copilot.mq5:15-18, 216-217` & `CopilotIO.mqh:341-379`: Telegram mặc định tắt (`InpTelegramOn=false`), chỉ gửi cảnh báo chuyển trạng thái khóa (`"Khoa Copilot: " + lk.reasons`).<br>- `CopilotCore.mqh:539-745` (`CpProcessJournal`): chỉ xuất file nhật ký `DEAL/POS/DAY/SUMMARY` (`unique, dup_skipped, trade_n, ledger_n, ledger_sum`), **chưa có** báo cáo cuối ngày + cuối tuần qua Telegram kèm winrate, expectancy R, PF, DD và số lần vi phạm quy tắc. | 1. `docs/proposals/MANUAL_TRADING_RISK_JOURNAL.md` (dòng 11, 17): tách riêng phần báo cáo hiệu suất & drawdown.<br>2. `docs/tasks/A-SPEC-001_RISK_JOURNAL_V1.md` (dòng 11-12): thu gọn Telegram ở v1 thành kênh cảnh báo chuyển trạng thái.<br>3. `docs/reviews/A-V1-001_TECH_LEAD_REVIEW.md` (G7–G10) & `A-BUILD-001` (§4, dòng 68): xác nhận Telegram chỉ là cảnh báo tùy chọn. |

*(Ghi chú thêm: mục "Giới hạn chuỗi thua" ở `R1_SOURCE_PROGRAM` §2 dòng 38 — N lệnh thua liên tiếp mặc định 3 — cũng chưa có trong `A-SPEC-001` v1 theo cùng nguyên nhân thiếu bảng ban đầu ở `R1-DEC-001`).*

### Đề xuất quyết định cho Luồng A (`A-SCOPE-DEC-001`)
- **Phương án khuyến nghị:** Giữ nguyên candidate `611cc0e` theo `A-SPEC-001` cho bước **PO compile/self-test và Demo Cổng A hiện tại** (không trì hoãn hoặc sửa source candidate `611cc0e` vì mâu thuẫn nội tại dòng 37 vs dòng 45 của nguồn về việc "EA đóng lệnh" cần PO chốt riêng); đồng thời mở backlog **`A-V1.1` / `A-V2`** cho: (1) báo cáo Telegram cuối ngày + cuối tuần (winrate, E, PF, DD, rule violations), (2) chuỗi thua liên tiếp, (3) định chuẩn `-2% equity` / lỗ thả nổi / hành động với lệnh mở ngoài panel theo quyết định PO.
- **Decision status:** `DO_PO_DECISION_REQUIRED`

---

## 4. Checklist phê duyệt dành cho Tech Lead & Decision Owner

1. Duyệt từng mục `R1-AMB-001` .. `R1-AMB-018` (chọn **Recommended** hoặc **Alternative**).
2. Xác nhận `A-SCOPE-DEC-001` cho Luồng A (giữ `611cc0e` chạy Demo Cổng A hay sửa scope trước).
3. Chỉ sau khi các mục trên được chốt trong `docs/DECISIONS.md`, mới cập nhật bản preregistration thành **`PREREG_LOCKED`**, commit khóa và mở `R1-DATA-001`.
