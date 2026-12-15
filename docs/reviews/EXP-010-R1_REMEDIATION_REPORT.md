# EXP-010-R1 — HistData Adapter Hardening

**Status:** `READY_FOR_REVIEW`
**Authorization:** R1-DO-037
**Repository/branch:** `quan0604/ai_trading_copilot` / `research/r1-xauusd-quant-to-bot`
**Base HEAD:** `6c98efbbc986e184909b9cbfa51eeb94e7550727`

## Findings addressed

- **F01:** Parse HistData raw timestamp `YYYYMMDD HHMMSSNNN`, validate calendar/time fields, preserve source string unchanged; tests reject legacy and malformed formats.
- **F02:** Duplicate/order tracking is bounded-memory (previous tick/timestamp only); sorted stream permits duplicate records to be adjacent. Duplicate/out-of-order inputs fail closed.
- **F03:** Downloads use a same-directory temporary file, validate before atomic hard-link publication, and never overwrite a pre-existing destination. Failure removes only the temporary file. Destination must be `.zip`; parent path is resolved and archive members are never extracted.
- **F04:** Manifest records raw archive SHA-256/bytes, CSV and status member hashes, parser/schema versions, source month, status/HTTP provenance, timestamp range, row count and quality counters. Manifest creation checks hash and byte-count against the download record.
- **F05:** Resume checks require every immutable input field on both sides and reject missing, empty, or changed fields.
- **F06:** Downloader supports GET or URL-encoded POST for the free browser flow without persisting/logging submitted token values. Mocked responses cover valid ZIP POST, HTTP-body rejection, host/protocol and publication safety.
- **F07:** Enforces the `XAUUSD_T_YYYYMM` CSV month, tick timestamp month, required single status member, and non-empty CSV. Includes first/last source-month boundary fixtures.

Protocol v1.1, implementation plan, P01/R1 tooling and production code were not modified. No timezone conversion, archive download, backtest, or DEV/HOLDOUT access occurred.

## Test evidence

- Focused: `python -m pytest -q tests/test_exp010_histdata.py` — **10 passed**.
- Full regression: `python -m pytest -q` — **192 passed, 1 upstream pytest/anyio deprecation warning**.
- Raw smoke test: unavailable; no pilot ZIP exists under `/workspace/shared` in this environment. Synthetic ZIP fixtures cover parser and download behavior.

Independent QA should review mocked HTTP semantics, atomic-publication assumptions for the target filesystem, and manifest schema before EXP-020 acquisition.
