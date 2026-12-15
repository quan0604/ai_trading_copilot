# R1-DATA-002-R1 Data Pipeline Remediation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Eliminate every false-positive `DATA_READY` path in the R1 MT5 data exporter, validator, MQL5 calendar exporter, and `.gitignore` (findings `F08–F16`, `PLAN-F01–04`, and `DO8-F01–04`).

**Architecture:** Harden `tools/r1_mt5_data_export.py` so every partition records `timestamp_basis`, fetch/filter/write reconciliation counts, and identity-locked resume metadata without mutating existing manifests on conflict. Harden `tools/r1_data_validator.py` to enforce finite/positive/non-negative-spread quotes, `raw_ts_ms`↔`utc_ts_ms` consistency, real warm-up and session/bucket coverage, structured Calendar PIT & Cost/Symbol authority manifests, and exact SHA-256 + row-count readback. Fix `tools/mql5/R1_ExportEconomicCalendar.mq5` (`raw_iso_server` without `Z`, `FileWrite` checks, lookup error counters) and `.gitignore` (`*.csv.gz` + path safety).

**Tech Stack:** Python 3.13, `pytest`, `zoneinfo`, `csv`/`gzip`/`hashlib`/`json`, MQL5 (`R1_ExportEconomicCalendar.mq5`), Git.

**Spec:**
- `AGENTS.md`, `docs/DECISIONS.md` (`R1-DO-006`, `R1-DO-007`, `R1-DO-008`)
- `docs/research/R1_TASK_BREAKDOWN.md` (`R1-DATA-002-R1`)
- `docs/research/R1_RISK_REGISTER.md` (`F08–F16`, `PLAN-F01–04`)
- `docs/research/R1_DATA_MANIFEST.md`, `R1_CALENDAR_MANIFEST.md`, `R1_COST_MODEL_MANIFEST.md`, `R1_SYMBOL_SPECIFICATION.md`

## Global Constraints

- Worktree: `C:\ai-trading-copilot-worktrees\r1-prereg-lock` on branch `research/r1-xauusd-quant-to-bot` (base HEAD `3b6e962f809cf2669a9d137dea5d9bfcd8ec6a26`). Do not touch main workspace.
- Do not modify frozen baseline files (`baseline/**`, `configs/02_CONFIG_PRESETS.json`, `docs/research/R1_PREREGISTRATION.md`).
- Do not run full MT5 acquisition, modify MT5 terminal settings, approve M1 fallback, build DEV engine, or declare Data Readiness Gate PASS.
- Never commit raw CSV/CSV.GZ data, logs, or credentials; verify with `git check-ignore -v` and `git add --dry-run -A`.
- All changes must have regression tests, negative tests, positive controls, `CHANGELOG.md` entry, and `docs/reviews/R1-DATA-002-R1_REMEDIATION_REPORT.md`.

## Review Focus

1. **Sparse November DST fold (`05:10Z` → `06:20Z`)**: Without a backward jump in server wall time (`08:10` → `08:20`), `prev_utc_ms` alone cannot detect the fold; exporter/validator must flag or verify `timestamp_basis` and reject impossible spring-forward gap timestamps (`09:00–09:59` server on 2nd Sunday of March).
2. **Silent `NaN` / `+Inf` / `-Inf` / `Ask < Bid` pass-through**: Python comparisons with `NaN` return `False`, and `negative_spreads` was previously unlinked from `data_ready`; every non-finite, non-positive, or negative-spread quote must block `DATA_READY`.
3. **222-row combined false-positive mock**: 12 rows at `00:00Z` on the 1st of each month + 210 rows at 12h intervals + 250d `EUR LOW` calendar + `row_count=1` mismatch + `Ask < Bid`/`NaN`/`Inf` must fail on every individual axis and in combination.
4. **Resume metadata mutation before validation**: `run_export()` previously overwrote `manifest["metadata"]` before checking identity/bounds; any conflict (`mode`, `symbol`, `server`, `currency`, `timezone_authority`, `symbol_spec`) must raise before touching `manifest.json`.
5. **Uncompressed/compressed raw data outside `data/`**: `*.csv.gz` was not in `.gitignore`; both `.gitignore` and exporter output path checks must prevent accidental tracking.

---

