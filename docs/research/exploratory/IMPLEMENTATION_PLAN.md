# R1-EXP-001 — HistData Exploratory Implementation Plan

**Authorization:** R1-DO-034 · **Priority:** P0 · **Status:** `READY_FOR_REVIEW`
**Scope:** Design/roadmap only; no dataset acquisition or strategy execution in this task.
**Base HEAD:** `cf7df83410e48cd06b0f80bbaea3f88839c7e9c1`

## 1. Phạm vi triển khai riêng

Namespace dự kiến: `src/exploratory/histdata/` và `tools/histdata_xauusd_*`; dữ liệu raw và normalized ở storage ngoài Git do quyền tái phân phối chưa rõ. Không sửa `tools/r1_data_validator.py`, `tools/r1_mt5_data_export.py`, manifests P01, R1 Preregistration, baseline Pine/MQL5 hoặc production paths. Không gắn HistData thành broker/execution venue. Tham chiếu giao thức bắt buộc: [RESEARCH_PROTOCOL.md](RESEARCH_PROTOCOL.md).

## 2. Task breakdown & dependency map

```mermaid
flowchart TD
  A[EXP-001 Review protocol & freeze config] --> B[EXP-010 HistData source adapter]
  B --> C[EXP-020 Bounded acquisition & immutable manifest]
  C --> D[EXP-030 Normalize / time scenarios / gap inventory]
  D --> E[EXP-040 Independent pre-result data QA]
  D --> F[EXP-050 Quote bars, features, price-distance ledger]
  E --> F
  F --> G[EXP-060 H1/H2 baselines]
  G --> H[EXP-065 Fixed grid]
  G --> I[EXP-070 Cost/calendar sensitivity]
  H --> J[EXP-080 Freeze and replay package]
  I --> J
  J --> K[EXP-090 Independent logic QA sign-off]
  K --> L[EXP-100 Staged exploratory runs & metrics]
  L --> M[EXP-110 Independent ledger/metrics QA]
  M --> N[EXP-120 MT5 transferability assessment]
```

| ID / priority | Work item and output | Depends on | Gate / stop condition |
|---|---|---|---|
| `EXP-001` P0 | Review/freeze protocol, source policy, timezone/cost scenario IDs and metric schemas. | R1-DO-034; this package | No execution until owner review; protocol hash recorded. |
| `EXP-010` P0 | Source adapter for HistData free browser acquisition metadata and Generic ASCII ZIP parser; exact decimal, source timestamp and sequence preservation; offline fixtures. | EXP-001 | Unsupported archive/member/schema fails closed; no raw repository paths. |
| `EXP-020` P0 | Bounded acquisition for 2023-07..2025-12 (30 monthly archives), raw external storage, immutable hashes and month inventory. | EXP-010; free access still available | Stop after one controlled retry per transient failure; missing archive explicitly recorded. No paid feed or alternate provider. |
| `EXP-030` P0 | Normalized quote contract and exactly two distinct crosswalks: provider fixed UTC−5 and `America/New_York`; gap/status inventory and deterministic UTC partitions. | EXP-020 | Preserve source timestamp; lock tzdb, fold/nonexistent-time policy and flags; do not run ambiguous DST rows as strategy data. |
| `EXP-040` P0 | Independent source/data QA report before strategy result access. | EXP-030 | Hash/provenance, parsing, quote/order/gap counters and sample review pass; findings block strategy runner until resolved or scoped. |
| `EXP-050` P0 | Bid-only M5/M15/D1 bars, D1 NY-close features, exact-decimal ATR/session features and price-distance ledger skeleton. | EXP-030, EXP-040 | Require ≥100 complete D1, ≥200 complete M15 and valid prior `prevClose` per timezone scenario before primary; no interpolation; retain incomplete/ambiguous states. |
| `EXP-060` P0 | Deterministic no-news H1-G08/H2-G09 baseline engine; run in both timezone scenarios with actual spread. | EXP-050 | Freeze baseline ledger and metrics before any grid/sensitivity; no broker tick rounding or USD/lot conversion. |
| `EXP-065` P1 | Fixed 18-cell H1 and H2 diagnostic grids. | EXP-060 | Only primary provider fixed-EST scenario, no-news and actual spread; do not rank/select replacement. |
| `EXP-070` P1 | Cost one-factor/severe-corner stress and separate `CAL-RETRO` ledger. | EXP-060; immutable previous-month spread and calendar inputs | Cost only on baselines under primary timezone; calendar only on baselines under primary timezone and actual spread. `RETROSPECTIVE_NON_PIT`; missing inputs unavailable, never imputed. |
| `EXP-080` P0 | Freeze source, config, tzdb, tier matrix, cost/calendar inputs, formulas and fingerprints; create replay package. | EXP-060, EXP-065, EXP-070 | No unplanned Cartesian combinations; any config change resets freeze and QA. |
| `EXP-090` P0 | Independent strategy logic QA on synthetic/replay fixtures before performance ledger is opened. | EXP-080 | Sign-off required before result release; critical mismatch blocks run. |
| `EXP-100` P0 | Run staged T1–T4 exploratory matrix for 2024/2025 descriptive slices; emit aggregate report. | EXP-090 | `EXPLORATORY_ONLY`; never R1 DEV/HOLDOUT. No outcome-driven reruns. |
| `EXP-110` P0 | Independent ledger/metric recalculation, tier completeness, cost decomposition and exclusions audit. | EXP-100 | Reconcile ledger-to-report; unresolved discrepancy leaves report `BLOCKED_QA`. |
| `EXP-120` P1 | Transferability assessment to MT5 EA: conceptual data/parameter mapping, broker-specific differences and required parity harness; no EA implementation. | EXP-110 | Conclude `NOT_ASSESSED`, `LIMITED`, or `CANDIDATE_FOR_SEPARATE_AUTHORIZATION`; exploratory outcome alone cannot authorize EA/production. |

