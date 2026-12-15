# R1-EXP-001 — HistData XAUUSD Exploratory Research Protocol

**Authorization:** R1-DO-033 · **Priority:** P0
**Status:** `READY_FOR_REVIEW` · **Protocol version:** 1.0
**Repository:** `quan0604/ai_trading_copilot` · **Branch:** `research/r1-xauusd-quant-to-bot`
**Base HEAD:** `f50a43b6138fce5377f162d7b63a0dacb1fd46d0`

## 1. Mục đích và giới hạn kết luận

Thiết kế một nhánh nghiên cứu exploratory độc lập dùng HistData XAUUSD Generic ASCII Tick để mô tả hành vi của đúng hai giả thuyết đã có: H1 (Asian Range London Breakout, baseline `H1-G08`) và H2 (Previous Day Liquidity Sweep, baseline `H2-G09`). Quy tắc tín hiệu, entry, SL/TP, quota và lưới 18 ô được tham chiếu nguyên trạng từ [R1 Preregistration](../R1_PREREGISTRATION.md); protocol này không sửa, thay thế hoặc mở lại preregistration.

Kết quả chỉ mô tả “cách H1/H2 hành xử trên chuỗi quote HistData theo các giả định đã nêu”. Không khẳng định lợi thế thống kê đã xác nhận, hiệu quả có thể giao dịch, khả năng khái quát sang broker/OANDA, hoặc hiệu quả sau phí broker thực. Không gọi bất kỳ phần nào là PIT, untouched, DEV, HOLDOUT hay xác nhận R1. Lịch tin hồi cứu là phép sensitivity riêng, không đại diện lịch đã biết tại thời điểm giao dịch.

Raw HistData chỉ được dùng trong phạm vi tải miễn phí/backtest cá nhân mà nhà cung cấp nêu; không commit hoặc tái phân phối raw. Quyền xuất bản raw/redistribution chưa rõ. Đây là bộ dữ liệu riêng, không thay thế R1 DATA/CALENDAR/COST/SYMBOL authority. Không dùng dữ liệu này để mở hoặc thỏa mãn R1 gates.

## 2. Nguồn, contract và giả định đầu vào

- Source: HistData `XAUUSD`, Generic ASCII Tick `DateTime,Bid,Ask,Volume`, tháng được tải qua free browser flow. Không dùng Dukascopy, terminal broker, hay feed khác để lấp gap.
- Dataset ID riêng: `HISTDATA-XAUUSD-ASCII-TICK-V1`; mỗi file/tháng lưu raw ZIP, status report và manifest ngoài Git. Manifest tối thiểu ghi URL/route, retrieval UTC, HTTP metadata, raw/member SHA-256, member names/size, parser/schema version, row count, min/max raw timestamp, lỗi parse/quote, duplicates, ordering và status report hash.
- Giữ nguyên `source_timestamp_text`, `source_row_seq`, Bid/Ask decimal chính xác và `source_volume_raw`. Volume 0 có nghĩa unavailable theo mô tả provider; chuẩn hóa volume ngữ nghĩa thành null. Không scale, round hoặc nội suy giá.
- `price_unit` là provisional; đơn vị USD/troy ounce chưa được HistData xác nhận trực tiếp. Mọi phân tích giá/chi phí ghi bằng **quote-price units**. Chỉ dùng nhãn USD/oz khi làm sensitivity có điều kiện, không ghi là xác nhận.
- Timestamp UTC là giả định scenario, không phải dữ kiện được xác minh độc lập. Tất cả scenario giữ timestamp nguồn và crosswalk ID cạnh thời gian đã ánh xạ; không ghi đè nguồn.
- HistData quotes là quote stream của provider, không được xem là executable fill tại MT5 hay broker cụ thể. Spread `Ask − Bid` là spread quan sát trong feed này.

P01 tái sử dụng ở mức nguyên thủy בלבד: SHA-256, path safety, CSV streaming/parsing pattern, finite quote checks, row ordering/duplicate accounting và partition accounting có thể làm mẫu sau khi được tách source assumptions. Không gọi nguyên trạng `validate_dataset()`, `r1_mt5_data_export.py`, broker/session/calendar/cost authority, hoặc verdict R1. Không nới validator P01 để hợp thức hóa HistData.