### Task 1: Timestamp Normalization, DST Fold/Gap & Basis Verification (`F08`)

**Files:**
- Modify: `tools/r1_mt5_data_export.py`
- Modify: `tools/r1_data_validator.py`
- Test: `tests/test_r1_data_export.py`

**Interfaces:**
- Produces: `server_epoch_ms_to_utc_ms(raw_ts_ms: int, *, is_dst_fold: bool | None = None) -> tuple[int, int]` (raises `ValueError` on spring-forward gap), `is_spring_forward_gap_server_ms(raw_ts_ms: int) -> bool`, `TIMESTAMP_BASIS = "MT5_SERVER_EPOCH_GD0_TZ_NY_CLOSE"`
- Consumes: `r1_mt5_data_export.server_epoch_ms_to_utc_ms`, `r1_mt5_data_export.utc_ms_to_server_epoch_ms` in `r1_data_validator.py`

- [ ] **Step 1: Write failing tests for F08**

```python
def test_f08_spring_forward_gap_rejected_and_validator_detects_double_offset(tmp_path: Path):
    # 2025-03-09 09:30 server time is inside US spring-forward gap (08:59 srv = 06:59Z -> 10:00 srv = 07:00Z)
    gap_srv_ms = int(dt.datetime(2025, 3, 9, 9, 30, tzinfo=UTC).timestamp() * 1000)
    with pytest.raises(ValueError, match="spring-forward gap"):
        exp.server_epoch_ms_to_utc_ms(gap_srv_ms)

    # Double-offset row in CSV (raw_ts_ms vs utc_ts_ms mismatch) must fail validator
    # Build minimal manifest + tick CSV where utc_ts_ms != server_epoch_ms_to_utc_ms(raw_ts_ms)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -B -m pytest -q -p no:cacheprovider tests/test_r1_data_export.py -k test_f08`
Expected: FAIL (`server_epoch_ms_to_utc_ms` silently returns `(cand2_ms, 2)` instead of raising `ValueError`).

- [ ] **Step 3: Implement DST gap guard, integer ms helpers, and validator timestamp consistency check**

In `tools/r1_mt5_data_export.py`:
- Add `TIMESTAMP_BASIS = "MT5_SERVER_EPOCH_GD0_TZ_NY_CLOSE"`.
- Add `datetime_to_utc_ms(value: dt.datetime) -> int` using integer seconds + `microsecond // 1000` (no float drift).
- In `server_epoch_ms_to_utc_ms`: when `not valid3 and not valid2`, raise `ValueError(f"Timestamp {raw_ts_ms} falls in GD0_TZ_NY_CLOSE spring-forward gap")`.
- Store `"timestamp_basis": TIMESTAMP_BASIS` in `manifest["metadata"]`.
In `tools/r1_data_validator.py`:
- Add `timestamp_errors: int = 0` to `ValidationReport`.
- Verify `manifest["metadata"].get("timestamp_basis") == TIMESTAMP_BASIS`.
- For each row, check `raw_ts_ms` (or `int(raw_ts_s) * 1000`) -> `server_epoch_ms_to_utc_ms` matches `utc_ts_ms` and `server_offset_h` (allowing fold ambiguity `is_dst_fold=True/False` only during Nov fold hour), and `utc_iso` matches `utc_ts_ms`. Increment `report.timestamp_errors` on mismatch and require `timestamp_errors == 0` in `data_ready`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -B -m pytest -q -p no:cacheprovider tests/test_r1_data_export.py -k test_f08`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tools/r1_mt5_data_export.py tools/r1_data_validator.py tests/test_r1_data_export.py
git commit -m "fix(R1-DATA-002-R1): enforce DST gap guard and timestamp basis verification (F08)"
```

---

### Task 2: Empty Data vs API Error vs Verified Holiday (`F09`)

**Files:**
- Modify: `tools/r1_mt5_data_export.py`
- Modify: `tools/r1_data_validator.py`
- Test: `tests/test_r1_data_export.py`

**Interfaces:**
- Produces: `PartitionRecord.status` in `{"VERIFIED", "EMPTY_HOLIDAY", "EMPTY_UNVERIFIED", "FAILED"}`, `session_authority: dict[str, Any] | None` parameter in `validate_dataset(...)`

