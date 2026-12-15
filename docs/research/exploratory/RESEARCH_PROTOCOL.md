# R1-EXP-001 — HistData XAUUSD Exploratory Research Protocol

**Authorization:** R1-DO-034 · **Priority:** P0
**Status:** `READY_FOR_REVIEW` · **Protocol version:** 1.1
**Repository:** `quan0604/ai_trading_copilot` · **Branch:** `research/r1-xauusd-quant-to-bot`
**Base HEAD:** `cf7df83410e48cd06b0f80bbaea3f88839c7e9c1`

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

P01 chỉ được tham khảo ở mức nguyên thủy: SHA-256, path safety, CSV streaming/parsing pattern, finite quote checks, row ordering/duplicate accounting và partition accounting sau khi tách source assumptions. Không gọi nguyên trạng `validate_dataset()`, `r1_mt5_data_export.py`, broker/session/calendar/cost authority, hoặc verdict R1. Không nới validator P01 để hợp thức hóa HistData.

## 3. Cửa sổ dữ liệu đề xuất

Acquisition tương lai chỉ sau khi protocol được review. Không tải full dataset trong task thiết kế này.

| Vai trò | Raw archive tháng | Cửa sổ danh nghĩa | Cách dùng |
|---|---|---|---|
| Acquisition | 2023-07 đến hết 2025-12 (30 archive tháng; raw archive boundaries) | 2023-07-01..2026-01-01 theo tháng nguồn | Thu 30 archive tháng một lần theo acquisition đã duyệt; không mở rộng lịch sử trong lúc xem kết quả. |
| Exploratory primary | 2024-01 đến hết 2025-12 (24 archive tháng; raw archive boundaries) | 2024-01-01..2026-01-01 theo tháng nguồn | Chạy baseline H1/H2 và sensitivity đã khóa; công bố cả hai năm, không gọi năm nào holdout. |
| Split mô tả cố định | 2024 calendar-year và 2025 calendar-year | Cắt sau khi áp từng timezone scenario | Đối chiếu độ ổn định theo thời gian; 2025 là replication-style descriptive slice, không xác nhận độc lập/PIT. |
| Warm-up | 2023-07 đến hết 2023-12 (6 archive tháng trước primary) | Dùng để tạo ít nhất 100 complete D1, 200 complete M15, prior close và feature state | Warm-up không tính metrics. Mỗi timezone scenario phải tự đạt ngưỡng trước khi primary được đánh giá. |

Nếu archive tháng nào không tải được miễn phí, ghi missing archive và đánh giá acceptance theo protocol; không chuyển sang nhà cung cấp khác, không retry qualification vô hạn. Trước acquisition xác nhận free flow và quyền nghiên cứu cá nhân theo FAQ hiện hành. Lưu raw bên ngoài repository. Query theo thời gian UTC chỉ lập sau crosswalk; archive tháng nguồn không đồng nhất với UTC month.

### Quy tắc coverage / missing data