## 3. Cửa sổ dữ liệu đề xuất

Acquisition tương lai chỉ sau khi protocol được review. Không tải full dataset trong task thiết kế này.

| Vai trò | Raw archive tháng | Cửa sổ danh nghĩa | Cách dùng |
|---|---|---|---|
| Mẫu engineering | 2024-03, 2024-08, 2024-10, 2024-11, 2025-03, 2025-09, 2025-10, 2025-11 | Tám tháng đã có evidence trong pilot/qualification | Parse, DST-crosswalk và smoke QA; không báo performance tổng hợp như kết quả nghiên cứu. |
| Exploratory primary | 2024-01 đến hết 2025-12 (24 archive tháng; raw archive boundaries) | 2024-01-01..2026-01-01 theo tháng nguồn | Chạy baseline H1/H2 và sensitivity đã khóa; công bố cả hai năm, không gọi năm nào holdout. |
| Split mô tả cố định | 2024 calendar-year và 2025 calendar-year | Cắt sau khi áp từng timezone scenario | Đối chiếu độ ổn định theo thời gian; 2025 là replication-style descriptive slice, không xác nhận độc lập/PIT. |
| Warm-up | Tối thiểu 120 ngày lịch trước ngày bắt đầu phân tích; ưu tiên archive từ 2023-09 | Dùng để tạo D1/M15/ATR/PDH/PDL và trạng thái ngày trước | Warm-up không tính metrics. Nếu thiếu, đánh dấu các ngày đầu `NOT_EVALUABLE`; không lấp bằng synthetic bars. |

Phạm vi acquisition đề nghị là 2023-09..2025-12 (28 tháng) để warm-up cho primary 24 tháng và kiểm tra parser qua nhiều tháng. Nếu archive tháng nào không tải được miễn phí, ghi missing archive và quyết định phân tích theo coverage; không chuyển sang nhà cung cấp khác, không retry qualification vô hạn. Trước khi acquisition, xác nhận free flow còn hoạt động và quyền nghiên cứu cá nhân vẫn theo FAQ hiện hành. Lưu raw bên ngoài repository. Mọi timestamp-boundary kết quả phải được tính lại trong từng timezone scenario vì quy đổi có thể đẩy tick qua ngày/tháng.

### Quy tắc coverage / missing data

- Thời gian lưu raw theo archive month; query UTC nửa mở `[start,end)` chỉ tạo ra sau khi áp crosswalk scenario. Không coi tên tháng archive là UTC partition.
- Tạo inventory theo ngày nguồn, tick count, first/last timestamp, status-file gaps và số quote từng giờ (theo mỗi crosswalk). Expected trading time chỉ dùng làm denominator nếu session calendar được đóng băng từ metadata/crosswalk được nêu; nếu không, công bố số ngày/giờ có dữ liệu, không gán phần trăm session coverage.
- Phân biệt `ARCHIVE_MISSING`, `DOWNLOAD_ERROR`, `PARSE_ERROR`, `PROVIDER_REPORTED_GAP`, `UNCLASSIFIED_GAP`, `MARKET_CLOSED_AUTHORITY`. Không gán gap thành market closure nếu không có authority độc lập. Không tạo tick/bar tổng hợp, forward-fill, hay nối qua gap.
- Dừng một ngày H1 nếu thiếu bar M5 trong range input; dừng bar/ngày H2 nếu thiếu quote tạo OHLC M15 hoặc boundary/ATR cần thiết. Không bỏ âm thầm ngày bất lợi; xuất danh sách `NOT_EVALUABLE` cùng lý do.
- Gaps ngắn: giữ quote theo thứ tự vật lý; không resample nội suy. Gaps qua trigger/SL/TP/time-exit: fill ở quote đầu tiên có thể thực thi theo bid/ask, ghi gap-through và adverse price-distance; nếu chronology không xác định được, đánh dấu ambiguous và không tự chọn kết quả tốt hơn.

