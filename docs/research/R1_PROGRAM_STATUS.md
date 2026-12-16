# R1 Program Status

**Last updated:** 2026-12-16 (Asia/Ho_Chi_Minh)  
**Active authorization:** `R1-DO-045` (`EXP-BATCH-01` in progress)  
**Branch:** `research/r1-xauusd-quant-to-bot`

## 1. Stream Separation

| Stream | Scope | Current Status |
|---|---|---|
| **Stream A (Manual Copilot)** | `A-SPEC-001` candidate `611cc0e078fcfbd2d6f91ae3af130eddfeed233d` | `OFFLINE_VERIFIED` — awaiting PO compile & runtime (`A-GATE-001`) |
| **Stream B (Official R1 Quantitative)** | OANDA `XAUUSD.sml` DEV `[2025-01-01Z, 2026-01-01Z)` / HOLDOUT | `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY` — untouched by exploratory batch |
| **Exploratory Branch (`HISTDATA-XAUUSD-ASCII-TICK-V1`)** | Independent HistData XAUUSD research (`EXP-001`..`EXP-120`) | `IN_PROGRESS` — `EXP-BATCH-01` implementation batch active |

## 2. Exploratory Work Packages (`R1-EXP-001`)

| Package | Description | Status |
|---|---|---|
| `EXP-001` | Protocol v1.1 & implementation roadmap | `ACCEPTED_WITH_CONDITIONS` (`R1-DO-035`) |
| `EXP-010` | HistData source adapter v1.2.1 | `ACCEPTED_WITH_NON_BLOCKING_FINDINGS` (`EXP-010-R3`) |
| `EXP-020`..`EXP-080` | Acquisition, normalization, market engine, H1/H2, grids, cost/calendar, runner/freeze | `IN_PROGRESS` (`R1-DO-045`) |
| `EXP-090` | Independent pre-result logic QA sign-off | `NOT_STARTED` (blocks real-data `EXP-100`) |
| `EXP-100` | Staged T1–T4 real exploratory execution | `EXECUTION_BLOCKED_PRE_QA` |
| `EXP-110`..`EXP-120` | Post-result reconciliation & MT5 transferability | `NOT_STARTED` |