- Thời gian lưu raw theo archive month; query UTC nửa mở `[start,end)` chỉ tạo ra sau khi áp crosswalk scenario. Không coi tên tháng archive là UTC partition.
- Tạo inventory theo ngày nguồn, tick count, first/last timestamp, status-file gaps và số quote từng giờ (theo mỗi crosswalk). Expected trading time chỉ dùng làm denominator nếu session calendar được đóng băng từ metadata/crosswalk được nêu; nếu không, công bố số ngày/giờ có dữ liệu, không gán phần trăm session coverage.
- Phân biệt `ARCHIVE_MISSING`, `DOWNLOAD_ERROR`, `PARSE_ERROR`, `PROVIDER_REPORTED_GAP`, `UNCLASSIFIED_GAP`, `MARKET_CLOSED_AUTHORITY`. Không gán gap thành market closure nếu không có authority độc lập. Không tạo tick/bar tổng hợp, forward-fill, hay nối qua gap.
- Dừng một ngày H1 nếu thiếu bar M5 trong range input; dừng bar/ngày H2 nếu thiếu quote tạo OHLC M15 hoặc boundary/ATR cần thiết. Không bỏ âm thầm ngày bất lợi; xuất danh sách `NOT_EVALUABLE` cùng lý do.
- Trước ngày đầu primary, từng timezone scenario phải có tối thiểu 100 D1 hoàn chỉnh và 200 M15 hoàn chỉnh, cùng `prevClose` hợp lệ của ngày giao dịch hoàn chỉnh liền trước. Bar complete khi archive coverage bao trọn interval theo source status/inventory, có quotes hợp lệ trong interval, không có provider-reported/unclassified gap giao cắt interval và không chứa DST ambiguity. Không dùng partial/synthetic bar. Thiếu ngưỡng hoặc `prevClose` thì scenario `WARMUP_INSUFFICIENT`, không tạo output chiến lược cho đến khi thỏa điều kiện trong acquisition window.
- `prevClose` là Bid close của D1 hoàn chỉnh gần nhất kết thúc tại mốc 17:00 `America/New_York` theo crosswalk đang xét; phải có source quote sequence/hash truy nguyên, timestamp trước evaluation start và không lấy từ ngày incomplete. Không dùng giá đóng cửa tương lai để lấp.
- Gaps ngắn: giữ quote theo thứ tự vật lý; không resample nội suy. Gaps qua trigger/SL/TP/time-exit: fill ở quote đầu tiên có thể thực thi theo bid/ask, ghi gap-through và adverse price-distance; nếu chronology không xác định được, đánh dấu ambiguous và không tự chọn kết quả tốt hơn.

## 4. Timezone và sensitivity scenarios khóa trước

HistData FAQ tuyên bố EST cố định UTC−5, nhưng qualification ghi nhận raw session-gap shifts không khớp một crosswalk xác nhận duy nhất; vì vậy giờ quote thực vẫn `UNKNOWN`. Chỉ giữ hai crosswalk không trùng nhau: metadata provider cố định UTC−5 và giả định timezone `America/New_York` có DST. Không thêm offset EDT hoặc ±1h toàn cục vì trùng một phần với hai giả định trên. Cả hai scenario đều giữ raw timestamp; không chọn theo PnL.

| ID | Crosswalk từ raw timestamp sang UTC | Diễn giải |
|---|---|---|
| `TZ-PROVIDER-EST` (primary) | Parse timestamp nguồn thành naive wall time rồi gắn offset cố định `−05:00`; UTC = wall time + 5h quanh năm | Diễn giải theo metadata HistData. Không áp DST. |
| `TZ-NEW-YORK` (sensitivity) | Parse naive wall time bằng IANA `America/New_York` với tzdb version/hash đóng băng; chuyển aware time sang UTC | Giả định nguồn ghi giờ Eastern có DST; không phải tuyên bố của HistData. |

### DST ambiguity và phép đổi xác định

Raw timestamp không mang offset/fold. Trong `TZ-NEW-YORK`, chuyển đổi dùng IANA tzdb version cụ thể trong run manifest: thử candidate offset qua UTC round-trip; một candidate là wall time hợp lệ bình thường, hai candidates là ambiguous, không candidate là nonexistent. Wall time trùng lặp khi kết thúc DST được gán `fold=0` (lần xuất hiện đầu tiên, DST offset); wall time không tồn tại khi bắt đầu DST được gán bằng offset trước transition. Conversion ghi `fold`, offset và cờ `ambiguous`/`nonexistent`; mọi row trong interval bị gắn cờ không được dùng tạo bars/trades, và ngày liên quan là `NOT_EVALUABLE` nếu có row trong interval. Không suy fold từ thứ tự/PnL. `TZ-PROVIDER-EST` không có DST ambiguity.