## 4. Timezone và sensitivity scenarios khóa trước

HistData FAQ tuyên bố EST cố định UTC−5, nhưng qualification ghi nhận raw session-gap shifts không khớp một crosswalk xác nhận duy nhất; vì vậy giờ quote thực vẫn `UNKNOWN`. Không chờ một vòng qualification hoàn hảo để lập nghiên cứu: chạy và báo mọi scenario dưới đây, giữ scenario tách biệt. Không chọn scenario tốt nhất theo PnL.

| ID | Crosswalk từ raw timestamp sang UTC | Diễn giải |
|---|---|---|
| `TZ-FIXED-EST` | Cộng 5 giờ quanh năm | Diễn giải đúng theo metadata provider (EST cố định). |
| `TZ-NEW-YORK` | Gán raw vào `America/New_York` bằng tzdb đã khóa và chuyển sang UTC | Giả định timestamp thực tuân DST miền Đông Hoa Kỳ; không phải tuyên bố của HistData. |
| `TZ-FIXED-EDT` | Cộng 4 giờ quanh năm | Stress offset mùa hè; không phải metadata provider. |
| `TZ-SHIFT-MINUS-1H` / `TZ-SHIFT-PLUS-1H` | `TZ-FIXED-EST` rồi dịch toàn bộ UTC −/+ 60 phút | Clock-error sensitivity; không phải phương án timezone được chứng minh. |

Ghi tzdb version, converter version và hash scenario config. So sánh chuyển đổi bằng timestamp raw, không chỉ đối chiếu giờ nghỉ; không hiệu chỉnh mapping từ trade outcome. Áp `Europe/London` theo IANA đã khóa để tính London Open H1 cho từng ngày; áp phiên H2 và ngày NY-close đúng logic preregistration sau khi map quote. Báo số ngày tín hiệu đổi, số bar chuyển cohort/ngày, warm-up thay đổi và metrics. Nếu timezone scenario khiến ngày/session signal khác, không gộp các ledger.

Timezone sensitivity không khẳng định có một UTC mapping đúng. Nếu không có crosswalk độc lập, mọi diễn giải theo đồng hồ London/NY là có điều kiện. Dùng raw-time-only diagnostics (spread, inter-arrival, quote validity) độc lập với timezone nếu scenario không thể hỗ trợ bar/session đủ tin cậy.

## 5. Hai track chiến lược, calendar và execution

### Baseline không calendar filter

Track `BASE-NO-NEWS` là baseline chính: thực thi đúng logic H1-G08/H2-G09 nhưng bỏ duy nhất điều kiện loại tin. Mọi quy tắc chiến lược còn lại, gồm phiên, range, ATR, entry/SL/TP, exit, gap, quota và giới hạn vị thế, theo [R1 Preregistration](../R1_PREREGISTRATION.md). Gắn cờ `news_filter=OFF`; không coi đây là bản baseline R1 và không so sánh trực tiếp với R1 có PIT calendar.

### Retrospective calendar sensitivity riêng

Track `CAL-RETRO` lấy lịch công khai hồi cứu có taxonomy USD High-Impact nếu nguồn có thể tải hợp lý, lưu provider/source/version/retrieval timestamp/hash/timezone/event timestamps và coverage. Chạy `BASE-NO-NEWS` và các biến thể có filter cạnh nhau trên cùng quote scenario, cùng execution assumptions. Dùng quy tắc cửa sổ H1 `[LO, LO+W]` và H2 quanh signal close/entry như preregistration; nếu taxonomy hoặc timestamp không rõ thì không áp event đó và đánh dấu calendar uncertainty.

Lịch được truy xuất hôm nay không có revision/known-at history đầy đủ, do đó `CAL-RETRO` **không PIT** và có thể phản ánh sửa đổi sau sự kiện. Không dùng nó để khẳng định tin đã biết lúc đó, không thay thế baseline không filter, không trừ lệnh hậu nghiệm từ ledger chính. Báo riêng coverage/missing days và kết quả sensitivity; không trì hoãn project chờ một nguồn lịch lý tưởng.