- [ ] **Step 1: Write failing tests for F09**

```python
def test_f09_api_error_empty_unverified_and_holiday_authority(tmp_path: Path):
    # 1) Empty array with MT5 last_error != (1, "Success") must be FAILED, not EMPTY_HOLIDAY
    # 2) Empty array with (1, "Success") on a weekday without session_authority must be EMPTY_UNVERIFIED
    # 3) Filtered-to-zero rows (fetched > 0, written == 0) must be EMPTY_UNVERIFIED
    # 4) Validator must fail data_ready if any trading weekday is EMPTY_UNVERIFIED or unverified EMPTY_HOLIDAY
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -B -m pytest -q -p no:cacheprovider tests/test_r1_data_export.py -k test_f09`
Expected: FAIL (`EMPTY_HOLIDAY` is assigned unconditionally on `row_count == 0` and ignored by validator).

- [ ] **Step 3: Implement F09 status separation and session authority checks**

In `tools/r1_mt5_data_export.py`:
- In `_fetch_with_retry`: treat `result is None` OR `last_err[0] != 1` as API failure (retry and return `None, last_err` if exhausted).
- In `export_partition`: when `row_count == 0`:
  - Set `status = "EMPTY_HOLIDAY"` ONLY if `chunk_start.weekday() == 5` (Saturday, full-day market closed) or explicitly listed in `verified_holidays`; otherwise set `status = "EMPTY_UNVERIFIED"` with `error = "no_rows_without_holiday_authority"` (or `"all_fetched_rows_out_of_bounds"`).
