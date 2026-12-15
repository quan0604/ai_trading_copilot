# EXP-010 — HistData Source Adapter

**Status:** `READY_FOR_REVIEW`
**Authorization:** R1-DO-036 (implements R1-DO-035 acceptance)
**Repository/branch:** `quan0604/ai_trading_copilot` / `research/r1-xauusd-quant-to-bot`
**Base HEAD:** `eac72958e4ec5acbb5c2c5ddcd30811c5dace756`
**Locked protocol SHA-256:** `9fbf2ae84e10966fecc9b5c70b86d90847c65d7b6e24743c15c3334662b0b907`

## Handoff

- Added `src/exploratory/histdata/adapter.py`: bounded-memory ZIP member streaming, strict four-field Generic ASCII rows, exact `Decimal` Bid/Ask/Volume, unchanged source timestamp text, physical line sequence, duplicate and order rejection, archive/member safety checks, CRC validation, archive SHA-256 and JSON manifest creation, free-flow URL downloader, and immutable-input resume checks.
- Added synthetic positive/negative tests in `tests/test_exp010_histdata.py`; no raw dataset was downloaded or committed.
- Recorded acceptance and downstream constraints in `docs/decisions/R1-DO-035_EXP_PROTOCOL_ACCEPTANCE.md`. Protocol and implementation plan remain unchanged.

## Test evidence

Command: `python -m unittest discover -s tests -p 'test_exp010_histdata.py' -v`
Result: **5 tests passed** (streaming/exact Decimal/raw timestamp/physical sequence; malformed schema and quotes; duplicate/out-of-order; path traversal and corrupt ZIP; resume conflict).

Broader regression: `python -m pytest -q` — **187 passed, 1 upstream deprecation warning** (pytest installed in the ephemeral environment because it was absent initially). No timezone conversion, backtest, DEV/HOLDOUT access, or full acquisition was performed.

## Limitations for QA

The downloader accepts a HistData HTTPS download URL supplied by the free browser flow; session/form-token discovery is intentionally outside this adapter. Manifest records zero duplicate/out-of-order counts because invalid data fails closed during parsing. Reviewer should verify failure semantics and manifest expectations before downstream acquisition.

## Acceptance status

Adapter implementation and offline synthetic evidence are ready for independent QA. Downstream conditions: EXP-060 is engine/tests only until EXP-090 QA; verified D1 session closures must be distinguished from data gaps; exploratory execution exceptions do not establish R1 equivalence. No result is a research or R1 gate.
