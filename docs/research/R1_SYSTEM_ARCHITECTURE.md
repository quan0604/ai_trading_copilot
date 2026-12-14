# R1 • Kiến trúc nghiên cứu local

**Thiết kế đề xuất, chưa triển khai.** [Kế hoạch](R1_MASTER_IMPLEMENTATION_PLAN.md) · [Task](R1_TASK_BREAKDOWN.md) · [Đặc tả ưu tiên](R1_PREREGISTRATION.md)

Tại 5f86574 chỉ có exporter, validator, calendar script và test data. src/ còn là placeholder. Giữ Python CLI, standard library, pytest, CSV/Gzip và JSON local. Không thêm server, dashboard hoặc dịch vụ trả phí. Không tạo sẵn cây module rỗng.

## Tổng thể

```mermaid
flowchart LR
 A[MT5 Demo] --> B[Data QA]
 B --> C{DO duyệt}
 C -->|Đạt| D[Python DEV]
 D --> E{DEV Gate}
 E -->|Đạt| F[EA và parity]
 F --> G[HOLDOUT]
 G --> H[Demo]
```

## Pipeline dữ liệu

```mermaid
flowchart LR
 A[Ticks hoặc M1] --> B[Raw partitions]
 B --> C[Hash và số dòng]
 C --> D[UTC và phiên]
 E[Lịch biết trước] --> F[Authority]
 G[Phí và contract] --> F
 D --> F
 F --> H[Snapshot đã khóa]
```

**Hợp đồng đầu vào.** DatasetIdentity chứa dataset_id, schema_version, broker, server, symbol, mode, start_utc, end_utc, timestamp_basis và hash của mapping, tzdb, session, calendar, cost, symbol, partition manifest, exporter commit. Mỗi partition có khoảng nửa mở, đường dẫn tương đối, trạng thái, SHA-256, số dòng fetch/filter/write/readback và lỗi. Lưu raw dưới data/, báo cáo dưới reports/, chỉ bản tổng hợp đã ẩn danh được công khai. Thay identity tạo snapshot mới. Không ghi đè partition đã xác minh.

Tick giữ raw_ts_ms, utc_ts_ms, seq_idx, bid, ask, flags, volume, partition_id. Bar giữ timeframe, open_utc, close_utc, Bid OHLC, completeness và nguồn. CalendarEvent giữ event_id, occurrence_id, currency, impact, scheduled_utc, known_at_utc, time_mode, timestamp_basis, source và snapshot hash. Mỗi known_at phải có chứng cứ. Export hiện tại không tự chứng minh thời điểm biết lịch trong quá khứ.

## Ranh giới 17 lớp

Đường dẫn tương đối từ src/r1/ trừ tools và MQL5. Cột đầu vào xác định dependency. Mỗi lớp mới dùng fixture tổng hợp, sau đó kiểm tích hợp qua đầu ra kế tiếp.