In `tools/r1_data_validator.py`:
- Add `unverified_empty_partitions: int = 0` to `ValidationReport`.
- Accept `session_authority: dict[str, Any] | None = None` (containing `verified_holidays: list[str]` for weekdays).
- On `EMPTY_UNVERIFIED`: increment `unverified_empty_partitions`, set `manifest_ok = False`, append error.
- On `EMPTY_HOLIDAY`: if `part_id` is a weekday (`Mon..Fri`) and not in `session_authority.get("verified_holidays", [])`, increment `unverified_empty_partitions`, set `manifest_ok = False`, append error.
- Update `test_retry_empty_resume_and_no_overwrite` in `tests/test_r1_data_export.py` to assert `EMPTY_UNVERIFIED` on `2025-01-01` (Wednesday) without holiday authority, and `EMPTY_HOLIDAY` when `verified_holidays={"2025-01-01"}` is supplied.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -B -m pytest -q -p no:cacheprovider tests/test_r1_data_export.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tools/r1_mt5_data_export.py tools/r1_data_validator.py tests/test_r1_data_export.py
git commit -m "fix(R1-DATA-002-R1): separate API errors, unverified empty, and verified holidays (F09)"
```

---

### Task 3: Quote Validity, NaN/Inf, Negative Spread & OHLC Checks (`F10`)

**Files:**
- Modify: `tools/r1_data_validator.py`
- Test: `tests/test_r1_data_export.py`

**Interfaces:**
- Produces: `_parse_finite_float(val: Any) -> float | None` in `tools/r1_data_validator.py`

- [ ] **Step 1: Write failing tests for F10**

```python
@pytest.mark.parametrize("bad_bid,bad_ask", [
    ("nan", "2650.4"),
    ("2650.1", "nan"),
    ("inf", "2650.4"),
    ("2650.1", "-inf"),
    ("0.0", "2650.4"),
    ("-1.0", "2650.4"),
    ("2.0", "1.0"),  # negative spread
])
def test_f10_blocks_nonfinite_nonpositive_and_negative_spread_quotes(tmp_path: Path, bad_bid: str, bad_ask: str):
    # Each single bad quote must cause invalid_quotes > 0 or negative_spreads > 0 and verdict != DATA_READY_*
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -B -m pytest -q -p no:cacheprovider tests/test_r1_data_export.py -k test_f10`
Expected: FAIL (`nan`, `inf`, and `ask < bid` do not block `data_ready`).

- [ ] **Step 3: Implement finite/positive/spread/OHLC validation**

In `tools/r1_data_validator.py`:
- Add `_parse_finite_float(val: Any) -> float | None` using `math.isfinite`.
- For `ticks`: if `bid is None` or `ask is None` or `bid <= 0.0` or `ask <= 0.0`, increment `report.invalid_quotes += 1`; elif `ask < bid`, increment `report.negative_spreads += 1`.
- For `m1`: parse `o, h, l, c` with `_parse_finite_float`; if any is `None`, `min <= 0.0`, `h < max(o, c, l)`, or `l > min(o, c, h)`, increment `report.invalid_quotes += 1`.
- Add `and report.negative_spreads == 0` to `data_ready`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -B -m pytest -q -p no:cacheprovider tests/test_r1_data_export.py -k test_f10`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tools/r1_data_validator.py tests/test_r1_data_export.py
git commit -m "fix(R1-DATA-002-R1): block NaN, Inf, non-positive quotes and negative spreads (F10)"
```

---

### Task 4: Partition Completeness, Real Warm-Up & Session Coverage (`F11`)

**Files:**
- Modify: `tools/r1_data_validator.py`
- Test: `tests/test_r1_data_export.py`

**Interfaces:**
- Produces: `ValidationReport.missing_partitions: int`, `ValidationReport.coverage_errors: list[str]`, `ValidationReport.prev_close_ready: bool`, `ValidationReport.atr_d1_seed_ready: bool`, `ValidationReport.atr_m15_seed_ready: bool`

- [ ] **Step 1: Write failing tests for F11**

```python
def test_f11_rejects_sparse_12_month_and_sparse_warmup_mocks(tmp_path: Path):
    # 1) 222-row sparse mock (12 monthly 00:00Z rows + 210 12h warm-up rows) must NOT return DATA_READY
    # 2) Positive control: synthetic full-coverage dataset (ticks and m1) with >=100 complete D1 bars,
    #    >=200 complete M15 bars, expected trading days & H1/H2/20Z windows returns DATA_READY_*
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -B -m pytest -q -p no:cacheprovider tests/test_r1_data_export.py -k test_f11`
Expected: FAIL (sparse 222-row mock passes `dev_months_covered == 12` and `warmup_ok`).

- [ ] **Step 3: Implement partition completeness, real warm-up & session coverage**

In `tools/r1_data_validator.py`:
- Check partition continuity across `[2024-07-01, 2026-01-01)` (or `requested_start_utc..requested_end_utc` covering warm-up + DEV): every UTC day must have a partition entry in `manifest["partitions"]`.
- Warm-up quality:
  - Track per-D1-day M15 bucket count before `DEV_START`; a D1 bar counts toward warm-up only if it has sufficient intraday coverage (e.g. `>= 16` distinct UTC hours / `>= 60` M15 buckets on normal weekdays) and valid close (`prevClose` available).
  - Require `>= 100` completed D1 warm-up bars (plus `prevClose` -> `atr_d1_seed_ready`) and `>= 200` completed M15 warm-up bars (`atr_m15_seed_ready`).
- DEV 2025 coverage:
  - Every expected trading weekday (`Mon..Fri` in 2025 not in `verified_holidays`) must have H1 Asian window coverage (`>= 1` bar/tick in `00:00–08:00Z` with minimum M5 bucket density), H2 window coverage (`07:00–16:45Z`), and `20:00Z` exit window coverage, and `dev_trading_days >= 245` (accounting for ~250+ weekdays minus verified US/market holidays).
  - Require `missing_partitions == 0`, `len(coverage_errors) == 0`, `prev_close_ready`, `atr_d1_seed_ready`, `atr_m15_seed_ready` in `data_ready`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -B -m pytest -q -p no:cacheprovider tests/test_r1_data_export.py -k test_f11`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tools/r1_data_validator.py tests/test_r1_data_export.py
git commit -m "fix(R1-DATA-002-R1): enforce partition continuity, real warm-up and session coverage (F11)"
```

---

### Task 5: Calendar Point-in-Time Authority Manifest (`F12`)

**Files:**
- Modify: `tools/r1_data_validator.py`
- Test: `tests/test_r1_data_export.py`

**Interfaces:**
- Consumes: `calendar_authority: dict[str, Any] | None = None` in `validate_dataset(...)` (replacing bare `calendar_point_in_time_verified: bool`)

- [ ] **Step 1: Write failing tests for F12**

```python
def test_f12_calendar_pit_authority_rejects_eur_low_and_hash_mismatch(tmp_path: Path):
    # 1) 250 days of EUR LOW events must NOT yield calendar_status == "VERIFIED"
    # 2) Valid USD calendar without calendar_authority manifest (or mismatched calendar_sha256 / missing known_at_utc)
    #    must remain BLOCKED_DATA_AUTHORITY
    # 3) Valid USD calendar + matching calendar_authority manifest -> calendar_status == "VERIFIED"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -B -m pytest -q -p no:cacheprovider tests/test_r1_data_export.py -k test_f12`
