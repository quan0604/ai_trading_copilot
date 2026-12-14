# R1 • Danh mục giao việc

**Đề xuất cho TL/DO · 14/12/2026.** [Master Plan](R1_MASTER_IMPLEMENTATION_PLAN.md) quy định gate, [kiến trúc](R1_SYSTEM_ARCHITECTURE.md) quy định file và interface, [risk register](R1_RISK_REGISTER.md) quy định blocker. Chỉ R1-DATA-002-R1 đã được chỉ định theo DO-007. Không tự dispatch hoặc mở downstream.

## Phụ thuộc

```mermaid
flowchart TD
 A[DATA-002-R1] --> B[DATA-002-R1-QA]
 B --> C[DATA-003]
 B --> D[CAL-001]
 B --> E[COST-001]
 C --> F[DATA-004]
 D --> F
 E --> F
 F --> G[DATA-GATE-001]
 G --> H[DEV-ENGINE-001]
 H --> I[FEATURE-001]
 H --> J[RISK-LEDGER-001]
 I --> K[EXEC-001]
 J --> K
 K --> L[EXEC-M1-001]
 L --> M[H1-IMPL-001]
 L --> N[H2-IMPL-001]
 J --> O[METRICS-001]
 M --> P[RUNNER-001]
 N --> P
 O --> P
 P --> Q[ENGINE-QA-001]
 Q --> R[DEV riêng H1 và H2]
 R --> S[GRID và DEV Gate]
 S -->|Đạt| T[EA và EA QA]
 T --> U[Parity và QA]
 U -->|Đạt| V[Preflight và HOLDOUT]
 V -->|Đạt sau QA| W[FORWARD và QA]
 W --> X[FINAL-001]
```

## Hợp đồng áp dụng cho từng phiếu

Mỗi dòng catalog và phần chung này tạo thành một phiếu. TL ghi ID, pha, priority, vai trò, reasoning, SHA và phạm vi cấp phép. Dùng lại session theo chuyên môn Data, Quant, Execution, Strategy, MQL5. QA dùng session khác producer, không sửa code đang review.

- [ ] Đọc [AGENTS](../../AGENTS.md), [DECISIONS](../DECISIONS.md), [TASKS](../TASKS.md), [preregistration](R1_PREREGISTRATION.md), [AMB](R1_PREREG_DECISIONS.md), artifact dependency và module tương ứng trong kiến trúc. Xác minh worktree, HEAD và quyền.
- [ ] Chỉ sửa file gắn với lớp được giao, test tương ứng dưới tests/r1/ và fixture tổng hợp tests/fixtures/r1/. Viết ca lỗi, ghi kết quả trước sửa, triển khai tối thiểu, chạy lại ca và regression bằng `python -B -m pytest -q -p no:cacheprovider tests/`. Task tài liệu kiểm link, số liệu và diff. PO thực hiện compile, Tester, Demo khi được phép.
- [ ] Mỗi task có reviewer độc lập theo chuyên môn, TL quyết định cuối. Đối chiếu output với AC trong phiếu và gate tương ứng. Không tự chuyển pha, sửa authority, tối ưu, truy cập HOLDOUT sớm hoặc ghi raw vào Git. Thiếu input, sai SHA, lỗi ảnh hưởng kết quả hoặc ngoài quyền thì dừng, nêu phần chưa xác minh.
- [ ] Ghi CHANGELOG ngày, ID, file, lý do, SHA-256 trước/sau. Bằng chứng ẩn danh trong docs/reviews/ hoặc reports/summary/, gate trong docs/gates/. Trước commit kiểm `git status -sb`, `git add --dry-run -A`, `git check-ignore -v`, stage chọn lọc và kiểm diff cached. Commit chứa ID, chỉ push research/r1-xauusd-quant-to-bot khi được phép. Đối chiếu full SHA bằng git ls-remote. Không rewrite, không merge main.
- [ ] Báo cáo ID, READY FOR REVIEW/BLOCKED/FAIL, workspace, environment, remote, branch, base/review/commit/remote SHA, files và baseline hash, AC từng dòng, lệnh/test/skip/warning, findings, giới hạn, status và quyết định tiếp theo. Review ghi đúng SHA producer và SHA báo cáo riêng. Chưa được push thì ghi rõ pending.