| Lớp | Module và tái sử dụng | Đầu vào → đầu ra | Bất biến, lỗi và kiểm thử |
|---|---|---|---|
| 01 | tools/r1_mt5_data_export.py và tools/mql5/R1_ExportEconomicCalendar.mq5, sửa | Demo → raw | Chặn sai identity, thử timeout, empty, file ghi dở |
| 02 | data/manifest.py, tách từ tooling sau duyệt | raw → partition manifest | Bất biến, test resume sai hash/bounds |
| 03 | data/normalization.py, thay mapping dùng chung | raw → Tick/Bar UTC | Không đổi offset hai lần, test fold, biên ngày |
| 04 | tools/r1_data_validator.py và data/authority.py, sửa rồi tách | manifests → ValidationReport | Thiếu bằng chứng chặn READY, test sparse và tamper |
| 05 | market/sessions.py, calendar.py, mới | UTC và lịch → session/known events | Test DST, early close, tin bị sửa |
| 06 | market/bars.py, features.py, mới | stream → closed bars và features | Cấm future access, test seed, Sunday stub |
| 07 | strategies/h1.py, h2.py, mới | snapshot và state → decision | Không tự fill, test biên và quota |
| 08 | execution/simulator.py, ticks.py, m1_paths.py, mới | intent và quotes → fills/cancel | Test gap, OCO, expiry, hidden reversal |
| 09 | execution/sizing.py, costs.py, kiểm lại phép tính GĐ1 | intent, equity, spec → volume và phí | Không ép lot, test step và double cost |
| 10 | accounting/ledger.py, tham khảo gd1_audit | fills và phí → positions | Đối chiếu từng deal, test partial fill và R=NA |
| 11 | accounting/metrics.py, mới | ledger → metrics | Test zero loss, empty period, best month |
| 12 | research/runner.py và tools/r1_research.py, mới | snapshot và config → run | Chặn ngoài DEV, test replay cùng fingerprint |
| 13 | research/grid.py, mới | configs/r1/h1_grid.json hoặc h2_grid.json → 18 cell | Kiểm UUID/config duy nhất, đảo thứ tự chạy |
| 14 | research/gates.py, reporting.py, mới | metrics và evidence → recommendation | Test ngưỡng chính xác, tách invalid và fail |
| 15 | src/mql5/R1/Common và H1 hoặc H2, port có điều kiện | approved baseline → audit EA | Tester/Demo guard, PO compile, test restart |
| 16 | parity/matching.py, reconciliation.py và tools/r1_parity.py | hai ledger → pairs và differences | Xem matcher cũ, test ghép cạnh tranh và denominator |
| 17 | forward/monitoring.py, mới | Demo history → incident và forward summary | Test outage, restart, trùng deal và tách giả thuyết |

Ref b433394 có parity_match, feed_inspector và tick_inventory, chưa thấy spread_diag_join tại ref đó. Ref ac86e68 có gd1_audit. Xác minh snapshot, schema, fixture và quyền chuyển trước khi dùng. Không nhập logic EMA hoặc phụ thuộc candidate Copilot.

## Luồng dữ liệu nghiên cứu

```mermaid
flowchart LR
 A[Reader streaming] --> B[Session clock]
 B --> C[Closed bars]
 C --> D[ATR và levels]
 D --> E[MarketSnapshot]
 F[Calendar as of] --> E
```