## 3. Roadmap kỹ thuật

### Phase A — Source adapter & acquisition

Implement adapter riêng đọc archive `ZIP + CSV + status`. Strictly parse source timestamp text and exact decimal Bid/Ask; preserve physical row sequence. Reject unexpected columns, malformed rows, non-finite/non-positive quotes, Ask < Bid and invalid archive. Count/report duplicates and out-of-order records without silently sorting/deduplicating. Download record includes page selection, retrieval timestamp, HTTP response metadata, archive/member sizes and hashes. Keep raw external; no raw paths/content in Git. Acquire exactly the bounded source-month range 2023-07..2025-12, no full-history scrape.

### Phase B — Normalization and timestamp uncertainty

Create immutable raw-time table and exactly two UTC views: provider metadata fixed UTC−5 (primary), and `America/New_York` with pinned tzdb (sensitivity). Do not add fixed-EDT or ±1h cases because they duplicate these crosswalk assumptions. For New York folds, assign `fold=0` deterministically and flag the repeated interval; for nonexistent spring wall times use the pre-transition offset and flag the interval. Rows in either flagged interval make the affected strategy day not evaluable. Verify UTC monotonicity/collisions without sorting away evidence. Include source timestamp, mapped timestamp, scenario, offset/fold flags, tzdb version and conversion config hash.

### Phase C — Quant Engine & execution ledger

Implement separate source quote→Bid bar/feature→signal→intent→fill→position ledger. Build Bid OHLC only; parse/compute prices, levels, spread, planned risk and fills using decimal arithmetic. Preserve exact theoretical levels without broker tick-grid rounding (`NO_TICK_GRID_APPROXIMATION`); planned R is fixed from planned entry to planned SL before fill and actual gap fill is separately recorded. Implement baseline H1-G08/H2-G09 first and freeze results before grid. Record source sequence, scenario UTC, Bid/Ask, planned/actual price, price-distance, R-distance, reason and data-quality status. Fail explicitly for insufficient warm-up, missing bars, DST ambiguity, gap ambiguity, invalidated entry and unclosed positions.

### Phase D — Backtest and sensitivity orchestration

Run in tiers only: T1 baseline both strategies × two timezone cases with actual spread/no news; T2 each fixed grid × primary timezone × actual spread/no news; T3 one-factor cost stresses plus one severe combined corner on baselines only under primary timezone; T4 retrospective calendar sensitivity on baselines only under primary timezone and actual spread. Do not form full Cartesian product. For T3 spread median comes from the preceding completed source month; when stressing, keep Bid fixed and set Ask = Bid + multiplier×observed spread. Spread enters once; commission-equivalent/slippage remain separately labeled distance costs. Do not model account currency, lot size or broker contract multiplier. Keep ledgers outside Git.

### Phase E — Independent QA and transferability

Before strategy metrics are exposed, independent reviewer checks source hashes, deterministic DST fold/nonexistent handling, 100 D1/200 M15/prevClose, Bid-only OHLC, exact decimal planned-R and fill calculations, gap cases, signal timing, state isolation, fixed-Bid spread stress, previous-month lookup, tier completeness, calendar labeling and run fingerprints. After run, independently recalculate ledgers/metrics. Transferability note must compare HistData with broker-specific R1 items: tick-size rounding, contract/tick value, volume step, account currency, stops level, commission/swap, spread, session, feed, latency, rejection/partial fills. No EA port or parity claim here.

## 4. Deliverables and acceptance

Each implementation task adds a narrowly scoped report/artifact with commit, hashes, exact input/config versions and QA evidence. Deliverable set:

1. Adapter contract and offline fixture evidence; source acquisition manifest and raw archive hash ledger (no raw archives in Git).
2. Scenario-specific normalized coverage/gap inventory and timestamp assumption report.
3. Frozen strategy configs and reproducible H1/H2 price-distance ledgers, with no-news primary and separate retrospective-calendar sensitivity.
4. Metrics by year, timezone, strategy, config, cost case, plus ambiguity/coverage exclusions and independent recalculation.
5. QA sign-off and separate MT5 transferability assessment with explicit limitations.

Completion requires all protocol acceptance conditions including warm-up thresholds and prior close, all scheduled T1–T4 runs (or explicit input-blocked status), QA signed before results review, ledger-to-metric reconciliation, and no changes to R1. The tier matrix is binding: no full timezone×grid×cost×calendar Cartesian expansion. PnL has no exploratory pass threshold. Any next validation, EA port, broker comparison, raw publication or use toward R1 requires separate authorization.

## 5. Task boundary

This package is a design handoff and ends at `READY_FOR_REVIEW`. No acquisition, adapter/code changes, test suite, backtest, R1 DEV/HOLDOUT access, EA changes, or raw-data commit is part of R1-EXP-001.