Expected: FAIL (`validate_dataset` still uses `calendar_point_in_time_verified: bool` and counts EUR LOW days).

- [ ] **Step 3: Implement Calendar Authority Manifest verification**

In `tools/r1_data_validator.py`:
- Replace `calendar_point_in_time_verified: bool = False` with `calendar_authority: dict[str, Any] | None = None` (and CLI `--calendar-authority-json` instead of bare `--calendar-pit-verified`).
- Track `usd_cal_days` (days with USD events) separately from all-currency `cal_days`, plus `verified_no_event_days` from `calendar_authority`.
- Verify `calendar_authority` has `point_in_time_verified is True`, non-empty `source`, `known_at_utc`, and `calendar_sha256 == sha256_file(calendar_csv)`.
- Require `usd_cal_days + verified_no_event_days >= 250` (and `calendar_high_impact_usd > 0`) for `calendar_status = "VERIFIED"`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -B -m pytest -q -p no:cacheprovider tests/test_r1_data_export.py -k test_f12`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tools/r1_data_validator.py tests/test_r1_data_export.py
git commit -m "fix(R1-DATA-002-R1): enforce Calendar PIT authority manifest and USD filtering (F12)"
```

---

### Task 6: Historical Cost, Symbol Spec Lock & M1 Spread Sufficiency (`F13`, `PLAN-F03`)

**Files:**
- Modify: `tools/r1_mt5_data_export.py`
- Modify: `tools/r1_data_validator.py`
- Test: `tests/test_r1_data_export.py`

**Interfaces:**
- Produces: `EXPECTED_CURRENCY = "USD"`, `EXPECTED_SYMBOL_SPEC` constants in `r1_mt5_data_export.py`; `cost_authority: dict[str, Any] | None = None`, `symbol_spec_authority: dict[str, Any] | None = None` in `validate_dataset(...)`

- [ ] **Step 1: Write failing tests for F13 & PLAN-F03**

```python
def test_f13_and_plan_f03_reject_wrong_currency_missing_cost_authority_and_insufficient_m1_spread(tmp_path: Path):
    # 1) verify_demo_environment rejects currency != "USD" and mismatched contract_size/digits/point
    # 2) validate_dataset blocks DATA_READY when cost_authority or symbol_spec_authority for 2025 is missing
    # 3) mode="m1" blocks DATA_READY_M1_FALLBACK when any required trading hour UTC (00..21, 23) has < 30 spread samples (e.g. 29)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -B -m pytest -q -p no:cacheprovider tests/test_r1_data_export.py -k test_f13`
Expected: FAIL (`verify_demo_environment` does not check `currency == "USD"` or contract spec; `validate_dataset` does not check cost/symbol authority or M1 spread sample counts).

- [ ] **Step 3: Implement symbol/currency lock, cost authority, and M1 spread sufficiency**

In `tools/r1_mt5_data_export.py`:
- Add `EXPECTED_CURRENCY = "USD"` and verify `currency == EXPECTED_CURRENCY`, `digits == 3`, `point == 0.001`, `trade_contract_size == 100.0`, `volume_min == 0.001`, `volume_step == 0.001`, `trade_stops_level == 35`, `trade_calc_mode == 0` in `verify_demo_environment`.
In `tools/r1_data_validator.py`:
- Add `cost_authority_ok: bool = False`, `symbol_spec_ok: bool = False`, `m1_spread_ok: bool = True`, `authority_errors: list[str]`.
- Verify `symbol_spec_authority` matches `XAUUSD.sml` / `USD` / `100.0` / `0.001` / `35` for 2025.
- Verify `cost_authority` covers `2025` (`period == "2025"`, commission/fee/swap verified); for `mode == "m1"`, verify `hourly_spread_samples` has `>= 30` samples for every active trading hour UTC (`0..21, 23`), otherwise flag `SPREAD_DATA_INSUFFICIENT` and set `m1_spread_ok = False`.
- Require `cost_authority_ok`, `symbol_spec_ok`, and `(mode != "m1" or m1_spread_ok)` in `data_ready`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -B -m pytest -q -p no:cacheprovider tests/test_r1_data_export.py -k test_f13`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tools/r1_mt5_data_export.py tools/r1_data_validator.py tests/test_r1_data_export.py
git commit -m "fix(R1-DATA-002-R1): lock XAUUSD.sml/USD spec and verify 2025 cost & M1 spread authority (F13, PLAN-F03)"
```