Phép đổi phải giữ row order nguồn, kiểm tra UTC monotonicity và collision sau chuyển đổi; timestamp UTC trùng không bị deduplicate. Từng row giữ `source_timestamp_text`, `source_row_seq`, `scenario_id`, offset, fold/ambiguity flag, tzdb version/hash và `timestamp_utc`. Crosswalk/config/tzdb không đổi giữa run. H1 London Open dùng `Europe/London` và tzdb đóng băng độc lập với timezone quote; H2 NY close theo quy tắc preregistration sau map. Nếu converted UTC đi ngược, tạo collision ngoài dự kiến hoặc không xác định fold, đánh dấu thời gian liên quan `NOT_EVALUABLE`, không sort để che lỗi.

Timezone sensitivity không xác nhận crosswalk thực. Mọi diễn giải theo London/NY là có điều kiện; raw-time spread/inter-arrival/quote diagnostics vẫn có thể báo riêng.

## 5. Hai track chiến lược, calendar và execution

### Baseline không calendar filter

Track `BASE-NO-NEWS` là baseline chính: thực thi đúng logic H1-G08/H2-G09 nhưng bỏ duy nhất điều kiện loại tin. Mọi quy tắc chiến lược còn lại, gồm phiên, range, ATR, entry/SL/TP, exit, gap, quota và giới hạn vị thế, theo [R1 Preregistration](../R1_PREREGISTRATION.md). Gắn cờ `news_filter=OFF`; không coi đây là bản baseline R1 và không so sánh trực tiếp với R1 có PIT calendar.

### Retrospective calendar sensitivity riêng

Track `CAL-RETRO` lấy lịch công khai hồi cứu có taxonomy USD High-Impact nếu nguồn có thể tải hợp lý, lưu provider/source/version/retrieval timestamp/hash/timezone/event timestamps và coverage. Chạy `BASE-NO-NEWS` và các biến thể có filter cạnh nhau trên cùng quote scenario, cùng execution assumptions. Dùng quy tắc cửa sổ H1 `[LO, LO+W]` và H2 quanh signal close/entry như preregistration; nếu taxonomy hoặc timestamp không rõ thì không áp event đó và đánh dấu calendar uncertainty.

Lịch được truy xuất hôm nay không có revision/known-at history đầy đủ, do đó `CAL-RETRO` **không PIT** và có thể phản ánh sửa đổi sau sự kiện. Không dùng nó để khẳng định tin đã biết lúc đó, không thay thế baseline không filter, không trừ lệnh hậu nghiệm từ ledger chính. Báo riêng coverage/missing days và kết quả sensitivity; không trì hoãn project chờ một nguồn lịch lý tưởng.

### Gaps, fills và price-distance accounting

