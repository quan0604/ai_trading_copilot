# R1-EXP-001 — HistData Exploratory Implementation Plan

**Authorization:** R1-DO-033 · **Priority:** P0 · **Status:** `READY_FOR_REVIEW`
**Scope:** Design/roadmap only; no dataset acquisition or strategy execution in this task.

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
  F --> G[EXP-060 H1/H2 strategy runner]
  F --> H[EXP-070 Cost & retrospective calendar sensitivity]
  G --> I[EXP-080 Freeze and replay package]
  H --> I
  I --> J[EXP-090 Independent logic QA sign-off]
  J --> K[EXP-100 Exploratory run & metrics]
  K --> L[EXP-110 Independent ledger/metrics QA]
  L --> M[EXP-120 MT5 transferability assessment]
```

| ID / priority | Work item and output | Depends on | Gate / stop condition |
|---|---|---|---|
| `EXP-001` P0 | Review/freeze protocol, source policy, timezone/cost scenario IDs and metric schemas. | R1-DO-033; this package | No execution until owner review; protocol hash recorded. |
| `EXP-010` P0 | Source adapter for HistData free browser acquisition metadata and Generic ASCII ZIP parser; exact decimal, source timestamp and sequence preservation; offline fixtures. | EXP-001 | Unsupported archive/member/schema fails closed; no raw repository paths. |
| `EXP-020` P0 | Bounded acquisition for 2023-09..2025-12 (28 monthly archives), raw external storage, immutable hashes and month inventory. | EXP-010; free access still available | Stop after one controlled retry per transient failure; missing archive explicitly recorded. No paid feed or alternate provider. |
| `EXP-030` P0 | Normalized quote contract, five timezone crosswalk scenarios, gap/status inventory, source-time and scenario-time partitions. | EXP-020 | Keep source timestamp immutable; each scenario reproducible; unresolved time remains labeled assumption. |
| `EXP-040` P0 | Independent source/data QA report before strategy result access. | EXP-030 | Hash/provenance, parsing, quote/order/gap counters and sample review pass; findings block strategy runner until resolved or scoped. |
| `EXP-050` P0 | Quote-derived M5/M15, D1 NY-close features, ATR warm-up, session boundary map and price-distance execution ledger skeleton. | EXP-030, EXP-040 | No interpolation; complete gap/ambiguous states; bid/ask and no-double-spread invariants. |
| `EXP-060` P0 | Deterministic H1-G08/H2-G09 engine then fixed 18-cell diagnostic grid, each independent stateless run with provenance. | EXP-050 | Must match preregistered logic; grid cannot select replacement settings. |
| `EXP-070` P1 | Cost stress matrix and separate `CAL-RETRO` adapter/ledger with `RETROSPECTIVE_NON_PIT` label and coverage report. | EXP-050; EXP-060 logic contract | Missing calendar/cost inputs produce explicit unavailable scenario, not imputation. Baseline no-news unaffected. |
| `EXP-080` P0 | Freeze source, config, tzdb, calendar, cost matrices, formulas, seed and run fingerprints; create independent replay sample. | EXP-060, EXP-070 | Any change resets freeze and QA. No performance-ledger inspection by QA author. |
| `EXP-090` P0 | Independent strategy logic QA on synthetic and replay fixtures before performance ledger is opened. | EXP-080 | Sign-off required before result release; critical mismatch blocks run. |
| `EXP-100` P0 | Exploratory run for 2024/2025 descriptive slices, all timezone/cost cases, H1/H2 and fixed configs; aggregate report. | EXP-090 | `EXPLORATORY_ONLY`; never R1 DEV/HOLDOUT. No outcome-driven reruns. |
| `EXP-110` P0 | Independent ledger and metric recalculation, scenario completeness, cost decomposition and exclusions audit. | EXP-100 | Reconcile ledger-to-report; unresolved discrepancy leaves report `BLOCKED_QA`. |
| `EXP-120` P1 | Transferability assessment to MT5 EA: conceptual parameter/data contract mapping, tick semantics differences and required parity harness; no EA implementation. | EXP-110 | Conclude `NOT_ASSESSED`, `LIMITED`, or `CANDIDATE_FOR_SEPARATE_AUTHORIZATION`; exploratory outcome alone cannot authorize EA/production. |

## 3. Roadmap kỹ thuật

### Phase A — Source adapter & acquisition

Implement adapter riêng đọc archive `ZIP + CSV + status`. Strictly parse source timestamp text and decimal bid/ask; preserve physical row sequence. Reject unexpected columns, malformed rows, non-finite/non-positive quotes, Ask < Bid and invalid archive. Count and report duplicates/out-of-order records without silently sorting or deduplicating. Download record includes page selection, retrieval timestamp, HTTP response metadata, archive/member sizes and hashes. Keep raw external; no raw paths or content in git artifacts. Bounded month acquisition only, no full-history scrape.

### Phase B — Normalization and timestamp uncertainty

Create immutable raw-time table, then deterministic UTC views for `TZ-FIXED-EST`, `TZ-NEW-YORK`, `TZ-FIXED-EDT`, and ±1 hour stress. Include source timestamp, mapped timestamp, scenario ID, tzdb version and conversion config hash. Build monthly and daily quote/gap inventory under each mapping. Keep unknowns explicit. HistData's fixed EST note is captured as provider metadata; it does not eliminate separate DST scenarios.

### Phase C — Quant Engine & execution ledger

Implement independent quote→bar/feature→signal→intent→fill→position-ledger interfaces. Port only H1/H2 rules already locked in R1 preregistration. Create deterministic, isolated `H1-G08` and `H2-G09` first. Add fixed grid only as predeclared descriptive sensitivity. Represent every event with source quote sequence, scenario time, bid/ask, planned/actual price, price-distance, R-distance, reason and data-quality status. Fail with explicit states for incomplete warm-up, missing required bars, ambiguous paths, entry invalidated by gap and unclosed positions.

### Phase D — Backtest and sensitivity orchestration

Run baseline with `news_filter=OFF`; the retrospective calendar is a second immutable input and separate run dimension. Use price-distance units throughout. Calculate spread once through bid/ask fills, add commission-equivalent and slippage as separate stress columns. Do not model account currency, lot sizing or broker contract multiplier. Write ledgers/reports only outside Git unless aggregate output has been reviewed and contains no raw/private data.

### Phase E — Independent QA and transferability

Before strategy metrics are exposed, independent reviewer checks source hashes, parser outputs, transition mapping fixtures, gap cases, signal timing, state isolation, no double spread, cost stress, calendar labeling and run fingerprints. After run, another ledger-level recalculation verifies metrics. Only then prepare an MT5 transferability note: identify semantic differences (HistData feed versus broker, timezone, contract/tick size, spread, commission/swap, session, gaps, execution fills, latency/slippage) and specify a future parity test on synthetic or authorized independent data. Do not port to EA or claim parity within this plan.

## 4. Deliverables and acceptance

Each implementation task adds a narrowly scoped report/artifact with commit, hashes, exact input/config versions and QA evidence. Deliverable set:

1. Adapter contract and offline fixture evidence; source acquisition manifest and raw archive hash ledger (no raw archives in Git).
2. Scenario-specific normalized coverage/gap inventory and timestamp assumption report.
3. Frozen strategy configs and reproducible H1/H2 price-distance ledgers, with no-news primary and separate retrospective-calendar sensitivity.
4. Metrics by year, timezone, strategy, config, cost case, plus ambiguity/coverage exclusions and independent recalculation.
5. QA sign-off and separate MT5 transferability assessment with explicit limitations.

Completion requires all protocol acceptance conditions, QA signed before strategy-result review, ledger-to-metric reconciliation, and no modifications to R1 preregistration/production tooling. Performance thresholds are descriptive; there is no exploratory “pass” based on PnL. Any next-stage validation, EA port, broker comparison, publishing of data or use toward R1 requires separate authorization.

## 5. Task boundary

This package is a design handoff and ends at `READY_FOR_REVIEW`. No acquisition, adapter/code changes, test suite, backtest, R1 DEV/HOLDOUT access, EA changes, or raw-data commit is part of R1-EXP-001.