---

### Task 7: Row Count Reconciliation, Readback & Resume Identity Protection (`F14`, `F15`)

**Files:**
- Modify: `tools/r1_mt5_data_export.py`
- Modify: `tools/r1_data_validator.py`
- Test: `tests/test_r1_data_export.py`

**Interfaces:**
- Produces: `ManifestIdentityError(RuntimeError)` in `tools/r1_mt5_data_export.py`; `PartitionRecord.fetched_count`, `PartitionRecord.filtered_out_count`, `PartitionRecord.filter_reasons`

- [ ] **Step 1: Write failing tests for F14 & F15**

```python
def test_f14_row_count_mismatch_rejected_even_with_valid_sha(tmp_path: Path):
    # Partition has 2 rows on disk and matching SHA-256, but manifest claims row_count=1 -> manifest_ok is False

def test_f15_resume_identity_conflict_does_not_mutate_manifest(tmp_path: Path):
    # Export 1 day in mode="ticks" -> capture manifest.json bytes
    # Attempt resume with different symbol/bounds/timezone/spec -> raises ManifestIdentityError/PartitionOverwriteError
    # Assert manifest.json bytes on disk are 100% unchanged
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -B -m pytest -q -p no:cacheprovider tests/test_r1_data_export.py -k "test_f14 or test_f15"`
Expected: FAIL (`validate_dataset` ignores `rec["row_count"]`; `run_export` overwrites `manifest["metadata"]` before checking identity).

- [ ] **Step 3: Implement readback reconciliation and pre-write resume identity check**

In `tools/r1_mt5_data_export.py`:
- Add `ManifestIdentityError(RuntimeError)`.
- Add `fetched_count: int = 0`, `filtered_out_count: int = 0`, `filter_reasons: dict[str, int] | None = None` to `PartitionRecord` (with defaults so backward-compatible).
- In `export_partition`: track `fetched_count`, `filtered_out_count`, verify `fetched_count == filtered_out_count + row_count`, and read back the written `.csv` / `.csv.gz` file to assert `readback_rows == row_count` before setting `status="VERIFIED"`.
- In `run_export`: BEFORE overwriting `manifest["metadata"]`, if `manifest.get("metadata")` exists, verify `mode`, `symbol`, `server`, `company`, `currency`, `timezone_authority`, `timestamp_basis`, and `symbol_spec` match; raise `ManifestIdentityError` without calling `save_manifest` on mismatch.
In `tools/r1_data_validator.py`:
- Count `part_rows` per partition; after iterating the CSV, assert `part_rows == rec.get("row_count")`. If mismatch, set `manifest_ok = False` and append error.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -B -m pytest -q -p no:cacheprovider tests/test_r1_data_export.py -k "test_f14 or test_f15"`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tools/r1_mt5_data_export.py tools/r1_data_validator.py tests/test_r1_data_export.py
git commit -m "fix(R1-DATA-002-R1): add readback row reconciliation and immutable-on-conflict resume (F14, F15)"
```

---

### Task 8: MQL5 Calendar Exporter (`F16`, `PLAN-F01`, `PLAN-F02`) & Git/Path Hygiene (`PLAN-F04`)

**Files:**
- Modify: `tools/mql5/R1_ExportEconomicCalendar.mq5`
- Modify: `.gitignore`
- Modify: `tools/r1_mt5_data_export.py`
- Test: `tests/test_r1_data_export.py`

- [ ] **Step 1: Write failing tests for F16 & PLAN-F01..04**