UTC là trục thời gian. Ghim phiên bản IANA và mapping server theo hiệu lực. Đối chiếu [Python ticks](https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py), [Python rates](https://www.mql5.com/en/docs/python_metatrader5/mt5copyratesrange_py) dùng UTC với [Calendar](https://www.mql5.com/en/docs/calendar/calendarvaluehistory) dùng giờ server. Không suy UTC từ [TimeGMT trong Tester](https://www.mql5.com/en/docs/dateandtime/timegmt). Dùng [calendar cache](https://www.mql5.com/en/book/advanced/calendar/calendar_cache_tester) cùng SHA trên hai nền tảng.

Chỉ cung cấp bar close_utc ≤ decision_utc. Wilder RMA(14) seed SMA của 14 TR hoàn chỉnh, sau đó (13 × ATR trước + TR)/14. D1 theo 17:00 America/New_York, gộp Chủ nhật. Khóa prevClose, nguồn và điểm seed. Không forward-fill outage. Thiếu bar Á ngoài lịch nghỉ ghi ASIA_RANGE_INCOMPLETE.

## Strategy và execution

```mermaid
flowchart LR
 S[MarketSnapshot] --> A[H1]
 S --> B[H2]
 A --> I[OrderIntent hoặc skip]
 B --> I
 I --> R[Sizing]
 R --> X[Execution]
 X --> L[Ledger]
```

MarketSnapshot chỉ chứa decision_utc, closed_bars, available_features, known_calendar, session_state, executable_quote. OrderIntent mang hypothesis_id, config_id, signal_identity, signal_utc, direction, type, planned_entry, initial_sl, initial_tp, expiry_utc, oco_group, level_identity. Mỗi strategy có state riêng. Không nhận reader hay PnL tương lai.

- **H1-G08** theo §3.1. LO 08:00 Europe/London. M5 [00:00 UTC, LO), range trong [0,5, 2,0] × ATR D1 trước. Tin USD High tại [LO, LO+W] chặn ngày. BuyStop/SellStop ngoài biên 0,05 × range, SL midpoint, TP 2R từ planned entry. Hết hạn tại LO+3h, tối đa một vị thế/ngày. Grid TP 1,5/2/3R × midpoint/opposite edge × 2/3/4h, cửa sổ tin đổi theo W.
- **H2-G09** theo §3.2. 40 bar M15 mở 07:00–16:45 UTC. Short khi High > Level + δ × ATR[i] và Close < Level, Long đối xứng nghiêm ngặt. Không lọc full-range. Market tại mở nến kế tiếp, không trì hoãn. SL ngoài cực trị 0,10 × ATR[i], TP 2R. Chặn cả close và entry trong ±30 phút kể cả biên của tin USD High. Grid TP 1,5/2/3R × δ 0,05/0,10/0,20 (baseline 0,10) × PDH/PDL hoặc thêm Á khi open ≥ LO. Chọn mức ngoài cùng, hòa ưu tiên PDH/PDL, hết quota bỏ, hai hướng bỏ. Tối đa một mở, một/mức/ngày, hai/ngày UTC. Chỉ trừ quota khi fill, không xếp hàng.

## Xử lý sự kiện

```mermaid
flowchart TD
 A[Event và sequence] --> B[Kiểm biên và đóng bar]
 B --> C[Expiry và state hiện hữu]
 C --> D[Decision và risk]
 D --> E{Mode}
 E -->|Ticks| F[Quote theo nguồn]
 E -->|M1| G[Paths khả thi]
 F --> H[Fill hoặc reject]
 G --> H
 H --> I[Ledger và state mới]
```

Thứ tự trên là đề xuất. Sự kiện trùng thời điểm còn mơ hồ phải trình DO trước DEV. Quote cùng mili giây giữ nguyên seq_idx. Long vào Ask ra Bid, Short vào Bid ra Ask. Buy trigger Ask ≥ stop, Sell trigger Bid ≤ stop. Fill đầu hủy sibling, dual trigger không rõ thứ tự ghi ambiguity và xử lý bảo thủ. H1 gap LO dùng quote thực thi, ghi vượt budget. H2 Long cần Ask > SL và Bid chưa chạm SL, Short cần Bid < SL và Ask chưa chạm SL, kiểm stops_level. Vi phạm ghi ENTRY_INVALIDATED_BY_GAP. Gap xuyên SL sau khi mở dùng quote thực tế.

Thoát ở quote hợp lệ đầu tiên từ 20:00 UTC hoặc trong phút cuối trước phiên đóng sớm đã biết. Không dùng hồi tố quote cuối, còn mở do outage cuối kỳ thì INVALID_FOR_GATE. Giá thực thi theo bước tick, tiền/lot dùng Decimal, khóa rounding theo §3 và golden vectors trước port. Floor lot theo vol_step, kiểm min/max, tick size, stops_level và contract. Không ép lot tối thiểu. Đối chiếu OrderCalcProfit.

M1 dựng Ask = Bid + median spread tick 2026 theo UTC hour × 1,25. Thiếu đại diện hoặc dưới 30 mẫu giờ cần thực thi trả SPREAD_DATA_INSUFFICIENT. Không trừ spread lần nữa. Chỉ M1 hạch toán 0,02 × Initial_Risk_USD mỗi Stop/Market fill, Limit TP bằng 0, không dịch giá. So O-H-L-C và O-L-H-C cùng đường entry → SL khả thi ẩn. So nhánh còn mở bằng thanh lý Bid/Ask cuối nến, lấy net R thấp nhất, hòa ưu tiên đã đóng SL. Báo số và tỷ lệ M1_PATH_AMBIGUOUS, M1_OCO_DUAL_TRIGGER.

## Vòng đời thí nghiệm

```mermaid
flowchart LR
 A[Input hashes] --> B[Run riêng từng config]
 B --> C[Ledger]
 C --> D[Metrics]
 D --> E[QA tính lại]
 E --> F[TL xét gate]
```

Hợp đồng Python dự kiến trong contracts.py, giữ CLI dữ liệu hiện hữu trừ cờ PIT không an toàn.

```python
def validate_dataset(dataset: DatasetIdentity, authority: AuthorityBundle) -> ValidationReport: ...
def build_market_snapshot(decision_utc: datetime, state: MarketState) -> MarketSnapshot: ...
def evaluate_strategy(snapshot: MarketSnapshot, state: StrategyState, config: StrategyConfig) -> StrategyDecision: ...
def calculate_size(intent: OrderIntent, equity: Decimal, symbol: SymbolSpecification) -> SizingDecision: ...
def process_event(state: ExecutionState, event: MarketEvent, model: ExecutionModel) -> ExecutionResult: ...
def reconcile_positions(events: Iterable[LedgerEvent]) -> PositionLedger: ...
def calculate_metrics(ledger: PositionLedger, period: ResearchPeriod) -> ResearchMetrics: ...
def evaluate_gate(evidence: GateEvidence) -> GateRecommendation: ...
```

PositionRecord giữ run/config/hypothesis ID, signal identity và giờ, entry/exit UTC, hướng, volume, giá kế hoạch/thực tế, SL/TP ban đầu, exit reason, planned/actual risk, gross, commission, swap, fee, slippage, Net_USD, Net_R, equity trước/sau, flags và nguồn. Initial_Risk_USD dựa trên khoảng cách entry thực bình quân theo volume tới SL ban đầu × volume thực × contract quy USD. Net_USD = Gross + Commission + Swap + Fee − Modeled_Slippage theo đúng dấu. Net_R = Net_USD / Initial_Risk_USD. Thiếu SL/spec hoặc mẫu số không dương thì R=NA và run invalid.

RunManifest giữ RUN_ID, experiment, CONFIG_ID, hypothesis, commit, versions, mode, UTC bounds, vốn/risk, SHA đặc tả, dataset, lịch, phí, spec, ledger và metrics. Khác input tạo run mới. So replay theo nội dung chuẩn hóa tách thời điểm ghi báo cáo. CLI dự kiến r1_research.py có validate, synthetic, baseline, grid, report. Không cho Python chạy HOLDOUT.

## Đối chiếu Python–EA

```mermaid
flowchart LR
 A[Python baseline] --> C[Kiểm input tương đương]
 B[EA baseline] --> C
 C --> D[Ghép một một]
 D --> E[Unmatched và lệch fill]
 E --> F[Ba tỷ lệ parity]
```

Ghép maximum cardinality cùng hypothesis, symbol, direction và signal_identity, |Δt signal| ≤ 1 giây. Đề xuất hòa chọn tổng lệch thời gian nhỏ nhất rồi ID ổn định, không chọn theo PnL. Recall = matched/Python, precision = matched/EA, chất lượng = đạt cả giá và R/matched. Không đủ mẫu số thì chưa chứng minh parity. So fill timestamp, feed, session, seed, calendar, lot, phí, execution và nguyên nhân từng lệch.

Đối chiếu [tick thật và tick sinh](https://www.metatrader5.com/en/terminal/help/algotrading/tick_generation) bằng lịch sử và Journal. [OnTick](https://www.mql5.com/en/docs/event_handlers/ontick) có thể gộp sự kiện, [OnTradeTransaction](https://www.mql5.com/en/docs/event_handlers/ontradetransaction) không bảo đảm thứ tự. Khôi phục state từ orders/deals/positions, chống ghi trùng và kiểm restart trước Demo.