### Gaps, fills và price-distance accounting

- Tín hiệu bar-based dùng bar M5/M15 hình thành từ quote bid/ask; giá bar và ATR giữ quote-price units. Không bịa OHLC tại gap. Nếu thiếu quote cần phân giải thứ tự chạm SL/TP trong cùng bar hoặc qua gap, mark `AMBIGUOUS_EXECUTION`; báo cả count và bound trường hợp tốt/xấu nếu có thể tính xác định.
- H1 pending triggers: BuyStop theo Ask, SellStop theo Bid; H2 market entry: Long Ask, Short Bid. Đóng Long theo Bid, Short theo Ask. Gap xuyên mức ghi fill ở quote khả dụng đầu tiên; không fill ở stop giả định khi không có quote.
- `planned_R_distance = abs(planned_entry − planned_SL)`; actual adverse/favorable price excursion và realized result ghi theo quote-price units, đồng thời normalize bằng planned R distance thành `R`. Không chuyển sang USD PnL hoặc lot sizing do contract multiplier, tick value và account currency chưa được xác minh.
- Spread đã phản ánh một lần trong giá entry/exit bid-ask. Không trừ spread lần nữa như fee. Tách ledger: gross mid-reference distance (diagnostic), bid/ask executable quote-distance result, commission-equivalent stress và slippage stress. `R` netto sau stress là price-distance/R, không phải realized account return.
- Time exit dùng quote đầu tiên tại/sau mốc. Nếu không có quote đến cuối archive/window để đóng vị thế, run `INCOMPLETE_POSITION`, không force-close ở giá cuối nếu không có căn cứ. Báo vị thế mở qua ngày, duration và gap exposure.

## 6. Cost stress matrix

HistData chỉ cung cấp Bid/Ask, không có commission/swap/contract/tick-value authority cho venue triển khai. Báo riêng `OBSERVED-SPREAD` làm baseline cost trong feed, không gọi là phí giao dịch đầy đủ. Chạy ma trận cho mỗi timezone scenario và mỗi chiến lược, các hệ số được khóa trước khi nhìn metrics:

| Trục | Mức |
|---|---|
| Spread | spread quote thực tế; `1.5×`; `2.0×` spread (nhân spread trên mỗi quote dùng để khớp, không cộng khoản spread lần hai). |
| Slippage mỗi lần market/stop fill | `0`; `0.25×`; `0.50×` median spread của cùng archive-month, áp bất lợi theo hướng lệnh. TP limit không chịu slippage trong mức cơ sở; sensitivity riêng có thể thêm `0.25×` median spread. |
| Commission-equivalent | `0`; `0.5×`; `1.0×` median spread cho round trip, trừ dạng price-distance tại ledger, không quy thành USD. |

Median spread dùng tháng raw tương ứng và scenario-specific session/time bucket nếu đủ quote; nếu thiếu mẫu thì dùng median tháng, gắn cờ fallback. Nếu tháng thiếu hoặc spread không hợp lệ, không mượn thống kê tháng tương lai; gắn `COST_INPUT_MISSING` và loại khỏi sensitivity có cost đó. Ngoài grid này, báo p50/p90/p95/p99 spread và tail stress ở p95/p99 quote-spread. Không tối ưu hệ số dựa trên kết quả. Cost matrix là phép stress, không phải estimate broker fee hay assurance về fill.

## 7. Metrics và acceptance criteria

Tính riêng H1/H2, baseline/grid, timezone, calendar track, calendar year và cost scenario. Không chọn cấu hình bằng xếp hạng. Tối thiểu báo:

- Data: ticks/rows, quote errors, duplicates, non-monotonic rows, timestamps, active days/months, status-reported/unclassified gaps, hourly density, missing archives và evaluable/not-evaluable days.
- Quote: spread p50/p90/p95/p99/max theo năm/tháng/session; inter-arrival quantiles; spread khác biệt qua DST/timezone scenario.
- Strategy: signals/trades, fills, skip reasons, ambiguous execution, win rate, expectancy mean/median R, profit factor từ price-distance R wins/losses (nếu denominator > 0), cumulative R, max drawdown R, streaks, holding time, MFE/MAE và PnL-distance cost decomposition.
- Robustness: 2024 vs 2025 descriptive slices, timezone scenario deltas, no-news vs CAL-RETRO, full cost stress surface, outcome bound với ambiguous fills, và số trades/coverage bị ảnh hưởng. Không gộp các scenario thành một con số duy nhất.

