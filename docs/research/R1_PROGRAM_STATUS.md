# R1 Program Status

> **Cloud resume note (R1-DO-047):** Current checkout remained at `ac276d530d464235f722be04657751798a42d524`. Cloud resume verified existing exploratory tests (34 passed; full repository 265 passed, 2 skipped, 1 xfailed, 53 subtests) and repeated the bounded HistData `2024-08` pilot (2 attempts, `unexpected HTTP content type`, `BLOCKED_EVIDENCE`). No new code was committed; deferred scalability/engine findings remain open. See [EXP-BATCH-01-R1 completion report](../reviews/EXP-BATCH-01-R1_COMPLETION_REPORT.md). Do not treat the older candidate hashes below as this Cloud candidate; no data was acquired and no real research was run.

**Last updated:** 2026-12-16 (Asia/Ho_Chi_Minh)  
**Active authorization:** `R1-DO-045` (`EXP-BATCH-01` — `PARTIAL_WITH_BLOCKERS` / Software Foundation `READY_FOR_INDEPENDENT_QA`)  
**Repository / Branch:** `quan0604/ai_trading_copilot` / `research/r1-xauusd-quant-to-bot`  
**Candidate Code HEAD (pre-report):** `7f24a2fda094f5c0c8832cf3629e4de232c880e3`  
**Exploratory Code+Config+Protocol Hash:** `c4daa5c97ec772afd5ac4becc3c1278e906f875d7c4975428b85f127ee06d67f`

## 1. Stream Separation

| Stream | Scope | Current Status |
|---|---|---|
| **Stream A (Manual Copilot)** | `A-SPEC-001` candidate `611cc0e078fcfbd2d6f91ae3af130eddfeed233d` | `OFFLINE_VERIFIED` — untouched; awaiting PO compile & runtime (`A-GATE-001`) |
| **Stream B (Official R1 Quantitative)** | OANDA `XAUUSD.sml` DEV `[2025-01-01Z, 2026-01-01Z)` / HOLDOUT | `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY` — untouched by exploratory batch |
| **Exploratory Branch (`HISTDATA-XAUUSD-ASCII-TICK-V1`)** | Independent HistData XAUUSD research (`EXP-001`..`EXP-120`) | Software Foundation `READY_FOR_INDEPENDENT_QA`; Live Data `BLOCKED_EVIDENCE` (`EXP-020` pilot `2024-08`) |

## 2. Exploratory Work Packages (`R1-EXP-001`)

| Package | Description | Status | Notes |
|---|---|---|---|
| `EXP-001` | Protocol v1.1 & implementation roadmap | `ACCEPTED_WITH_CONDITIONS` (`R1-DO-035`) | Frozen (`9fbf2ae8...`) |
| `EXP-010` | HistData source adapter v1.2.1 | `ACCEPTED_WITH_NON_BLOCKING_FINDINGS` (`EXP-010-R3`) | Frozen (`3b62c103...`) |
| `EXP-020` | Bounded acquisition & QA-03 operational controls | `PARTIAL_WITH_BLOCKERS` (`BLOCKED_EVIDENCE` on live pilot) | Preflight `C:\histdata_xauusd_external` PASS (`57.25 GB` free, hard-link OK); pilot `2024-08` failed after 2 attempts (`unexpected HTTP content type`, likely session cookie/Referer check blocked by frozen `adapter.py` v1.2.1). Offline tests PASS. |
| `EXP-030` | Dual-timezone normalization (`TZ-PROVIDER-EST`, `TZ-NEW-YORK`), gap inventory, `m-1` spreads | `READY_FOR_INDEPENDENT_QA` | Synthetic & DST fold/nonexistent/collision verified |
| `EXP-050` | Market engine, Bid-only OHLC, Wilder ATR(14), warm-up `>=100 D1 / >=200 M15`, look-ahead guard | `READY_FOR_INDEPENDENT_QA` | Synthetic & look-ahead tests PASS |
| `EXP-060` | H1 (`H1-G08`) & H2 (`H2-G09`) baseline engines & quote-side price-distance simulator | `READY_FOR_INDEPENDENT_QA` | Golden hand-calculated H1/H2 ledgers & R1-T10/T13/T30 PASS |
| `EXP-065` | Fixed 18-cell H1 (`H1-G01`..`H1-G18`) & H2 (`H2-G01`..`H2-G18`) configs | `READY_FOR_INDEPENDENT_QA` | Exact configs & loaders verified |
| `EXP-070` | Fixed-Bid spread stress, `m-1` cost stress, `CAL-RETRO` (`RETROSPECTIVE_NON_PIT`) | `READY_FOR_INDEPENDENT_QA` | Single-count spread, `COST_INPUT_MISSING`, `CALENDAR_INPUT_MISSING` verified |
| `EXP-080` | Locked `T0`–`T4` matrix runner, deterministic fingerprint, fail-closed `EXP-090` guard, CLIs | `READY_FOR_INDEPENDENT_QA` | Real-data execution fail-closed (`EXECUTION_BLOCKED_PRE_QA`) |
| `EXP-090` | Independent pre-result logic QA sign-off | `NOT_STARTED` | Required before unlocking real-data `EXP-100` |
| `EXP-100` | Staged T1–T4 real exploratory execution | `EXECUTION_BLOCKED_PRE_QA` | Never executed in `EXP-BATCH-01` |
| `EXP-110`..`EXP-120` | Post-result reconciliation & MT5 transferability | `NOT_STARTED` | Downstream of `EXP-100` |