```python
def test_f16_and_plan_f01_f02_f04_hygiene(tmp_path: Path):
    # 1) Static assertions on R1_ExportEconomicCalendar.mq5:
    #    - raw_iso_server does NOT call FormatIsoUtc(srv_ts) (no trailing 'Z' on server time)
    #    - tracks event_lookup_errors, country_lookup_errors, write_errors
    #    - checks FileWrite(...) == 0 before incrementing written
    #    - checks reconciliation total == written + filtered_currency + event_lookup_errors + country_lookup_errors + write_errors
    # 2) git check-ignore confirms *.csv.gz (outside tests/fixtures/) is ignored by .gitignore
    # 3) validate_output_path_safety rejects path traversal ('..')
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -B -m pytest -q -p no:cacheprovider tests/test_r1_data_export.py -k test_f16`
Expected: FAIL (`FormatIsoUtc(srv_ts)` is present, no error counters, `*.csv.gz` not ignored).

- [ ] **Step 3: Fix MQL5 calendar exporter, `.gitignore`, and path safety**

- In `tools/mql5/R1_ExportEconomicCalendar.mq5`:
  - Add `FormatIsoServer(const datetime ts, const int offset_h)` (or `YYYY-MM-DDTHH:MM:SS+02:00` / `+03:00`, no `Z`) and `ServerOffsetHours(const datetime srv_ts, const datetime utc_ts)` column `server_offset_h`.
  - Track `event_lookup_errors`, `country_lookup_errors`, `filtered_currency`, `write_errors`.
  - Check `if(FileWrite(...) == 0) { write_errors++; continue; }` before `written++`.
  - Reconcile `total` vs `written + filtered_currency + event_lookup_errors + country_lookup_errors + write_errors` and log `INCOMPLETE` error if `event_lookup_errors > 0 || country_lookup_errors > 0 || write_errors > 0`.
- In `.gitignore`: add `*.csv.gz` under raw data exclusions (and `!tests/fixtures/**/*.csv.gz`).
- In `tools/r1_mt5_data_export.py`: add `validate_safe_relative_path` rejecting `..` or absolute `relative_path` in manifest/validator.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -B -m pytest -q -p no:cacheprovider tests/test_r1_data_export.py`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tools/mql5/R1_ExportEconomicCalendar.mq5 .gitignore tools/r1_mt5_data_export.py tests/test_r1_data_export.py
git commit -m "fix(R1-DATA-002-R1): fix MQL5 calendar exporter, path safety and gitignore (F16, PLAN-F01..04)"
```

---

### Task 9: Remediation Report, CHANGELOG & Verification

**Files:**
- Create: `docs/reviews/R1-DATA-002-R1_REMEDIATION_REPORT.md`
- Modify: `CHANGELOG.md`

- [ ] **Step 1: Run full test suite & git hygiene checks**

Run: `python -B -m pytest -q -p no:cacheprovider tests/`
Run: `git status -sb`
Run: `git add --dry-run -A`
Expected: All tests PASS, no raw data or `.ex5`/log files staged.

- [ ] **Step 2: Write `docs/reviews/R1-DATA-002-R1_REMEDIATION_REPORT.md` and update `CHANGELOG.md`**

Include:
- Finding -> Diff -> Test -> Output -> Limitations table covering `F08–F16`, `PLAN-F01–04`, `DO8-F01–04`.
- Scope of `PLAN-F01..04` presented for Tech Lead classification.
- Explicit statement that Data Readiness Gate remains `DATA_PARTIAL` / `BLOCKED_DATA_AUTHORITY` (no full acquisition, no terminal changes).
- `CHANGELOG.md` entry with date, `R1-DATA-002-R1`, modified files, reason, and SHA-256 before/after.

- [ ] **Step 3: Commit, push to `research/r1-xauusd-quant-to-bot`, and verify remote SHA**

```bash
git add docs/reviews/R1-DATA-002-R1_REMEDIATION_REPORT.md CHANGELOG.md
git commit -m "docs(R1-DATA-002-R1): add remediation report and changelog"
git push origin research/r1-xauusd-quant-to-bot
git ls-remote origin refs/heads/research/r1-xauusd-quant-to-bot
```

Expected: Local HEAD SHA equals Remote SHA. Stop at `READY_FOR_REVIEW`.