## R1-DATA-002-R1 [IMPLEMENT]

**P01 · P0 · Data Engineering · XHigh.** Base dự kiến 5f86574, DO-007. Đọc thêm bốn manifest dữ liệu trong [Master Plan](R1_MASTER_IMPLEMENTATION_PLAN.md) và [báo cáo acquisition](../reviews/R1-DATA-002_DATA_ACQUISITION_REPORT.md). Phạm vi tools/r1_mt5_data_export.py, tools/r1_data_validator.py, tools/mql5/R1_ExportEconomicCalendar.mq5, tests/test_r1_data_export.py, tests/r1/data/ và fixtures tổng hợp. Không full acquisition, chỉnh terminal, tự chọn M1, tạo engine hoặc chứng nhận gate.

| Finding | Việc phải làm và điều kiện đạt | Ca lỗi phải chặn |
|---|---|---|
| F08 Blocking | Tách epoch UTC Python và server wall time, lưu raw/basis/UTC, đối chiếu probe mẫu độc lập có phép | Double offset, DST fold, thiếu mapping, lệch biên ngày |
| F09 Blocking | Tách lỗi API, empty chưa xác minh và ngày nghỉ có session evidence | None, timeout, rỗng hoặc lọc hết không thành holiday |
| F10 Blocking | Kiểm finite, dương, Ask ≥ Bid và OHLC hợp lệ | NaN, ±Inf, spread âm, giá thiếu |
| F11 Blocking | So expected sessions, M5 Á, M15, D1, close, seed và prevClose | Một tick/tháng, bucket dở, outage, thiếu exit |
| F12 Blocking | Thay Boolean PIT bằng authority manifest có hash, nguồn, known_at và coverage từng ngày | 250 ngày EUR LOW, ngày thiếu, lịch thay đổi hồi tố |
| F13 Major | Kiểm contract và phí theo kỳ, spread đại diện theo mode | Dùng spec 2026 suy 2025, giờ cần thiết chỉ 29 mẫu M1 |
| F14 Major | Đối chiếu fetch = filtered có lý do + written, written = manifest = readback | File bị cắt, sai row_count dù SHA đúng |
| F15 Major | So identity trước mọi ghi, giữ nguyên snapshot khi conflict | Đổi mode, symbol, bounds, timezone, hash khi resume |
| F16 Major | Đếm lỗi event/country, reconcile tổng và bản ghi hợp lệ, không công nhận incomplete | Tra cứu metadata thất bại, thiếu dòng |

- [ ] Chạy lại sáu test gốc, thêm ca lỗi riêng từng finding và mock kết hợp 222 dòng trong sổ rủi ro. Thay expectation cũ tin vào empty holiday bằng assertion có evidence. Có positive control synthetic đủ evidence ở cả hai mode.
- [ ] Trình TL phạm vi PLAN-F01..04, không tự mở rộng. Lưu bảng finding → diff → test → output → giới hạn trong docs/reviews/R1-DATA-002-R1_REMEDIATION_REPORT.md.
- [ ] Bàn giao SHA cho QA. Nếu thiếu chứng cứ terminal thì giữ blocker đúng phạm vi, không nâng DATA_PARTIAL chỉ vì test xanh.

## R1-DATA-002-R1-QA [QA TESTER]

**P01 · P0 · Independent Data QA · XHigh.** Dependency là SHA producer và report trên. Đọc cùng nguồn và diff từ base, không dùng assertion của producer làm oracle duy nhất.

- [ ] Tái hiện false positive trên snapshot base bằng mock cô lập. Trên SHA mới lần lượt phá từng điều kiện của fixture hợp lệ, kiểm CLI exit code, verdict và lý do chặn. Thử cả lỗi kết hợp, malformed CSV, missing partition và thay hash.
- [ ] Chứng minh resume thất bại không sửa metadata hay bytes cũ. Kiểm biên UTC hai mùa, timestamp trùng và DST. Đối chiếu lịch ngày không tin và ngày mất dữ liệu, lỗi event/country, phí và coverage theo mode.
- [ ] Tính lại counts và SHA độc lập. Tách review tĩnh MQL5 khỏi compile/runtime của PO. Kiểm staged scope, baseline và remote. Báo docs/reviews/R1-DATA-002-R1_INDEPENDENT_REVIEW.md với PASS_WITHIN_REVIEWED_SCOPE, REMEDIATION_REQUIRED hoặc BLOCKED_EVIDENCE. Chỉ TL đóng remediation trước full acquisition.

