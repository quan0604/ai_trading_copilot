# Bàn giao GD0-DATA-003 — Real Data Readiness R3

- **Task ID:** GD0-DATA-003
- **Status:** READY FOR REVIEW
- **Workspace:** worktree `gd0-data-parity`
- **Environment:** Python 3.13, thư viện chuẩn; tất cả dữ liệu test là SYNTHETIC
- **Git remote:** `origin` — `https://github.com/quan0604/ai_trading_copilot.git`
- **Branch / PR:** `feature/gd0-data-parity` / PR [#3](https://github.com/quan0604/ai_trading_copilot/pull/3), giữ Draft
- **Base:** `4765926ff2b42bf54473a3d1406a2b969ca8b582`
- **Commit SHA:** PR HEAD của bản bàn giao; SHA chính xác nằm trong thông báo bàn giao (commit không thể chứa SHA của chính nó).
- **CI:** [parity-tests trên branch feature/gd0-data-parity](https://github.com/quan0604/ai_trading_copilot/actions/workflows/parity-tests.yml?query=branch%3Afeature%2Fgd0-data-parity). Kết quả exact-head được báo kèm liên kết run trong thông báo bàn giao.

Không có dữ liệu TradingView/MT5 thật được dùng hay commit. Unit test PASS chỉ xác minh parser và công cụ trên tình huống tổng hợp; không chứng minh hai feed thực tế tương đương. Pine và EA không được sửa. TradingView compile chưa được chạy trong task này, trạng thái **UNVERIFIED**.

## 1. Kết quả

| Hạng mục | Kết quả |
|---|---|
| D07 — `prev_x` BAR/CANDIDATE | Schema đổi từ bool sang `int` không âm; `0,1,2,3` nhận đúng kiểu số nguyên, `-1`, `1.5`, bool text, `NA` và text rác bị từ chối. Đối chiếu EA source v1.1 tại `f62335dcff4b37f6df8ed294125c03fc01ee790d`: `int PrevX(int i)`; serializer dùng `IntegerToString(PrevX(i))`. |
| D08 — Pine audit scope | SUMMARY không bị so bằng số POSITION/LEG nằm trong audit window. SUMMARY là bộ đếm toàn chart history; POSITION/LEG được liên hệ bằng pKey; record đóng sau `auditTo` được giữ nếu pKey thuộc cửa sổ. Trạng thái Pine start-state và khả năng log bị cắt luôn UNVERIFIED khi nguồn không chứng minh được. |
| Pine counter mapping | `rejectedOrders` ↔ `stRejected` / `NO_FILL`; `fillMismatches` ↔ `stMismatch` / actual entry lệch planned entry; `qtyMismatches` ↔ `stQtyMismatch` / `QTY_MISMATCH`. `SIZE_REJECT` được báo riêng, không nhập vào các bộ đếm trên. |
| EA 1.1 contract | Đối chiếu source/contract ở commit `f62335dcff4b37f6df8ed294125c03fc01ee790d`; kiểm đủ 9 KIND và header. Parser được chạy với fixture Pine v3.1.1 nguyên văn từ PR #1, commit `560ea74d137fc272e0183ffc496a7d82e9b5dcb5` (Git blob SHA của bản sao fixture: `9e5946ca6fa7d7e041f975fb08214b5908d4929e`). |
| Pine ↔ EA META | Fixture tổng hợp xác nhận giá trị CONFIG_ID, symbol token, M5, tester=1/PAPER, TV tick, quantity step, point value, FX, vốn, risk và slippage khớp. Provider/feed không có trường tương ứng trong EA META nên vẫn UNVERIFIED, cần so OHLC thật. |
| EA run completeness | Kiểm run ID, SUMMARY, end state, spread sample count với BAR, first/last processed time, warmup requested/received/status/range, indicator min index, EMA seed fractions, replay mode và trạng thái đầu kỳ. Gap được báo INFO; không có lịch session broker để tự kết luận gap rơi trong giờ giao dịch. |
| Feed comparator | Thêm `tools/feed_compare.py` và hướng dẫn tại `docs/guides/GD0-DATA-003_feed_compare.md`; test timestamp close UTC, coverage, OHLC median/p95, ATR14, EMA9/20, giao cắt, nến thiếu và giả thuyết lệch timezone. Không tự dịch timestamp hoặc xếp hạng broker. |
| Unit tests | **57/57 PASS** (41 test nền hiện có được giữ, cộng 16 regression R3). |
| Baseline | `sha256sum -c baseline/SHA256SUMS.txt` PASS; không sửa baseline, Pine, EA hoặc presets. |
| `CHANGELOG.md` | Không sửa. Lịch sử thay đổi riêng nằm tại mục 7. |

## 2. Schema Pine v3.1.1 cho Data Engineer

Nguồn chuẩn: Pine source và contract tại commit `560ea74d137fc272e0183ffc496a7d82e9b5dcb5`.

Đếm trường sau tiền tố `AUDIT2` gồm cả tên KIND:

- **META — 18 trường sau `AUDIT2`** (toàn dòng 19 cột): `META, version, tickerid, timeframe, timezone, currency, mintick, pointvalue, mincontract, qtyStep, riskPct, modelSlipTicks, extraStopPx, feeReserve, initialCapital, auditFrom, auditTo, CONFIG_ID`.
- **POSITION — 32 trường sau `AUDIT2`** (toàn dòng 33 cột): `POSITION, pKey, entryTime, exitTime, direction, signalClose, plannedEntry, actualEntry, initialSL, finalSL, TP1, runnerTP, plannedQty, filledQty, summedLegQty, riskCash, allInRiskCash, riskBudget, netPnL, R, summedLegProfit, summedLegFees, legCount, roomAtPlanR, roomAtFillR, plannedRiskATR, filledRiskATR, TP1Hit, noSplit, recovery, closedDelta, CONFIG_ID`.

- `ORDER` là nguồn xác định tín hiệu. `CANDIDATE` chỉ để chẩn đoán, không đếm thành tín hiệu/vị thế.
- `pKey` là timestamp đóng nến tín hiệu, Unix milliseconds UTC; `pBar` là chỉ số bar cục bộ của chart.
- Ghép `ORDER`, `FILL`, `LEG`, `POSITION` theo pKey. Một hoặc hai LEG không phải tín hiệu độc lập.
- SL/TP dự kiến được đọc từ ORDER; mục tiêu sau fill từ FILL; trạng thái mục tiêu/stop cuối từ POSITION; giá thoát thực tế từng leg từ LEG. Không thay mức dự kiến bằng giá fill hoặc giá cuối.
- `SUMMARY` là bộ đếm toàn chart history. ORDER/FILL/owned LEG/POSITION dùng pAudit được latch từ pKey trong `[auditFrom,auditTo)`; vì vậy position có thể đóng sau `auditTo` vẫn được log. Position đã mở trước `auditFrom` không có snapshot start-state để xác định đầy đủ từ Pine log.
- `RESEARCH_SUMMARY` và `SUMMARY` thiếu, GAP, record mồ côi, bộ đếm toàn-history không khớp log, hoặc export không có dấu chốt số dòng đều phải được nêu rõ; nếu không chứng minh được tính đầy đủ thì kết quả là UNVERIFIED, không tạo INVALID giả/PASS giả.

## 3. EA 1.1 — KIND và header được đối chiếu

Contract nguồn: `docs/contracts/mt5_audit_v11.md` tại commit `f62335dcff4b37f6df8ed294125c03fc01ee790d`. Các header dưới đây cũng được đóng băng thành kỳ vọng regression trong `tests/test_data003.py`.

| KIND | Header sau hai cột `config_id,run_id` |
|---|---|
| META | `key,value` |
| BAR | `bar_open_server,bar_close_utc_ms,open,high,low,close,ema_fast,ema_slow,ema_trend,atr,chop,cross_up,cross_dn,prev_x,session_ok,spread_pts` |
| CANDIDATE | `signal_close_utc_ms,bar_open_server,dir,result,reasons,close,ema_fast,ema_slow,atr,chop,sep_atr,risk_atr,ext_atr,prev_x,spread_pts` |
| SIGNAL | `signal_close_utc_ms,bar_open_server,signal_close_server,signal_close_vn,dir,mode,signal_close_price,entry_expected,entry_sim,sl_initial,tp1_expected,tp2_expected,risk_px,qty_total_tv,qty_tp1_tv,qty_run_tv,budget_tv,risk_cash_tv,unit_risk_tv,zone_level,atr,ema_fast,ema_slow,spread_pts,mt5_size_check` |
| LEG | `signal_close_utc_ms,leg,event_bar_close_utc_ms,why,fill,leg_R,expected_level,fill_kind` |
| SLMOVE | `signal_close_utc_ms,event_bar_close_utc_ms,old_sl,new_sl,ext_extreme` |
| POSITION | `signal_close_utc_ms,dir,mode,entry_sim,sl_initial,sl_final,tp1_expected,tp1_post_fill,tp1_fill,tp2_expected,tp2_post_fill,tp2_fill,tp1_hit,part_why,run_why,exit_bar_close_utc_ms,R,pnl_tv,equity_tv` |
| SIZE_REJECT | `event_bar_close_utc_ms,dir,qty_tv,dist_px,budget_tv,reason` |
| SUMMARY | `positions,win,loss,be,winrate_pct,sumR,net_tv,equity_tv,spread_n,spread_median_pts,spread_min_pts,spread_max_pts,spread_unit,end_state,stop_reason,first_processed_bar_utc_ms,last_processed_bar_utc_ms,processed_bars,skipped_bars,process_resets,data_gap_bars,max_data_gap_sec,data_missing_events,write_errors,run_complete,incomplete_reason` |

### Cross-contract META

Các cặp giá trị fixture SYNTHETIC được kiểm trực tiếp, không chỉ kiểm hiện diện key:

| Pine META/ORDER | EA META | Fixture A | Kết quả |
|---|---|---:|---|
| CONFIG_ID | `config_id` | `V31-A-20261127` | OK |
| `tickerid` symbol token | `symbol` | `OANDA:XAUUSD` / `XAUUSD` | Token khớp; provider OANDA chưa có trường đối ứng |
| `timeframe` | `period` | `5` / `M5` | OK |
| — | `tester`, `mode` | `1`, `PAPER` | OK |
| `mintick` | `tv_tick_size` | `0.01` | OK |
| `qtyStep` | `tv_qty_step` | `0.01` | OK |
| `pointvalue` | `tv_point_value` | `1` | OK |
| USD currency / `ORDER.FXRate` | `tv_fx_rate` | `1` | OK |
| `initialCapital` | `tv_initial_capital` | `2500` | OK |
| `riskPct` | `risk_pct` | `0.75` | OK |
| `modelSlipTicks` | `slip_ticks` | `5` | OK |
| `modelSlipTicks × mintick` | `tv_slip_px` | `0.05` | OK |

Các giá trị trên chỉ là fixture tổng hợp, không xác nhận PO đã nhập đúng Strategy Properties của lần chạy thật.

## 4. EA completeness và giới hạn

- `ProcessBar()` ghi BAR và thêm đúng một spread sample cho mỗi BAR sau `MinIdx`; do đó kiểm `SUMMARY.spread_n` với số BAR. `processed_bars` gồm cả replay warmup trước MinIdx nên có thể lớn hơn BAR count.
- SUMMARY thời gian đầu/cuối được so với BAR. `run_id` trong META phải khớp tên file; thiếu run ID/META/SUMMARY hoặc capture chưa hoàn chỉnh là UNVERIFIED.
- `end_state=OPEN_AT_STOP` được ghi nhận là vị thế mở khi dừng, không được tính như vị thế đã đóng.
- Warmup fields mô tả warmup và trạng thái bắt đầu của EA. `start_state_position=FLAT` / equity ban đầu không chứng minh Pine cũng FLAT tại auditFrom.
- Timestamp gap được liệt kê làm INFO. Không có lịch phiên broker trong CSV, vì vậy cuối tuần/ngày nghỉ hoặc đóng cửa không bị coi là lỗi; gap trong giờ mở cửa cần PO cung cấp calendar/evidence.
- Chưa có dữ liệu thật để tính coverage hoặc đưa ra nhận định feed. Feed identity của EA không có provider field trong contract 1.1.

## 5. Chạy feed comparison

Hướng dẫn nhận file, timezone, chart history và chạy công cụ tại [`GD0-DATA-003_feed_compare.md`](../guides/GD0-DATA-003_feed_compare.md). Tối thiểu cần một TradingView M5 OHLC CSV nguyên gốc và file EA BAR cùng symbol, cùng period, cùng khoảng thời gian. Nếu `time` không có offset, PO phải cung cấp timezone/UTC offset; không đoán timezone.

## 6. Kiểm thử và Git

- Unit test: `python -m unittest discover -s tests -v` — 57/57 PASS.
- Kiểm tra whitespace: `git diff --check` PASS.
- Baseline: `sha256sum -c baseline/SHA256SUMS.txt` PASS.
- Fixture PR #1: `git hash-object tests/fixtures/synthetic/pine_audit_v311_PR1_SYNTHETIC.txt` khớp Git blob `9e5946ca6fa7d7e041f975fb08214b5908d4929e` tại source commit.
- CI chạy cùng test và baseline SHA check; URL run exact-head được gửi trong thông báo bàn giao.
- Chỉ fixture SYNTHETIC được commit; file TradingView/MT5 thật, logs, exports và tài khoản không nằm trong Git.
- PR #3 giữ Draft, không merge, không force push, Auto-fix/auto-merge không bật.

## 7. Diff review và changelog riêng

### Thay đổi

- `tools/parity_schema.py`: phiên bản công cụ R3; `prev_x` BAR/CANDIDATE là integer không âm.
- `tools/parity_pine.py`: phân biệt SUMMARY global với record theo audit window; mapping đúng các bộ đếm; completeness thiếu bằng chứng hiển thị UNVERIFIED.
- `tools/parity_ea.py`: phân loại capture/warmup/run chưa chứng minh là UNVERIFIED; spread count/BAR, khoảng dữ liệu, trạng thái mở và gaps được báo theo semantics source.
- `tools/parity_contract.py`, `tools/parity.py`: tích hợp so giá trị cross-contract Pine/EA META.
- `tools/feed_compare.py`: tiện ích OHLC M5.
- `tests/`: giữ 41 test trước đó; cập nhật giả định thiếu completeness; thêm 16 regression R3.
- `tests/fixtures/synthetic/`: sửa SUMMARY fixture về đúng `rejectedOrders`; bổ sung EA META SYNTHETIC trong test helper cho cross-check/warmup; giữ fixture CSV EA hiện có và fixture Pine PR #1 nguyên văn.
- `docs/guides/GD0-DATA-003_feed_compare.md`, tài liệu handover này.

### Không đổi

- Pine v3.1.1, EA 1.1, baseline, JSON preset A/B và `CHANGELOG.md` dùng chung.
- Không sửa ORDER/FILL/LEG/POSITION hay logic giao dịch.

## 8. Blocker còn lại

1. **UNVERIFIED dữ liệu thật:** cần PO cung cấp TradingView OHLC M5 và EA BAR cùng cửa sổ, cùng symbol, cùng trạng thái đầu kỳ; chưa có kết luận feed/ATR/EMA/crossover thực tế.
2. **UNVERIFIED provider mapping:** Pine ghi provider/feed (`tickerid`), EA META 1.1 chỉ ghi symbol; cần so dữ liệu OHLC thực tế hoặc bổ sung evidence bên ngoài contract.
3. **UNVERIFIED Pine state trước auditFrom:** Pine không phát snapshot vị thế/equity tại auditFrom, vì vậy vị thế mở trước cửa sổ không đếm được từ log hiện có.
4. **UNVERIFIED export completeness Pine:** SUMMARY/research summary và các cảnh báo hỗ trợ phát hiện thiếu, nhưng không có sentinel chứng minh số dòng export đầy đủ; luôn báo trạng thái này.

Không có blocker kỹ thuật trong fixture/unit test. Những mục trên cần dữ liệu hoặc xác nhận PO/Tech Lead; không tự kết luận hay sửa Pine/EA trong task này.