`READY_FOR_REVIEW` của protocol không phải strategy pass. Acceptance khi triển khai exploratory:

1. Từng raw archive có hash/member/status provenance; parser tái lập được, quote validity/order/duplicate/gap counters đầy đủ; không có lỗi bị nuốt.
2. Cả năm timezone scenarios được chạy hoặc từng scenario bị đánh dấu cụ thể `NOT_RUN` với lý do kỹ thuật; không tự loại scenario vì kết quả kém.
3. Baseline không news filter là ledger tham chiếu; calendar sensitivity là ledger riêng, đầy đủ source/hash/coverage và nhãn `RETROSPECTIVE_NON_PIT`.
4. Tất cả metrics được tái tính từ ledger độc lập; cost components không double-count spread; không có chuyển USD/lot.
5. Kết quả 2024/2025 và sensitivity được báo đầy đủ, có CI/bootstrap chỉ nếu protocol thống kê và seed được khóa trước khi xem ledger. Không có ngưỡng PnL nào dùng làm cổng GO/NO-GO.
6. Không đọc/ghi R1 DEV/HOLDOUT; không sửa preregistration, production tooling hay baseline; raw không vào Git.

Không đặt mức N tối thiểu để “đạt chiến lược”. Nếu trades ít, báo thiếu lực mô tả. Không tối ưu tham số hoặc lưới để chọn candidate. Có thể trình bày lưới 18 ô chỉ như sensitivity theo cấu hình đã khóa; không dùng để chọn tham số tiếp theo.

## 8. Independent QA trước khi xem strategy results

QA phải độc lập với người viết adapter/engine và hoàn tất trước khi người phân tích mở performance ledger:

1. **Pre-result data QA:** reviewer lấy manifest và raw ngoài Git, xác minh hash/archive/member/status, tự kiểm mẫu ngẫu nhiên và parse invariants, đối chiếu report gap/coverage và timestamp scenarios. Reviewer ký hash input/config. Không phát hành PnL.
2. **Pre-result logic QA:** rà source diff, synthetic fixtures cho timezone transitions, missing/duplicate/out-of-order quotes, gap-through entry/exit, spread accounting, ambiguous bar path, calendar-boundary logic, warm-up, state reset H1/H2. Dùng kiểm thử determinism/replay và negative fixtures; không dùng strategy outcome làm oracle.
3. Khóa strategy code, scenario matrix, cost matrix, metric formulas, seed và output schema bằng commit/config hash. Independent QA chạy sample replay và ledger reconciliation. Chỉ sau khi QA sign-off được ghi nhận mới phân tích aggregate strategy metrics.
4. QA sau-result tái tính metrics từ position ledger và kiểm scenario completeness, không phê duyệt hoặc biến exploratory result thành R1 gate.

## 9. Dừng và báo cáo

Dừng một scenario nếu nguồn/parser identity không khớp, hash thay đổi, timezone crosswalk không thể thực thi, dữ liệu cần thiết thiếu, hoặc ambiguous execution không được biểu diễn. Phần còn lại có thể chạy scenario khác nếu vẫn đúng protocol; công bố hạn chế thay vì lặp qualification không giới hạn. Kết quả đầu ra phải ghi rõ `EXPLORATORY_ONLY`, dataset/source/scenario IDs, commit/config/input hashes, exclusions, QA status và các giới hạn trên.

Roadmap, task IDs, dependencies và điểm dừng nằm trong [Implementation Plan](IMPLEMENTATION_PLAN.md). Task này chỉ bàn giao thiết kế; không acquire full dataset, backtest, xem R1 DEV/HOLDOUT, hay triển khai code.