## Catalog còn lại

Mặc định P0, XHigh trừ nơi ghi P1 hoặc High. Dependency yêu cầu TL nghiệm thu, không chỉ có file. Mỗi test bên dưới dùng expected từ §6 đặc tả và review độc lập theo hợp đồng chung.

| ID · pha | Vai trò | Phụ thuộc | Phạm vi → bàn giao, AC và điểm dừng |
|---|---|---|---|
| R1-GOV-001 · P00 P1 | TL + Docs High | Duyệt plan | Kiểm ref, tag, AGENTS và TASKS → mapping authority, không chặn sửa DO-007 |
| R1-DATA-003 · P02 | [DATA ACQUISITION] Data + PO High | P01 accepted | Lớp 01–03, probe → partitions và manifest có hash, tick thiếu trình DO |
| R1-CAL-001 · P02 | Data authority | P01 accepted | Lớp 04–05, snapshot USD 2025 → báo cáo ngày, taxonomy, revisions, PIT thiếu thì block |
| R1-COST-001 · P02 | Quant Data High | P01 accepted | Lớp 04, phí/contract lịch sử → evidence và bảng spread tick nếu M1, thử thiếu giờ |
| R1-DATA-004 · P02 | [INDEPENDENT REVIEW] Data QA | Ba task P02 trên | Recompute counts, coverage, seed, lịch và fees → validation matrix |
| R1-DATA-GATE-001 · P03 | [DECISION OWNER] TL | DATA-004 | R1_DATA_READINESS_GATE.md theo checklist dưới, không tự mở engine |
| R1-DEV-ENGINE-001 · P04 | Agent 03 | P03 PASS + quyền | Contracts và lớp 02–04, reader/event loop → replay đúng bounds, chặn manifest sai |
| R1-FEATURE-001 · P04 | Quant | DEV-ENGINE-001 | Lớp 05–06 → golden bars/features, mutation tương lai không đổi snapshot |
| R1-RISK-LEDGER-001 · P05 | Execution | DEV-ENGINE-001 | Lớp 09–10 → lot, phí, ledger khớp tính tay và deals |
| R1-EXEC-001 · P05 | Execution | FEATURE và RISK-LEDGER | Lớp 08 tick → OCO, gap, expiry và time exit đúng quote |
| R1-EXEC-M1-001 · P05 | Execution | EXEC-001 | Lớp 08 M1 → adverse path, counters, không dùng M1 DEV trái phép |
| R1-H1-IMPL-001 · P06 | Strategy High | P05 | Lớp 07 H1 → H1-G08 và 18 config khớp §3.1 |
| R1-H2-IMPL-001 · P06 | Strategy High | P05 | Lớp 07 H2 → H2-G09 và 18 config khớp §3.2 |
| R1-METRICS-001 · P06 | Quant | RISK-LEDGER | Lớp 11,14 → tính tay PF/E/DD/Wilson/cohort và test gate |
| R1-RUNNER-001 · P06 P1 | Quant High | H1, H2, METRICS | Lớp 12–14 → CLI, fingerprint, replay và đảo grid không đổi ledger |
| R1-ENGINE-QA-001 · P07 | Independent Quant QA | RUNNER và toàn engine | Kiểm diff, ma trận 40 ID, errata, F08–16, golden ledger, parity denominator bằng fixture; thiếu PASS thì dừng trước DEV |

**Checklist Data Gate** DR01 identity, DR02 UTC, DR03 hash/count, DR04 integrity, DR05 session coverage, DR06 ≥100 D1, DR07 ≥200 M15, DR08 prevClose/seed, DR09 PIT, DR10 phí, DR11 contract, DR12 spread M1 nếu áp dụng, DR13 mode duy nhất, DR14 chốt cửa sổ parity, DR15 QA độc lập.

**[PO ACTION] sau P01 và cấp phép**, gửi riêng qua kênh được duyệt, không commit raw.