- Dựng OHLC và indicator inputs (Asia range, PDH/PDL, ATR) từ **Bid ticks** đã map thời gian; mỗi bar dùng first/max/min/last Bid theo thứ tự quote trong half-open bar interval. Bar M5/M15/D1 chỉ complete khi interval đầy đủ theo schedule và không có missing quote/gap chưa giải quyết. Không trộn Ask vào OHLC.
- H1 pending triggers: BuyStop theo Ask, SellStop theo Bid; H2 market entry: Long Ask, Short Bid. Đóng Long theo Bid, Short theo Ask. Gap xuyên mức ghi fill ở quote khả dụng đầu tiên; không fill ở stop giả định khi không có quote.
- Dùng `Decimal` được parse trực tiếp từ text Bid/Ask; không qua binary float, không scale, không áp tick-size/price-digit rounding của broker. Nếu công thức preregistration yêu cầu `ceil_tick/floor_tick`, exploratory run dùng exact unrounded theoretical level và gắn `NO_TICK_GRID_APPROXIMATION`; đây là khác biệt mô hình được báo cáo, không tuyên bố parity với R1. Trigger/SL/TP tính từ exact Decimal source prices và hệ số preregistration. HistData không có tick size/contract authority nên đây là quote-price levels, không phải mức lệnh hợp lệ của broker.
- `planned_entry` là mức entry lý thuyết trước khớp (H1 stop level; H2 next-bar entry quote side khi order được phát hành). `planned_SL` lấy theo logic preregistration ở exact decimal. Khóa `planned_R_distance = abs(planned_entry − planned_SL)` ngay trước entry; R của mọi PnL/excursion dùng mẫu số này, không thay bằng actual gap fill distance. Lưu riêng `actual_entry`, `actual_SL_distance`, gap-through slippage và risk difference. Planned R là unit chuẩn hóa, không phải risk USD hay broker lot risk.
- Gaps không được nội suy, forward-fill hoặc đánh dấu market closure nếu thiếu authority. Trigger/SL/TP được đánh giá trên từng quote theo đúng Bid/Ask side. Sau gap, khớp ở quote đầu tiên quan sát được; ghi planned level, quote time/sequence, actual fill và adverse distance. Nếu dữ liệu không xác định thứ tự intrabar giữa SL/TP thì `AMBIGUOUS_EXECUTION` và không tạo một fill tùy ý; báo bound nếu hai kết quả có thể tính được.
- Spread đã phản ánh qua một lần trong giá entry/exit bid-ask. Không trừ spread lần nữa như fee. Tách ledger: mid-reference diagnostic, bid/ask quote-distance result, commission-equivalent stress và slippage stress. `R` sau stress là price-distance/R, không phải realized account return.
- Time exit dùng quote đầu tiên tại/sau mốc. Nếu không có quote đến cuối archive/window để đóng vị thế, run `INCOMPLETE_POSITION`, không force-close ở giá cuối nếu không có căn cứ. Báo vị thế mở qua ngày, duration và gap exposure.

### Khác biệt so với R1/broker execution

R1 giả định symbol/broker specification, tick size, tick value, contract multiplier, volume step, account currency, stop level, commission/swap, spread authority, venue session và broker tick execution. HistData không xác nhận các mục này. Vì vậy protocol này: (a) dùng Bid OHLC và Ask/Bid quote-side fills riêng; (b) không áp broker tick rounding, lot sizing, USD conversion hoặc stop-level validation; (c) không mô phỏng commission/swap thực, chỉ stress price-distance; (d) không tuyên bố HistData quote là quote/fill MT5; và (e) không dùng timezone/session scenario để thỏa điều kiện R1. Hành vi exact-price có thể khác broker do tick grid, spread, latency, slippage, rejection, partial fill và session.

## 6. Cost stress matrix

HistData chỉ cung cấp Bid/Ask, không có commission/swap/contract/tick-value authority cho venue triển khai. `OBSERVED-SPREAD` là baseline cost của feed, không phải phí đầy đủ. Đặt `source_month=m` theo tháng timestamp thô trong archive. Mọi spread reference dùng cho stress trong `m` lấy từ **tháng nguồn liền trước `m−1` đã hoàn tất** (median toàn bộ valid Ask−Bid của archive đó, cùng quote contract; nếu số mẫu chẵn, lấy trung bình exact-decimal của hai giá trị giữa); không dùng thống kê tháng đang chạy hay tháng tương lai. Tháng 2024-01 dùng 2023-12. Nếu tháng nguồn trước thiếu/không hợp lệ, cost stress đó là `COST_INPUT_MISSING`; không backfill từ tháng khác. Median bucket theo session không dùng trong ma trận chuẩn.

| Trục | Mức |
|---|---|
| Spread stress | Actual spread; `1.5×`; `2.0×` spread. Với quote `(Bid, Ask)`, giữ `Bid_stress = Bid` cố định và `Ask_stress = Bid + multiplier × (Ask−Bid)`. Không tăng Bid, không trừ spread lần nữa trong PnL. |
| Slippage | `0`; `0.25×`; `0.50×` median spread của tháng nguồn hoàn tất trước đó cho từng market/stop fill, áp bất lợi theo hướng giao dịch. TP limit không slippage trong ma trận chuẩn. |
| Commission-equivalent | `0`; `0.5×`; `1.0×` median spread của tháng nguồn hoàn tất trước đó round trip, trừ riêng dưới dạng price-distance, không quy thành USD. |