1. Xác nhận Demo, server, symbol và mẫu tick ở hai mùa, gửi R1_DATA_PROBE_SUMMARY.json và R1_TIMESTAMP_AUTHORITY.json.
2. Đồng bộ và xuất theo mode được duyệt, gửi R1_DEV_DATA_MANIFEST.json và R1_SESSION_AUTHORITY.json.
3. Compile calendar script, giữ R1_CALENDAR_USD_2025.csv local, cung cấp R1_CALENDAR_AUTHORITY.json và compile evidence.
4. Cung cấp R1_HISTORICAL_COST_AUTHORITY.json, R1_SYMBOL_SPEC_AUTHORITY.json và R1_DATA_VALIDATION_SUMMARY.json. Thiếu mục nào ghi rõ.

## Hai chuỗi độc lập sau P07

Mỗi hàng áp dụng riêng cho hai ID. Không dùng dữ liệu hoặc verdict nhánh kia để sửa giả thuyết. FAIL hợp lệ kết thúc nhánh, invalid chuyển DO. Mỗi báo cáo gate ghi theo ID trong docs/gates/.

| Pha | Task H1 / H2 | Executor và dependency | Bàn giao và kiểm chứng |
|---|---|---|---|
| P08 | R1-H1-DEV / R1-H2-DEV | [RESEARCH EXPERIMENT] Runner High sau P07 + quyền | Lớp 12 baseline → ledger, metrics, kiểm hash và đối soát |
| P09 | R1-H1-GRID / R1-H2-GRID | Runner High sau baseline đủ điều kiện | Lớp 13 → 18 ô gồm baseline, kiểm neighbors, không xếp hạng |
| P09 | R1-H1-DEV-GATE / R1-H2-DEV-GATE | [GATE REVIEW] TL sau grid hoặc thất bại baseline rõ ràng | QA tính lại 6 điều kiện, ghi NOT RUN nếu dừng sớm được duyệt |
| P10 | R1-H1-EA / R1-H2-EA | Agent 02 sau DEV PASS + quyền | Lớp 15 → EA, SET, audit, PO compile và hash |
| P10 | R1-H1-EA-QA / R1-H2-EA-QA | MQL5 QA sau build | Review port, fixtures, guard, restart và partial fills |
| P11 | R1-H1-PARITY / R1-H2-PARITY | Quant + PO sau EA QA | Lớp 16 → paired/unmatched ledger, kiểm mode, fill và R |
| P11 | R1-H1-PARITY-QA / R1-H2-PARITY-QA | Independent QA sau matching | Tính lại ba tỷ lệ, kiểm tolerance và từng nguyên nhân lệch |
| P12 | R1-H1-HOLDOUT-PREFLIGHT / R1-H2-HOLDOUT-PREFLIGHT | TL + PO sau parity PASS | Khóa hash, lịch, quality, time, quyền và sổ lượt chạy |
| P12 | R1-H1-HOLDOUT / R1-H2-HOLDOUT | PO High sau preflight | Một run Tester, lưu history và Journal riêng, không retry |
| P12 | R1-H1-HOLDOUT-QA / R1-H2-HOLDOUT-QA | Quant QA sau run | Đối chiếu deals, tick quality, 11 tháng, bỏ best month trên cùng ledger |
| P13 | R1-H1-FORWARD / R1-H2-FORWARD | PO + Ops High sau HOLDOUT PASS | Lớp 17 → Demo, nhật ký và incident register |
| P13 | R1-H1-FORWARD-QA / R1-H2-FORWARD-QA | QA High sau kỳ Demo | Kiểm 56 ngày, E và incident chưa đóng |
| P14 | R1-FINAL-001 | TL/DO sau terminal verdict | Tổng hợp từng gate → hồ sơ PO hoặc closure, không mở H3 |

Luồng riêng A-BUILD-001 → A-RUNTIME-VERIFY-001 (PO compile/self-test) → A-SCOPE-REVIEW (PO quyết định) → A-GATE-001 (TL xét Demo) → A-BACKLOG-REVIEW. Theo AC trong Master Plan, không sửa candidate trong các bước xác minh.

## Ma trận kiểm thử bắt buộc

Chưa chạy suite engine. Dùng input và expected nguyên văn ở §6 đặc tả. F01 mở rộng T10 đủ năm ca cho mỗi hướng, F02 dùng đường OHLC hoàn chỉnh ở T12B, F03 so PnL trước slippage tại T38. Trong P07, T35 dùng synthetic ledger, P11 lặp lại với matcher thật. Bổ sung property tests có seed cho rounding, prefix invariance, isolation, replay và không trùng giao dịch.

| ID | Nội dung theo đặc tả | Chủ trì |
|---|---|---|
| R1-T01 | DST London (`R1-AMB-002`) | FEATURE |
| R1-T02 | DST New York (`R1-AMB-002`) | FEATURE |
| R1-T03 | Server Offset (`R1-AMB-002`) | DATA |
| R1-T04 | Closed Bar (`R1-AMB-003`) | FEATURE |
| R1-T05 | Asia Range M5 (`R1-AMB-003`) | FEATURE |
| R1-T06 | H1 ATR D1 Filter (`R1-AMB-018`) | H1 |
| R1-T07 | H1 OCO Buffer (`3.1.1`) | H1 |
| R1-T08 | H1 Expiry (`R1-AMB-008`) | EXEC |
| R1-T09 | H1 Gap tại LO (`R1-AMB-007`) | EXEC |
| R1-T10 | Gap Entry vs Open-Position Gap (`R1-AMB-007`) | EXEC |
| R1-T11 | H1 OCO Dual Trigger (`R1-AMB-008`, `R1-AMB-009`) | M1 |
| R1-T12 | M1 Canonical SL/TP (`R1-AMB-009`) | M1 |
| R1-T12B | M1 Hidden Reversal `entry → SL` (`R1-AMB-009`) | M1 |
| R1-T13 | Time Exit & Early Close (`R1-AMB-003`) | EXEC |
| R1-T14 | H1 `SL=opposite_edge` (`R1-AMB-018`) | H1 |
| R1-T15 | ATR Wilder Warm-up (`R1-AMB-004`) | FEATURE |
| R1-T16 | H2 `ATR[i]` Reference (`R1-AMB-004`) | H2 |
| R1-T17 | H2 PDH/PDL NY Close (`R1-AMB-004`) | FEATURE |
| R1-T18 | H2 Reclaim Baseline (`R1-AMB-010`) | H2 |
| R1-T19 | H2 SL Buffer Invariant (`3.2.1`) | H2 |
| R1-T20 | H2 Asia Range Activation (`R1-AMB-010`) | H2 |
| R1-T21 | H2 Multi-Level & Quota (`R1-AMB-010`) | H2 |
| R1-T22 | H2 Opposite Sweeps (`R1-AMB-010`) | H2 |
| R1-T23 | H2 Sequential Cap (`R1-AMB-011`) | H2 |
| R1-T24 | Bid/Ask & M1 Spread (`R1-AMB-005`) | COST |
| R1-T25 | Missing Hour Spread (`R1-AMB-005`) | COST |
| R1-T26 | Slippage M1 Fallback (`R1-AMB-006`) | COST |
| R1-T27 | Sizing & Rounding (`R1-AMB-007`) | RISK |
| R1-T28 | H1 Grid News `[LO, LO+W]` (`R1-AMB-015`) | H1 |
| R1-T29 | H2 News & Missing Cal (`R1-AMB-012`) | H2 |
| R1-T30 | End-of-Window UTC (`R1-AMB-013`) | EXEC |
| R1-T31 | UTC Cohort (`R1-AMB-016`) | METRICS |
| R1-T32 | Best-Month Removal & Tie (`R1-AMB-016`) | METRICS |
| R1-T33 | `R=NA` & Metrics (`R1-AMB-014`) | METRICS |
| R1-T34 | Zero-Trade vs Gap (`R1-AMB-014`) | METRICS |
| R1-T35 | Parity Denominators (`R1-AMB-017`) | PARITY |
| R1-T36 | Gate Boundary Checks (`5`) | GATES |
| R1-T37 | Look-Ahead Detection (`R1-AMB-003`, `R1-AMB-004`) | FEATURE |
| R1-T38 | Spread Reconciliation & No Double Spread (`R1-AMB-005`) | COST |
| R1-T39 | No Double Slippage (`R1-AMB-006`) | COST |