Để tránh Cartesian explosion, dùng one-factor-at-a-time quanh base và đúng một severe combined corner: (1) spread-only `1.5×`, `2×`; (2) slippage-only `0.25×`, `0.50×`; (3) commission-only `0.5×`, `1×`; (4) combined `spread 2× + slippage 0.50× + commission 1×`. Base actual spread/no extra fee luôn kèm theo. Mỗi stress dùng Bid cố định khi nới Ask; slippage/commission-equivalent là các khoản độc lập, không double-count spread. Không chạy tích Descartes mọi mức giữa mọi trục. Báo p50/p90/p95/p99 quote spread để mô tả, không dùng tail statistics để chọn cost multiplier. Cost stress không phải estimate broker fee hay assurance fill.

## 7. Ma trận chạy phân tầng

Thực hiện tầng sau khi tầng trước qua acceptance; không nhân chéo mọi yếu tố.

| Tier | Run set (mỗi H1/H2 riêng) | Mục đích / giới hạn |
|---|---|---|
| `T0` Data/logic QA | Cả hai timezone scenario; parser, warm-up, deterministic replay và fixtures | Chưa phát hành strategy metrics. |
| `T1` Baseline | `H1-G08`, `H2-G09`, không news, actual Bid/Ask, hai timezone scenarios | So sánh baseline theo timezone và năm, không calendar/cost combinations. |
| `T2` Fixed grid | 18 ô mỗi giả thuyết, chỉ `TZ-PROVIDER-EST`, no-news, actual Bid/Ask | Mô tả sensitivity tham số; không chọn ô thay baseline. |
| `T3` Cost stress | Chỉ H1-G08/H2-G09, `TZ-PROVIDER-EST`, no-news; one-factor plus severe corner theo §6 | Khóa cost sensitivity trên baseline, không áp grid×cost hay timezone×cost. |
| `T4` Calendar | Chỉ H1-G08/H2-G09, `TZ-PROVIDER-EST`, actual Bid/Ask; no-news đối chiếu với `CAL-RETRO` riêng | Lịch retrospective non-PIT; không kết hợp với grid hoặc timezone alternate. |

Tầng không được chạy tự động trọn Cartesian. Mọi run ghi `tier_id`, strategy/config, timezone, cost/calendar flags và run hash. Nếu cần mở rộng thêm chiều hoặc rerun sau khi thấy outcome, cần protocol amendment/quyền mới; không gộp hậu nghiệm.

## 8. Metrics và acceptance criteria

Tính riêng H1/H2, baseline/grid, timezone, calendar track, calendar year và cost scenario. Không chọn cấu hình bằng xếp hạng. Tối thiểu báo:

- Data: ticks/rows, quote errors, duplicates, non-monotonic rows, timestamps, active days/months, status-reported/unclassified gaps, hourly density, missing archives và evaluable/not-evaluable days.
- Quote: spread p50/p90/p95/p99/max theo năm/tháng/session; inter-arrival quantiles; spread khác biệt qua DST/timezone scenario.
- Strategy: signals/trades, fills, skip reasons, ambiguous execution, win rate, expectancy mean/median R, profit factor từ price-distance R wins/losses (nếu denominator > 0), cumulative R, max drawdown R, streaks, holding time, MFE/MAE và PnL-distance cost decomposition.
- Robustness: 2024 vs 2025 descriptive slices, timezone scenario deltas, no-news vs CAL-RETRO, toàn bộ cost cases T3 đã định trước, outcome bound với ambiguous fills, và số trades/coverage bị ảnh hưởng. Không gộp các scenario thành một con số duy nhất.

`READY_FOR_REVIEW` của protocol không phải strategy pass. Acceptance khi triển khai exploratory:

1. Có acquisition attempt cho toàn bộ 30 source-month; mỗi archive tải được có provenance/hash/member/status; mọi missing file, parse/quote/order/duplicate/gap issue được inventory đầy đủ. Thiếu archive được phản ánh vào evaluability, không che bằng nguồn thay thế.
2. Mỗi timezone scenario đạt tối thiểu 100 D1 complete, 200 M15 complete và valid prior `prevClose` trước primary; cách tính complete, timezone/tzdb hash và exclusions được ghi lại. Nếu không đạt, scenario không được phát hành là evaluable.
3. Bid OHLC, exact Decimal input/outputs, trigger side, planned R, fill/gap handling tái lập được; không áp broker tick rounding/contract semantics hoặc conversion sang USD/lot.
4. Chạy đúng T0–T4 đã khóa; không Cartesian ngoài bảng. Baseline no-news là ledger tham chiếu, CAL-RETRO là ledger riêng có source/hash/coverage và `RETROSPECTIVE_NON_PIT`.
5. Cost stress chỉ dùng median spread archive tháng trước hoàn tất; Ask nới trên Bid cố định, spread chỉ tính một lần. Missing prior-month spread được gắn `COST_INPUT_MISSING`.
6. Independent QA tái tính ledger/metrics và xác nhận completeness; không có ngưỡng PnL làm gate.
7. Không đọc/ghi R1 DEV/HOLDOUT; không sửa preregistration, production tooling hay baseline; raw không vào Git.

Không đặt mức N tối thiểu để “đạt chiến lược”. Nếu trades ít, báo thiếu lực mô tả. Không tối ưu tham số hoặc lưới để chọn candidate. Có thể trình bày lưới 18 ô chỉ như sensitivity theo cấu hình đã khóa; không dùng để chọn tham số tiếp theo.

## 9. Independent QA trước khi xem strategy results

QA phải độc lập với người viết adapter/engine và hoàn tất trước khi người phân tích mở performance ledger:

1. **Pre-result data QA:** reviewer lấy manifest và raw ngoài Git, xác minh hash/archive/member/status, tự kiểm mẫu ngẫu nhiên và parse invariants, đối chiếu report gap/coverage và timestamp scenarios. Reviewer ký hash input/config. Không phát hành PnL.
2. **Pre-result logic QA:** rà source diff; fixture cho DST fold/nonexistent time, fixed-offset mapping, UTC monotonicity/collision, missing/duplicate/out-of-order quotes, 100 D1/200 M15/prevClose boundaries, Bid-only OHLC, Decimal execution, planned R, gap-through, spread accounting với Bid cố định, cost previous-month lookup, calendar-boundary logic và state reset H1/H2. Dùng determinism/replay và negative fixtures; không dùng strategy outcome làm oracle.
3. Khóa strategy code, scenario matrix, cost matrix, metric formulas, seed và output schema bằng commit/config hash. Independent QA chạy sample replay và ledger reconciliation. Chỉ sau khi QA sign-off được ghi nhận mới phân tích aggregate strategy metrics.
4. QA sau-result tái tính metrics từ position ledger và kiểm scenario completeness, không phê duyệt hoặc biến exploratory result thành R1 gate.

## 10. Dừng và báo cáo

Dừng một scenario nếu nguồn/parser identity không khớp, hash thay đổi, timezone crosswalk không thể thực thi, dữ liệu cần thiết thiếu, hoặc ambiguous execution không được biểu diễn. Phần còn lại có thể chạy scenario khác nếu vẫn đúng protocol; công bố hạn chế thay vì lặp qualification không giới hạn. Kết quả đầu ra phải ghi rõ `EXPLORATORY_ONLY`, dataset/source/scenario IDs, commit/config/input hashes, exclusions, QA status và các giới hạn trên.

Roadmap, task IDs, dependencies và điểm dừng nằm trong [Implementation Plan](IMPLEMENTATION_PLAN.md). Task này chỉ bàn giao thiết kế; không acquire full dataset, backtest, xem R1 DEV/HOLDOUT, hay triển khai code.
