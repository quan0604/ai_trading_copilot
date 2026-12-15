#!/usr/bin/env python3
"""Streaming data & calendar validator for R1-DATA-002.

Validates manifest SHA-256 integrity, tick/M1 quote validity, monotonic UTC
ordering, duplicate timestamp sequence preservation, warm-up bar counts
(>= 100 D1 17:00 NY, >= 200 M15), DEV 2025 coverage (month/day/hour, H1/H2/20:00Z),
and USD High-Impact Economic Calendar authority.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import json
import math
import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator
from zoneinfo import ZoneInfo

from r1_mt5_data_export import (
    DATASET_ID,
    EXPECTED_COMPANY,
    EXPECTED_CURRENCY,
    EXPECTED_SERVER,
    EXPECTED_SYMBOL,
    EXPECTED_SYMBOL_SPEC,
    TIMESTAMP_BASIS,
    TIMEZONE_AUTHORITY,
    TZ_MAPPING_HASH,
    datetime_to_utc_ms,
    load_manifest,
    parse_utc_iso,
    sha256_file,
    validate_safe_relative_path,
)

UTC = dt.timezone.utc
NY_TZ = ZoneInfo("America/New_York")
LONDON_TZ = ZoneInfo("Europe/London")
WARMUP_START_DATE = dt.date(2024, 7, 1)
DEV_START = dt.datetime(2025, 1, 1, 0, 0, tzinfo=UTC)
DEV_END = dt.datetime(2026, 1, 1, 0, 0, tzinfo=UTC)
REPO_TRUSTED_AUTHORITY_ROOT = Path(__file__).resolve().parents[1] / "docs" / "decisions"
REPO_APPROVED_BROKER_PROBE_SHA256S: frozenset[str] = frozenset()
# Only a separately approved DO decision may populate this registry.
REPO_APPROVED_M1_DECISION_SHA256S: frozenset[str] = frozenset()
# Independently approved artifact hashes. Empty until the Decision Owner approves evidence.
REPO_APPROVED_SESSION_SHA256S: frozenset[str] = frozenset()
REPO_APPROVED_SPREAD_SOURCE_SHA256S: frozenset[str] = frozenset()


@dataclass
class ValidationReport:
    mode: str
    manifest_ok: bool = True
    manifest_errors: list[str] = field(default_factory=list)
    total_rows: int = 0
    invalid_quotes: int = 0
    negative_spreads: int = 0
    non_monotonic_ts: int = 0
    duplicate_ts_rows: int = 0
    timestamp_errors: int = 0
    out_of_session_rows: int = 0
    unverified_empty_partitions: int = 0
    missing_partitions: int = 0
    extra_partitions: int = 0
    coverage_errors: list[str] = field(default_factory=list)
    warmup_d1_count: int = 0
    warmup_m15_count: int = 0
    warmup_prev_close: float | None = None
    warmup_atr_d1_seed: float | None = None
    warmup_atr_m15_seed: float | None = None
    prev_close_ready: bool = False
    atr_d1_seed_ready: bool = False
    atr_m15_seed_ready: bool = False
    warmup_ok: bool = False
    dev_months_covered: int = 0
    dev_trading_days: int = 0
    dev_hours_covered: dict[int, int] = field(default_factory=dict)
    h1_window_days: int = 0
    h2_window_days: int = 0
    exit_20z_days: int = 0
    calendar_status: str = "BLOCKED_DATA_AUTHORITY"
    calendar_days_covered: int = 0
    calendar_high_impact_usd: int = 0
    cost_authority_ok: bool = False
    symbol_spec_ok: bool = False
    session_authority_ok: bool = False
    m1_spread_ok: bool = True
    authority_errors: list[str] = field(default_factory=list)
    readiness_scope: str = "SYNTHETIC_OR_UNVERIFIED_PROVENANCE"
    verdict: str = "DATA_PARTIAL"


def _parse_finite_float(val: Any) -> float | None:
    """Parse a float value and return None if unparseable or non-finite (NaN/Inf)."""
    try:
        x = float(val)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def _iter_csv_rows(path: Path) -> Iterator[dict[str, str]]:
    opener = gzip.open if path.name.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            yield row


def _row_timestamp_valid(row: dict[str, str], mode: str, utc_ms: int) -> bool:
    """Verify Python MT5 UTC epoch row consistency: raw_ts == utc_ts_ms, offset_h == 0, utc_iso matches."""
    try:
        raw_ms = int(row["raw_ts_ms"]) if mode == "ticks" else int(row["raw_ts_s"]) * 1000
        offset_h = int(row["server_offset_h"])
        utc_iso_str = row["utc_iso"]
    except (KeyError, TypeError, ValueError):
        return False

    try:
        parsed_iso_ms = datetime_to_utc_ms(parse_utc_iso(utc_iso_str))
    except ValueError:
        return False
    if parsed_iso_ms != utc_ms:
        return False

    return raw_ms == utc_ms and offset_h == 0


def _expected_d1_m15_buckets(
    d1_day: dt.date,
    *,
    sunday_open_ny_hour: int = 18,
    rollover_ny_hour: int = 17,
    early_close_utc_hhmm: str | None = None,
) -> tuple[set[int], bool]:
    """Return (expected M15 buckets, is_partial_boundary) for a 17:00 America/New_York D1 session."""
    prev_day = d1_day - dt.timedelta(days=1)
    open_ny_hour = sunday_open_ny_hour if d1_day.weekday() == 0 else rollover_ny_hour + 1
    sess_start = dt.datetime.combine(prev_day, dt.time(open_ny_hour, 0), tzinfo=NY_TZ).astimezone(UTC)
    if early_close_utc_hhmm:
        hh, mm = (int(x) for x in early_close_utc_hhmm.split(":"))
        sess_end = dt.datetime.combine(d1_day, dt.time(hh, mm), tzinfo=UTC)
    else:
        sess_end = dt.datetime.combine(d1_day, dt.time(rollover_ny_hour, 0), tzinfo=NY_TZ).astimezone(UTC)

    warmup_floor = dt.datetime.combine(WARMUP_START_DATE, dt.time(0, 0), tzinfo=UTC)
    is_partial_boundary = sess_start < warmup_floor
    if is_partial_boundary:
        sess_start = warmup_floor

    buckets: set[int] = set()
    cur = sess_start
    while cur < sess_end:
        buckets.add(datetime_to_utc_ms(cur) // 900_000)
        cur += dt.timedelta(minutes=15)
    return buckets, is_partial_boundary


def _verify_broker_probe_evidence(
    broker_probe_evidence: Any,
    *,
    trusted_authority_root: Path | None,
    data_dir: Path,
    manifest_path: Path,
    partitions: dict[str, Any],
    mode: str,
) -> tuple[bool, list[str]]:
    if trusted_authority_root is None or not isinstance(broker_probe_evidence, dict):
        return False, []
    try:
        trusted_authority_root.resolve().relative_to(data_dir.resolve())
        return False, ["trusted_authority_root must be outside data_dir"]
    except ValueError:
        pass
    if trusted_authority_root.resolve() != REPO_TRUSTED_AUTHORITY_ROOT.resolve():
        return False, ["trusted_authority_root is not the DO-approved repository trust boundary"]
    probe_errs = _verify_evidence_file_hash(
        broker_probe_evidence,
        sha_keys=("sha256",),
        path_key="probe_path",
        name="broker_probe_evidence",
        base_dir=trusted_authority_root,
    )
    if probe_errs:
        return False, probe_errs
    if str(broker_probe_evidence.get("sha256", "")).strip().lower() not in REPO_APPROVED_BROKER_PROBE_SHA256S:
        return False, ["broker_probe_evidence sha256 is not registered in DO-approved probe registry"]
    probe_data, p_errs = _load_json_evidence(
        broker_probe_evidence["probe_path"], trusted_authority_root, "broker_probe_evidence"
    )
    if p_errs or probe_data is None:
        return False, p_errs
    errs: list[str] = []
    checks = (
        ("account_trade_mode", 0),
        ("server", EXPECTED_SERVER),
        ("company", EXPECTED_COMPANY),
        ("currency", EXPECTED_CURRENCY),
        ("symbol", EXPECTED_SYMBOL),
        ("dataset_id", DATASET_ID),
        ("mode", mode),
    )
    for k, exp_v in checks:
        if probe_data.get(k) != exp_v:
            errs.append(f"broker_probe_evidence {k}={probe_data.get(k)!r} != {exp_v!r}")
    acq_s = probe_data.get("acquisition_start_utc")
    acq_e = probe_data.get("acquisition_end_utc")
    if not isinstance(acq_s, str) or not isinstance(acq_e, str):
        errs.append("broker_probe_evidence missing acquisition_start_utc / acquisition_end_utc")
    else:
        try:
            if parse_utc_iso(acq_s) > dt.datetime.combine(WARMUP_START_DATE, dt.time(0, 0), tzinfo=UTC) or parse_utc_iso(acq_e) < DEV_END:
                errs.append("broker_probe_evidence acquisition window does not cover [2024-07-01Z, 2026-01-01Z)")
        except ValueError:
            errs.append("broker_probe_evidence invalid acquisition_start_utc / acquisition_end_utc")
    actual_manifest_sha = sha256_file(manifest_path)
    if probe_data.get("manifest_sha256") != actual_manifest_sha:
        errs.append("broker_probe_evidence manifest_sha256 mismatch")
    part_hashes = probe_data.get("partition_hashes")
    if not isinstance(part_hashes, dict):
        errs.append("broker_probe_evidence missing partition_hashes dict")
    else:
        for pid, prec in partitions.items():
            if prec.get("status") == "VERIFIED":
                if part_hashes.get(pid) != prec.get("sha256"):
                    errs.append(f"broker_probe_evidence partition_hashes mismatch for {pid}")
                    break
    return len(errs) == 0, errs


def london_open_utc_hour(day: dt.date) -> int:
    """Return London Open UTC hour (7 in BST, 8 in GMT) for a given UTC date."""
    noon_london = dt.datetime.combine(day, dt.time(12, 0), tzinfo=LONDON_TZ)
    offset = noon_london.utcoffset()
    return 7 if (offset is not None and offset.total_seconds() == 3600) else 8


def _update_bar_ohlc(
    bars: dict[Any, list[float]],
    key: Any,
    o: float,
    h: float,
    l: float,
    c: float,
) -> None:
    if key not in bars:
        bars[key] = [o, h, l, c]
    else:
        bar = bars[key]
        if h > bar[1]:
            bar[1] = h
        if l < bar[2]:
            bar[2] = l
        bar[3] = c


def _compute_wilder_atr_seed(bars: list[tuple[float, float, float, float]], period: int = 14) -> float | None:
    """Compute Wilder ATR seed from chronological (O, H, L, C) bars; returns None if insufficient."""
    if len(bars) < period + 1:
        return None
    trs: list[float] = []
    for i in range(1, len(bars)):
        _, h, l, _ = bars[i]
        prev_c = bars[i - 1][3]
        tr = max(h - l, abs(h - prev_c), abs(l - prev_c))
        if not math.isfinite(tr):
            return None
        trs.append(tr)
    if len(trs) < period:
        return None
    atr = sum(trs[:period]) / period
    for tr in trs[period:]:
        atr = ((atr * (period - 1)) + tr) / period
    return atr if (math.isfinite(atr) and atr > 0.0) else None


def _is_in_active_ny_session(
    utc_ms: int,
    *,
    sunday_open_ny_hour: int = 18,
    rollover_ny_hour: int = 17,
    early_close_times: dict[str, str] | None = None,
) -> bool:
    """Return True if utc_ms falls inside active 24/5 OANDA NY-close trading session."""
    sec_part, ms_part = divmod(utc_ms, 1000)
    u_dt = dt.datetime.fromtimestamp(sec_part, tz=UTC) + dt.timedelta(milliseconds=ms_part)
    ny_dt = u_dt.astimezone(NY_TZ)
    wd = ny_dt.weekday()
    if wd == 5:
        return False
    if wd == 6 and ny_dt.hour < sunday_open_ny_hour:
        return False
    if wd == 4 and ny_dt.hour >= rollover_ny_hour:
        return False
    if wd < 4 and ny_dt.hour == rollover_ny_hour:
        return False
    if early_close_times:
        ec = early_close_times.get(u_dt.date().isoformat())
        if isinstance(ec, str) and ":" in ec:
            hh, mm = (int(x) for x in ec.split(":"))
            if u_dt.time() >= dt.time(hh, mm):
                return False
    return True


def ny_trading_day_key(utc_ms: int) -> dt.date:
    """Assign a UTC millisecond timestamp to its 17:00 America/New_York D1 bar date.

    A D1 bar closes at 17:00 America/New_York; ticks at or after 17:00 NY belong
    to the next trading day's D1 bar.
    """
    ny_dt = dt.datetime.fromtimestamp(utc_ms / 1000.0, tz=UTC).astimezone(NY_TZ)
    if ny_dt.hour >= 17:
        return (ny_dt + dt.timedelta(days=1)).date()
    return ny_dt.date()


def _read_calendar_pit(calendar_csv: Path) -> tuple[set[dt.date], int, list[str]]:
    """Shared DEV calendar row and decision-cutoff contract for export and validation."""
    days: set[dt.date] = set()
    high = 0
    errors: list[str] = []
    for encoding in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            content = calendar_csv.read_text(encoding=encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        return days, high, ["Unable to decode calendar CSV"]
    reader = csv.DictReader(content.splitlines())
    fields = set(reader.fieldnames or [])
    if not ({"utc_iso", "scheduled_utc"} & fields) or not {"currency", "importance"} <= fields:
        return days, high, ["Calendar CSV missing required PIT columns"]
    if "known_at_utc" not in fields:
        errors.append("Calendar CSV missing known_at_utc column")
    for row in reader:
        stamp = row.get("utc_iso") or row.get("scheduled_utc")
        try:
            event = parse_utc_iso(stamp or "")
        except (ValueError, AttributeError):
            errors.append("Invalid calendar event timestamp")
            continue
        if not DEV_START <= event < DEV_END or (row.get("currency") or "").upper() != "USD":
            continue
        days.add(event.date())
        if (row.get("importance") or "").upper() in ("HIGH", "CALENDAR_IMPORTANCE_HIGH", "3"):
            high += 1
        known = row.get("known_at_utc")
        try:
            known_dt = parse_utc_iso(known or "")
            lo = dt.datetime.combine(event.date(), dt.time(london_open_utc_hour(event.date())), tzinfo=UTC)
            cutoff = event
            if lo <= event <= lo + dt.timedelta(hours=4):
                cutoff = min(cutoff, lo)
            h2_start = dt.datetime.combine(event.date(), dt.time(6, 30), tzinfo=UTC)
            h2_end = dt.datetime.combine(event.date(), dt.time(17, 30), tzinfo=UTC)
            if h2_start <= event <= h2_end:
                cutoff = min(cutoff, event - dt.timedelta(minutes=30))
            if known_dt > cutoff:
                errors.append(f"Decision window PIT violation: known_at_utc={known} > cutoff={cutoff.isoformat()} for {stamp}")
        except (ValueError, AttributeError):
            errors.append(f"Missing or invalid calendar row known_at_utc={known!r} for {stamp}")
    return days, high, errors


def _verify_calendar_authority(
    calendar_authority: Any,
    calendar_csv: Path,
    usd_cal_days: set[dt.date],
    *,
    base_dir: Path | None = None,
) -> tuple[bool, int, list[str]]:
    """Verify Calendar Point-in-Time authority manifest and explicit verified no-event dates."""
    if calendar_authority is None:
        return False, 0, []
    if not isinstance(calendar_authority, dict):
        return False, 0, ["Invalid calendar_authority: expected JSON object"]

    errs: list[str] = []
    if calendar_authority.get("point_in_time_verified") is not True:
        errs.append("Calendar authority point_in_time_verified is not True")

    pit_method = calendar_authority.get("pit_method") or calendar_authority.get("evidence_ref")
    if not isinstance(pit_method, str) or not pit_method.strip():
        errs.append("Calendar authority missing pit_method or evidence_ref (Boolean-only authority rejected)")

    if calendar_authority.get("retroactive_revision_detected") is True:
        errs.append("Calendar authority flagged retroactive_revision_detected=True")

    source = calendar_authority.get("source")
    if not isinstance(source, str) or not source.strip():
        errs.append("Calendar authority missing non-empty source")

    known_at = calendar_authority.get("known_at_utc")
    if not isinstance(known_at, str) or not known_at.strip():
        errs.append("Calendar authority missing non-empty known_at_utc")
    else:
        try:
            known_dt = parse_utc_iso(known_at)
            if known_dt >= DEV_END:
                errs.append(f"Calendar authority retrospective known_at_utc={known_at!r} >= DEV_END")
        except ValueError:
            errs.append(f"Calendar authority invalid known_at_utc: {known_at!r}")

    expected_sha = calendar_authority.get("calendar_sha256")
    actual_sha = sha256_file(calendar_csv)
    if not isinstance(expected_sha, str) or expected_sha != actual_sha:
        errs.append(f"Calendar SHA-256 mismatch: {expected_sha!r} != {actual_sha!r}")

    raw_no_event = calendar_authority.get("verified_no_event_days")
    if not isinstance(raw_no_event, (list, tuple, set)):
        errs.append("Calendar authority verified_no_event_days must be an explicit list of YYYY-MM-DD dates (bare count rejected)")
        verified_no_event_days = 0
    else:
        valid_no_event_dates: set[str] = set()
        for item in raw_no_event:
            try:
                d_val = dt.date.fromisoformat(str(item))
            except ValueError:
                errs.append(f"Calendar authority invalid verified_no_event_days date: {item!r}")
                continue
            if not (DEV_START.date() <= d_val < DEV_END.date()):
                errs.append(f"Calendar authority verified_no_event_days date outside 2025: {item!r}")
                continue
            valid_no_event_dates.add(d_val.isoformat())
        usd_day_strs = {d.isoformat() for d in usd_cal_days}
        verified_no_event_days = len(valid_no_event_dates - usd_day_strs)
        if verified_no_event_days > 0:
            no_ev_errs = _verify_evidence_file_hash(
                calendar_authority,
                sha_keys=("no_event_evidence_sha256",),
                path_key="no_event_evidence_path",
                name="calendar_no_event",
                base_dir=base_dir,
            )
            errs.extend(no_ev_errs)
            if not no_ev_errs and isinstance(calendar_authority.get("no_event_evidence_path"), str):
                ev_data, c_errs = _load_json_evidence(
                    calendar_authority["no_event_evidence_path"], base_dir, "calendar_no_event"
                )
                errs.extend(c_errs)
                if ev_data is not None:
                    ev_dates = ev_data.get("verified_no_event_days", ev_data.get("dates"))
                    if not isinstance(ev_dates, list) or not (valid_no_event_dates <= {str(x) for x in ev_dates}):
                        errs.append("calendar_no_event evidence content does not cover claimed verified_no_event_days")

    return len(errs) == 0, verified_no_event_days, errs


def _verify_effective_period_and_provenance(
    auth: dict[str, Any],
    name: str,
    *,
    base_dir: Path | None = None,
) -> list[str]:
    errs: list[str] = []
    source = auth.get("source") or auth.get("provenance")
    if not isinstance(source, str) or not source.strip():
        errs.append(f"{name} missing non-empty source/provenance")
    errs.extend(
        _verify_evidence_file_hash(
            auth,
            sha_keys=("sha256", "evidence_sha256"),
            path_key="evidence_path",
            name=name,
            base_dir=base_dir,
        )
    )
    eff_from = auth.get("effective_from_utc")
    eff_to = auth.get("effective_to_utc")
    if not isinstance(eff_from, str) or not isinstance(eff_to, str):
        errs.append(f"{name} missing effective_from_utc / effective_to_utc")
    else:
        try:
            f_dt = parse_utc_iso(eff_from)
            t_dt = parse_utc_iso(eff_to)
            if f_dt > DEV_START or t_dt < DEV_END:
                errs.append(f"{name} effective period [{eff_from}, {eff_to}) does not cover DEV 2025")
        except ValueError:
            errs.append(f"{name} invalid effective_from_utc / effective_to_utc")
    return errs


def _verify_historical_evidence_identity(
    evidence: dict[str, Any], authority: dict[str, Any], name: str
) -> list[str]:
    """Bind a historical artifact to its claimed broker, identity and effective window."""
    errors = []
    for key, expected in (
        ("symbol", EXPECTED_SYMBOL), ("currency", EXPECTED_CURRENCY),
        ("server", EXPECTED_SERVER), ("period", "2025"),
        ("source", authority.get("source")),
    ):
        if not isinstance(expected, str) or not expected.strip() or evidence.get(key) != expected:
            errors.append(f"{name} evidence content mismatch or missing {key}")
    try:
        start = parse_utc_iso(evidence["effective_from_utc"])
        end = parse_utc_iso(evidence["effective_to_utc"])
        if (start > DEV_START or end < DEV_END or start >= end
                or evidence["effective_from_utc"] != authority.get("effective_from_utc")
                or evidence["effective_to_utc"] != authority.get("effective_to_utc")):
            errors.append(f"{name} evidence content effective period mismatch")
    except (KeyError, TypeError, AttributeError, ValueError):
        errors.append(f"{name} evidence content missing or invalid effective period")
    return errors


def _verify_symbol_spec_authority(
    symbol_spec_authority: Any,
    *,
    base_dir: Path | None = None,
) -> tuple[bool, list[str]]:
    """Verify 2025 symbol & contract specification authority against EXPECTED_SYMBOL_SPEC."""
    if symbol_spec_authority is None:
        return False, ["Missing symbol_spec_authority for 2025"]
    if not isinstance(symbol_spec_authority, dict):
        return False, ["Invalid symbol_spec_authority: expected JSON object"]

    errs: list[str] = []
    hash_errs = _verify_effective_period_and_provenance(symbol_spec_authority, "symbol_spec_authority", base_dir=base_dir)
    errs.extend(hash_errs)
    if symbol_spec_authority.get("period") != "2025":
        errs.append(f"symbol_spec_authority period={symbol_spec_authority.get('period')!r} != '2025'")
    if symbol_spec_authority.get("symbol") != EXPECTED_SYMBOL:
        errs.append(
            f"symbol_spec_authority symbol={symbol_spec_authority.get('symbol')!r} != {EXPECTED_SYMBOL!r}"
        )
    if symbol_spec_authority.get("currency") != EXPECTED_CURRENCY:
        errs.append(
            f"symbol_spec_authority currency={symbol_spec_authority.get('currency')!r} != {EXPECTED_CURRENCY!r}"
        )

    float_fields = {"point", "contract_size", "volume_min", "volume_step"}
    for key, exp_val in EXPECTED_SYMBOL_SPEC.items():
        actual = symbol_spec_authority.get(key)
        if key in float_fields:
            parsed = _parse_finite_float(actual) if not isinstance(actual, bool) else None
            if parsed is None or abs(parsed - float(exp_val)) > 1e-9:
                errs.append(f"symbol_spec_authority {key}={actual!r} != {exp_val!r}")
        else:
            if isinstance(actual, bool) or actual != exp_val:
                errs.append(f"symbol_spec_authority {key}={actual!r} != {exp_val!r}")

    if not hash_errs and isinstance(symbol_spec_authority.get("evidence_path"), str):
        ev_data, c_errs = _load_json_evidence(symbol_spec_authority["evidence_path"], base_dir, "symbol_spec_authority")
        errs.extend(c_errs)
        if ev_data is not None:
            errs.extend(_verify_historical_evidence_identity(ev_data, symbol_spec_authority, "symbol_spec_authority"))
            for key, exp_val in EXPECTED_SYMBOL_SPEC.items():
                ev_val = ev_data.get(key)
                if key in float_fields:
                    parsed = _parse_finite_float(ev_val) if not isinstance(ev_val, bool) else None
                    if parsed is None or abs(parsed - float(exp_val)) > 1e-9:
                        errs.append(f"symbol_spec_authority evidence content mismatch or missing {key}")
                elif isinstance(ev_val, bool) or ev_val != exp_val:
                    errs.append(f"symbol_spec_authority evidence content mismatch or missing {key}")

    return len(errs) == 0, errs


def _verify_spread_measurements(table: dict[str, Any], authority: dict[str, Any]) -> list[str]:
    """Recalculate hourly counts and medians from dated bid/ask measurements."""
    errors: list[str] = []
    if (table.get("symbol") != EXPECTED_SYMBOL or table.get("server") != EXPECTED_SERVER
            or table.get("period") != "2026-01..2026-10"
            or table.get("unit") not in ("points", "USD")
            or not isinstance(table.get("source"), str) or not table["source"].strip()):
        errors.append("cost_authority_spread_table invalid identity, source, unit or 2026 period")
    quotes = table.get("measurements")
    if not isinstance(quotes, list) or not quotes:
        return errors + ["cost_authority_spread_table missing quote measurements"]
    by_hour: dict[str, list[float]] = defaultdict(list)
    months: set[int] = set()
    seen: set[str] = set()
    seen_measurements: dict[tuple[dt.datetime, float, float], dict[str, Any]] = {}
    source_records: dict[str, dict[str, Any]] = {}
    used_sequences: set[str] = set()
    # Only a separately approved source artifact can establish distinct source sequences.
    source_sha = table.get("source_evidence_sha256")
    if isinstance(source_sha, str) and source_sha.lower() in REPO_APPROVED_SPREAD_SOURCE_SHA256S:
        hash_errors = _verify_evidence_file_hash(
            table, sha_keys=("source_evidence_sha256",), path_key="source_evidence_path",
            name="spread_source", base_dir=REPO_TRUSTED_AUTHORITY_ROOT)
        if not hash_errors:
            source, load_errors = _load_json_evidence(
                table["source_evidence_path"], REPO_TRUSTED_AUTHORITY_ROOT, "spread_source")
            if (not load_errors and source and source.get("symbol") == EXPECTED_SYMBOL
                    and source.get("server") == EXPECTED_SERVER and source.get("source") == table.get("source")
                    and isinstance(source.get("measurements"), list)):
                for item in source["measurements"]:
                    if isinstance(item, dict) and isinstance(item.get("source_sequence"), str):
                        seq = item["source_sequence"]
                        if seq in source_records:
                            return errors + ["cost_authority_spread_table duplicate source sequence"]
                        source_records[seq] = item
    for q in quotes:
        try:
            if not isinstance(q, dict):
                raise ValueError
            quote_id = q["quote_id"]
            if not isinstance(quote_id, str) or not quote_id.strip() or quote_id in seen:
                raise ValueError
            stamp = parse_utc_iso(q["utc"])
            if not dt.datetime(2026, 1, 1, tzinfo=UTC) <= stamp < dt.datetime(2026, 11, 1, tzinfo=UTC):
                raise ValueError
            bid = _parse_finite_float(q["bid"]) if not isinstance(q["bid"], bool) else None
            ask = _parse_finite_float(q["ask"]) if not isinstance(q["ask"], bool) else None
            if bid is None or ask is None or bid <= 0 or ask < bid:
                raise ValueError
            key = (stamp, bid, ask)
            seq = q.get("source_sequence")
            source_row = source_records.get(seq) if isinstance(seq, str) else None
            independently_identified = (source_row is not None and seq not in used_sequences
                and source_row.get("utc") == q["utc"] and source_row.get("bid") == q["bid"]
                and source_row.get("ask") == q["ask"])
            if key in seen_measurements:
                previous = seen_measurements[key]
                if not independently_identified or not previous.get("_independently_identified"):
                    return errors + ["cost_authority_spread_table duplicate timestamp/bid/ask without independent source identity"]
            if independently_identified:
                used_sequences.add(seq)
            seen_measurements[key] = {"_independently_identified": independently_identified}
            seen.add(quote_id)
            months.add(stamp.month)
            spread = (ask - bid) / float(EXPECTED_SYMBOL_SPEC["point"]) if table.get("unit") == "points" else ask - bid
            by_hour[str(stamp.hour)].append(spread)
        except (KeyError, TypeError, AttributeError, ValueError, OverflowError):
            return errors + ["cost_authority_spread_table invalid or duplicate quote measurement"]
    if months != set(range(1, 11)):
        errors.append("cost_authority_spread_table measurements do not cover January-October 2026")
    counts = table.get("hourly_spread_samples")
    medians = table.get("hourly_spread_medians")
    if not isinstance(counts, dict) or not isinstance(medians, dict):
        return errors + ["cost_authority_spread_table missing hourly counts or medians"]
    if counts != authority.get("hourly_spread_samples"):
        errors.append("cost_authority_spread_table hourly counts mismatch authority")
    required = {str(h) for h in (*range(22), 23)}
    if not required <= set(by_hour) or set(counts) != set(by_hour) or set(medians) != set(by_hour):
        errors.append("cost_authority_spread_table hourly coverage mismatch")
    for hour, values in by_hour.items():
        count = counts.get(hour)
        median = medians.get(hour)
        parsed = _parse_finite_float(median) if not isinstance(median, bool) else None
        if (isinstance(count, bool) or not isinstance(count, int) or count != len(values)
                or (hour in required and count < 30) or parsed is None
                or not math.isclose(parsed, statistics.median(values), rel_tol=1e-9, abs_tol=1e-7)):
            errors.append(f"cost_authority_spread_table count or median mismatch for hour {hour}")
    if any(isinstance(v, int) and not isinstance(v, bool) and v < 30 for v in counts.values()):
        errors.append("SPREAD_DATA_INSUFFICIENT")
    return errors


def _verify_cost_authority(
    cost_authority: Any,
    mode: str,
    *,
    base_dir: Path | None = None,
    trusted_authority_root: Path | None = None,
) -> tuple[bool, bool, list[str]]:
    """Verify 2025 historical cost authority, evidence content, and trusted DO M1 authorization."""
    if cost_authority is None:
        return False, mode != "m1", ["Missing cost_authority for 2025"]
    if not isinstance(cost_authority, dict):
        return False, mode != "m1", ["Invalid cost_authority: expected JSON object"]

    errs: list[str] = []
    hash_errs = _verify_effective_period_and_provenance(cost_authority, "cost_authority", base_dir=base_dir)
    errs.extend(hash_errs)
    if cost_authority.get("period") != "2025":
        errs.append(f"cost_authority period={cost_authority.get('period')!r} != '2025'")

    parsed_costs: dict[str, float] = {}
    for cost_field in ("commission_usd", "fee_usd", "swap_long", "swap_short"):
        val = cost_authority.get(cost_field)
        parsed = _parse_finite_float(val) if not isinstance(val, bool) else None
        if parsed is None:
            errs.append(f"cost_authority missing finite numeric {cost_field}")
        else:
            parsed_costs[cost_field] = parsed

    if not hash_errs and isinstance(cost_authority.get("evidence_path"), str):
        ev_data, c_errs = _load_json_evidence(cost_authority["evidence_path"], base_dir, "cost_authority")
        errs.extend(c_errs)
        if ev_data is not None:
            errs.extend(_verify_historical_evidence_identity(ev_data, cost_authority, "cost_authority"))
            for cost_field, expected_num in parsed_costs.items():
                if cost_field not in ev_data:
                    errs.append(f"cost_authority evidence content missing {cost_field}")
                else:
                    ev_num = _parse_finite_float(ev_data[cost_field]) if not isinstance(ev_data[cost_field], bool) else None
                    if ev_num is None or abs(ev_num - expected_num) > 1e-9:
                        errs.append(f"cost_authority evidence content mismatch for {cost_field}")

    verified_all = (
        cost_authority.get("verified") is True
        or (
            cost_authority.get("commission_verified") is True
            and cost_authority.get("fee_verified") is True
            and cost_authority.get("swap_verified") is True
        )
    )
    if not verified_all:
        errs.append(
            "cost_authority missing verified=True or all of commission_verified/fee_verified/swap_verified=True"
        )

    m1_spread_ok = True
    if mode == "m1":
        if cost_authority.get("m1_fallback_authorized") is not True:
            m1_spread_ok = False
            errs.append("cost_authority missing m1_fallback_authorized=True (DO authorization required)")
        auth_ref = cost_authority.get("m1_authorization_ref")
        if not isinstance(auth_ref, str) or not auth_ref.strip():
            m1_spread_ok = False
            errs.append("cost_authority missing m1_authorization_ref")
        if trusted_authority_root is not None and trusted_authority_root.resolve() != REPO_TRUSTED_AUTHORITY_ROOT.resolve():
            m1_spread_ok = False
            errs.append("cost_authority trusted root is not the DO-approved repository trust boundary")
        elif trusted_authority_root is not None and str(cost_authority.get("do_decision_sha256", "")).lower() not in REPO_APPROVED_M1_DECISION_SHA256S:
            m1_spread_ok = False
            errs.append("cost_authority M1 decision sha256 is not registered in DO-approved registry")
        elif trusted_authority_root is None:
            m1_spread_ok = False
            errs.append("cost_authority requires trusted_authority_root outside dataset_dir for M1 DO decision")
        else:
            do_errs = _verify_evidence_file_hash(
                cost_authority,
                sha_keys=("do_decision_sha256",),
                path_key="do_decision_path",
                name="cost_authority_do_decision",
                base_dir=trusted_authority_root,
            )
            if do_errs:
                m1_spread_ok = False
                errs.extend(do_errs)
            elif isinstance(cost_authority.get("do_decision_path"), str):
                do_file = validate_safe_relative_path(cost_authority["do_decision_path"], trusted_authority_root)
                if base_dir is not None:
                    try:
                        do_file.relative_to(base_dir.resolve())
                        m1_spread_ok = False
                        errs.append("Self-authored do_decision_path inside dataset_dir is forbidden")
                    except ValueError:
                        pass
                try:
                    do_obj = json.loads(do_file.read_text(encoding="utf-8"))
                    if (
                        do_obj.get("m1_fallback_authorized") is not True
                        or do_obj.get("symbol") != EXPECTED_SYMBOL
                        or do_obj.get("decision_id") != auth_ref
                        or do_obj.get("authorized_by") != "DECISION_OWNER"
                        or do_obj.get("status") != "APPROVED"
                        or (do_obj.get("dataset_id") != DATASET_ID and do_obj.get("scope") != DATASET_ID)
                    ):
                        m1_spread_ok = False
                        errs.append(
                            "cost_authority do_decision_path missing DECISION_OWNER APPROVED M1 authorization for XAUUSD.sml"
                        )
                except (json.JSONDecodeError, AttributeError):
                    m1_spread_ok = False
                    errs.append("cost_authority do_decision_path must be valid JSON decision artifact")
        spread_errs = _verify_evidence_file_hash(
            cost_authority,
            sha_keys=("spread_table_sha256",),
            path_key="spread_table_path",
            name="cost_authority_spread_table",
            base_dir=base_dir,
        )
        if spread_errs:
            m1_spread_ok = False
            errs.extend(spread_errs)
        elif isinstance(cost_authority.get("spread_table_path"), str):
            sp_data, sp_c_errs = _load_json_evidence(
                cost_authority["spread_table_path"], base_dir, "cost_authority_spread_table"
            )
            if sp_c_errs or sp_data is None:
                m1_spread_ok = False
                errs.extend(sp_c_errs)
            else:
                spread_errors = _verify_spread_measurements(sp_data, cost_authority)
                if spread_errors:
                    m1_spread_ok = False
                    errs.extend(spread_errors)

    return len(errs) == 0 and m1_spread_ok, m1_spread_ok, errs


def _verify_evidence_file_hash(
    auth: dict[str, Any],
    *,
    sha_keys: tuple[str, ...],
    path_key: str,
    name: str,
    base_dir: Path | None,
) -> list[str]:
    errs: list[str] = []
    sha = None
    for k in sha_keys:
        if k in auth and auth[k] is not None:
            sha = auth[k]
            break
    if not isinstance(sha, str) or len(sha.strip()) != 64 or any(c not in "0123456789abcdefABCDEF" for c in sha.strip()):
        errs.append(f"{name} missing valid 64-char hex sha256")
        return errs
    ev_rel = auth.get(path_key)
    if not isinstance(ev_rel, str) or not ev_rel.strip():
        errs.append(f"{name} missing {path_key} for evidence hash verification")
        return errs
    if base_dir is None:
        errs.append(f"{name} cannot verify {path_key} without base_dir")
        return errs
    try:
        ev_file = validate_safe_relative_path(ev_rel, base_dir)
    except ValueError as exc:
        errs.append(f"{name} unsafe {path_key}: {exc}")
        return errs
    if not ev_file.exists():
        errs.append(f"{name} {path_key} not found: {ev_rel}")
        return errs
    errs = []
    actual_sha = sha256_file(ev_file)
    if actual_sha.lower() != sha.strip().lower():
        errs.append(f"{name} sha256 mismatch for {ev_rel}: {sha!r} != {actual_sha!r}")
    return errs


def _load_json_evidence(ev_rel: str, base_dir: Path | None, name: str) -> tuple[dict[str, Any] | None, list[str]]:
    if base_dir is None:
        return None, [f"{name} missing base_dir for evidence content verification"]
    try:
        ev_file = validate_safe_relative_path(ev_rel, base_dir)
        data = json.loads(ev_file.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return None, [f"{name} evidence content must be JSON object"]
        return data, []
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        return None, [f"{name} invalid evidence content ({ev_rel}): {exc}"]


def _verify_session_authority(
    session_authority: Any,
    *,
    base_dir: Path | None = None,
) -> tuple[bool, list[str]]:
    """Verify session authority manifest (source, evidence hash & content, verified_holidays)."""
    if session_authority is None:
        return False, ["Missing session_authority"]
    if not isinstance(session_authority, dict):
        return False, ["Invalid session_authority: expected JSON object"]

    errs: list[str] = []
    source = session_authority.get("source")
    if not isinstance(source, str) or not source.strip():
        errs.append("session_authority missing non-empty source")
    hash_errs = _verify_evidence_file_hash(
        session_authority,
        sha_keys=("sha256", "evidence_sha256"),
        path_key="evidence_path",
        name="session_authority",
        base_dir=base_dir,
    )
    errs.extend(hash_errs)
    holidays = session_authority.get("verified_holidays")
    if not isinstance(holidays, list):
        errs.append("session_authority missing verified_holidays list")
    else:
        for h in holidays:
            try:
                dt.date.fromisoformat(str(h))
            except ValueError:
                errs.append(f"session_authority invalid holiday date: {h!r}")
                break
        if not hash_errs and isinstance(session_authority.get("evidence_path"), str):
            ev_data, c_errs = _load_json_evidence(session_authority["evidence_path"], base_dir, "session_authority")
            errs.extend(c_errs)
            if ev_data is not None:
                overrides = (bool(holidays) or bool(session_authority.get("early_close_days"))
                             or bool(session_authority.get("early_close_times"))
                             or session_authority.get("sunday_open_ny_hour", 18) != 18
                             or session_authority.get("rollover_ny_hour", 17) != 17)
                if overrides:
                    sha = str(session_authority.get("sha256") or session_authority.get("evidence_sha256") or "").lower()
                    if sha not in REPO_APPROVED_SESSION_SHA256S:
                        errs.append("session_authority evidence is not registered in DO-approved session registry")
                    for key, expected in (("symbol", EXPECTED_SYMBOL), ("server", EXPECTED_SERVER), ("source", source)):
                        if ev_data.get(key) != expected:
                            errs.append(f"session_authority evidence missing or mismatched {key}")
                ev_holidays = ev_data.get("verified_holidays", ev_data.get("holidays"))
                if not isinstance(ev_holidays, list) or set(map(str, ev_holidays)) != set(map(str, holidays)):
                    errs.append("session_authority evidence content mismatch for verified_holidays")

                # QA-F01: bind schedule fields and early-close claims to session evidence.
                for sched_key, default_val in (("sunday_open_ny_hour", 18), ("rollover_ny_hour", 17)):
                    if sched_key in session_authority or sched_key in ev_data:
                        if session_authority.get(sched_key, default_val) != ev_data.get(sched_key, default_val):
                            errs.append(f"session_authority {sched_key} does not match evidence")

                ec_days = session_authority.get("early_close_days")
                ec_times = session_authority.get("early_close_times")
                if ec_days is not None:
                    if not isinstance(ec_days, list) or ec_days != ev_data.get("early_close_days"):
                        errs.append("session_authority early_close_days not verified by evidence")
                if ec_times is not None:
                    if not isinstance(ec_times, dict) or ec_times != ev_data.get("early_close_times"):
                        errs.append("session_authority early_close_times not verified by evidence")
                if ec_days is not None or ec_times is not None:
                    days_set = set(map(str, ec_days or []))
                    times_dict = ec_times if isinstance(ec_times, dict) else {}
                    if days_set != set(times_dict.keys()):
                        errs.append("session_authority early_close_days and early_close_times keys mismatch")
                    for d_str, hhmm in times_dict.items():
                        try:
                            dt.date.fromisoformat(str(d_str))
                            parts_t = str(hhmm).split(":")
                            if len(parts_t) != 2:
                                raise ValueError("bad hhmm")
                            dt.time(int(parts_t[0]), int(parts_t[1]))
                        except ValueError:
                            errs.append(f"session_authority invalid early_close_times entry: {d_str!r}={hhmm!r}")
    return len(errs) == 0, errs


def _partition_accounting_errors(rec: dict[str, Any], actual_rows: int, part_id: str) -> list[str]:
    fetched = rec.get("fetched_count")
    filtered = rec.get("filtered_out_count")
    reasons = rec.get("filter_reasons")
    valid_count = lambda n: isinstance(n, int) and not isinstance(n, bool) and n >= 0
    errors = []
    if not valid_count(fetched) or not valid_count(filtered) or fetched != actual_rows + filtered:
        errors.append(f"Partition {part_id} fetch accounting mismatch")
    if (not isinstance(reasons, dict)
            or any(k not in {"out_of_bounds"} or not valid_count(v) for k, v in reasons.items())
            or not valid_count(filtered) or sum(reasons.values()) != filtered):
        errors.append(f"Partition {part_id} filter_reasons invalid or sum mismatch")
    return errors


def validate_dataset(
    data_dir: Path,
    mode: str,
    *,
    calendar_csv: Path | None = None,
    calendar_authority: dict[str, Any] | None = None,
    session_authority: dict[str, Any] | None = None,
    cost_authority: dict[str, Any] | None = None,
    symbol_spec_authority: dict[str, Any] | None = None,
    trusted_authority_root: Path | None = None,
    broker_probe_evidence: dict[str, Any] | None = None,
    validation_mode: str = "broker",
) -> ValidationReport:
    """Validate exported tick or M1 dataset and optional USD 2025 calendar."""
    report = ValidationReport(mode=mode)
    manifest_path = data_dir / mode / "manifest.json"
    if not manifest_path.exists():
        report.manifest_ok = False
        report.manifest_errors.append(f"Missing manifest: {manifest_path}")
        report.verdict = "DATA_PARTIAL"
        return report

    manifest = load_manifest(manifest_path)
    metadata = manifest.get("metadata")
    if not isinstance(metadata, dict) or not metadata:
        report.manifest_ok = False
        report.manifest_errors.append("Missing or empty manifest metadata")
    else:
        meta_spec = metadata.get("symbol_spec") or {}
        identity_checks = (
            ("dataset_id", metadata.get("dataset_id"), DATASET_ID),
            ("mode", metadata.get("mode"), mode),
            ("timestamp_basis", metadata.get("timestamp_basis"), TIMESTAMP_BASIS),
            ("timezone_authority", metadata.get("timezone_authority"), TIMEZONE_AUTHORITY),
            ("tz_mapping_hash", metadata.get("tz_mapping_hash"), TZ_MAPPING_HASH),
            ("symbol", meta_spec.get("symbol"), EXPECTED_SYMBOL),
            ("server", meta_spec.get("server"), EXPECTED_SERVER),
            ("company", meta_spec.get("company"), EXPECTED_COMPANY),
            ("currency", meta_spec.get("currency"), EXPECTED_CURRENCY),
        )
        for field_name, actual_val, expected_val in identity_checks:
            if actual_val != expected_val:
                report.manifest_ok = False
                report.manifest_errors.append(
                    f"Manifest metadata '{field_name}' mismatch: {actual_val!r} != {expected_val!r}"
                )
        req_start_str = metadata.get("requested_start_utc")
        req_end_str = metadata.get("requested_end_utc")
        if not isinstance(req_start_str, str) or not isinstance(req_end_str, str):
            report.manifest_ok = False
            report.manifest_errors.append("Manifest metadata missing requested_start_utc or requested_end_utc")
        else:
            try:
                rs_dt = parse_utc_iso(req_start_str)
                re_dt = parse_utc_iso(req_end_str)
                warmup_start_dt = dt.datetime.combine(WARMUP_START_DATE, dt.time(0, 0), tzinfo=UTC)
                if rs_dt > warmup_start_dt or re_dt < DEV_END:
                    report.coverage_errors.append(
                        f"Manifest metadata requested_start_utc/end_utc [{req_start_str}, {req_end_str}) "
                        f"does not cover [2024-07-01T00:00:00Z, 2026-01-01T00:00:00Z)"
                    )
            except ValueError:
                report.manifest_ok = False
                report.manifest_errors.append("Manifest metadata invalid requested_start_utc or requested_end_utc")

        auth_refs = metadata.get("authority_refs")
        required_ref_keys = ("session_sha256", "calendar_sha256", "cost_sha256", "symbol_spec_sha256")
        if not isinstance(auth_refs, dict) or not auth_refs:
            report.authority_errors.append("Manifest metadata missing required authority_refs")
        else:
            ref_pairs = (
                ("session_sha256", (session_authority or {}).get("sha256")),
                ("calendar_sha256", (calendar_authority or {}).get("calendar_sha256")),
                ("cost_sha256", (cost_authority or {}).get("sha256")),
                ("symbol_spec_sha256", (symbol_spec_authority or {}).get("sha256")),
            )
            for ref_key, actual_auth_sha in ref_pairs:
                if ref_key not in auth_refs or not auth_refs[ref_key]:
                    report.authority_errors.append(f"Manifest authority_refs missing '{ref_key}'")
                elif not actual_auth_sha or auth_refs[ref_key] != actual_auth_sha:
                    report.manifest_ok = False
                    report.manifest_errors.append(
                        f"Manifest authority_refs['{ref_key}'] mismatch: {auth_refs[ref_key]!r} != {actual_auth_sha!r}"
                    )
    partitions = manifest.get("partitions", {})

    warmup_d1_hours: dict[dt.date, set[int]] = defaultdict(set)
    warmup_d1_ny_hours: dict[dt.date, set[int]] = defaultdict(set)
    warmup_d1_m15: dict[dt.date, set[int]] = defaultdict(set)
    warmup_d1_ohlc: dict[dt.date, list[float]] = {}
    warmup_m15_ohlc: dict[int, list[float]] = {}
    warmup_m15_m1_counts: dict[int, set[int]] = defaultdict(set)
    warmup_m15_buckets: set[int] = set()
    dev_months: set[str] = set()
    dev_days: set[dt.date] = set()
    dev_hours: dict[int, set[dt.date]] = defaultdict(set)
    h1_asian_m5_buckets: dict[dt.date, set[int]] = defaultdict(set)
    h1_exec_m5_buckets: dict[dt.date, set[int]] = defaultdict(set)
    h2_m15_buckets: dict[dt.date, set[int]] = defaultdict(set)
    h1_asian_m1_buckets: dict[dt.date, set[int]] = defaultdict(set)
    h1_exec_m1_buckets: dict[dt.date, set[int]] = defaultdict(set)
    h2_m1_buckets: dict[dt.date, set[int]] = defaultdict(set)
    exit_20z_days: set[dt.date] = set()
    exit_20z_m1_exact: set[dt.date] = set()
    early_exit_days: set[dt.date] = set()

    dev_start_ms = int(DEV_START.timestamp() * 1000)
    dev_end_ms = int(DEV_END.timestamp() * 1000)

    prev_utc_ms: int | None = None
    prev_seq: int | None = None
    prev_part_end_ms: int | None = None
    sess_ok, sess_errs = _verify_session_authority(session_authority, base_dir=data_dir)
    report.session_authority_ok = sess_ok
    report.authority_errors.extend(sess_errs)
    verified_holidays = set((session_authority or {}).get("verified_holidays", [])) if sess_ok else set()
    sunday_open_ny_hour = int((session_authority or {}).get("sunday_open_ny_hour", 18)) if sess_ok else 18
    rollover_ny_hour = int((session_authority or {}).get("rollover_ny_hour", 17)) if sess_ok else 17
    early_close_times = (
        (session_authority or {}).get("early_close_times", {})
        if (sess_ok and isinstance((session_authority or {}).get("early_close_times"), dict))
        else {}
    )


    # Partition continuity check across [2024-07-01, 2026-01-01) (549 UTC days)
    cur_date = WARMUP_START_DATE
    end_date = DEV_END.date()
    while cur_date < end_date:
        if cur_date.isoformat() not in partitions:
            report.missing_partitions += 1
        cur_date += dt.timedelta(days=1)
    if report.missing_partitions > 0:
        report.coverage_errors.append(
            f"Missing {report.missing_partitions} partitions in [2024-07-01, 2026-01-01)"
        )

    for part_id in sorted(partitions.keys()):
        rec = partitions[part_id]
        try:
            part_date = dt.date.fromisoformat(part_id)
        except ValueError:
            report.extra_partitions += 1
            report.manifest_ok = False
            report.manifest_errors.append(f"Extra/invalid partition id: {part_id!r}")
            continue
        if part_date < WARMUP_START_DATE or part_date >= end_date:
            report.extra_partitions += 1
            report.manifest_ok = False
            report.manifest_errors.append(f"Extra partition {part_id} outside [2024-07-01, 2026-01-01)")
        if rec.get("mode") != mode:
            report.manifest_ok = False
            report.manifest_errors.append(f"Partition {part_id} mode={rec.get('mode')!r} != {mode!r}")

        expected_p_start = dt.datetime.combine(part_date, dt.time(0, 0), tzinfo=UTC)
        expected_p_end = dt.datetime.combine(part_date + dt.timedelta(days=1), dt.time(0, 0), tzinfo=UTC)
        try:
            p_start_ms = datetime_to_utc_ms(parse_utc_iso(rec["start_utc"]))
            p_end_ms = datetime_to_utc_ms(parse_utc_iso(rec["end_utc"]))
        except (KeyError, ValueError, TypeError):
            report.manifest_ok = False
            report.manifest_errors.append(f"Partition {part_id} missing or invalid start_utc/end_utc")
            continue
        if p_start_ms != datetime_to_utc_ms(expected_p_start) or p_end_ms != datetime_to_utc_ms(expected_p_end):
            report.manifest_ok = False
            report.manifest_errors.append(
                f"Partition {part_id} bounds mismatch: [{rec.get('start_utc')}, {rec.get('end_utc')}) "
                f"!= [{expected_p_start.isoformat().replace('+00:00', 'Z')}, {expected_p_end.isoformat().replace('+00:00', 'Z')})"
            )
        if prev_part_end_ms is not None and p_start_ms < prev_part_end_ms:
            report.manifest_ok = False
            report.manifest_errors.append(
                f"Partition {part_id} overlap: start_ms={p_start_ms} < prev_end_ms={prev_part_end_ms}"
            )
        prev_part_end_ms = max(prev_part_end_ms or p_end_ms, p_end_ms)

        status = rec.get("status")
        if status == "FAILED":
            report.manifest_ok = False
            report.manifest_errors.append(f"Partition {part_id} status=FAILED: {rec.get('error')}")
            continue
        if status == "EMPTY_UNVERIFIED":
            report.unverified_empty_partitions += 1
            report.manifest_ok = False
            report.manifest_errors.append(
                f"Partition {part_id} status=EMPTY_UNVERIFIED: {rec.get('error')}"
            )
            continue
        if status == "EMPTY_HOLIDAY":
            accounting_errors = _partition_accounting_errors(rec, 0, part_id)
            if rec.get("row_count") != 0 or accounting_errors:
                report.manifest_ok = False
                report.manifest_errors.extend(accounting_errors or [f"Partition {part_id} empty row_count mismatch"])
            try:
                part_date = dt.date.fromisoformat(part_id)
            except ValueError:
                report.manifest_ok = False
                report.manifest_errors.append(f"Partition {part_id} invalid date for EMPTY_HOLIDAY")
                continue
            if part_date.weekday() < 5 and part_id not in verified_holidays:
                report.unverified_empty_partitions += 1
                report.manifest_ok = False
                report.manifest_errors.append(
                    f"Partition {part_id} weekday EMPTY_HOLIDAY not in session_authority['verified_holidays']"
                )
            continue
        if status != "VERIFIED":
            report.manifest_ok = False
            report.manifest_errors.append(f"Partition {part_id} unexpected status={status}")
            continue

        rel = rec.get("relative_path")
        if not rel:
            report.manifest_ok = False
            report.manifest_errors.append(f"Partition {part_id} missing relative_path")
            continue
        try:
            fpath = validate_safe_relative_path(rel, data_dir)
        except ValueError as exc:
            report.manifest_ok = False
            report.manifest_errors.append(f"Partition {part_id} unsafe relative_path: {exc}")
            continue
        if not fpath.exists():
            report.manifest_ok = False
            report.manifest_errors.append(f"Partition {part_id} missing file {fpath}")
            continue
        actual_hash = sha256_file(fpath)
        if actual_hash != rec.get("sha256"):
            report.manifest_ok = False
            report.manifest_errors.append(f"Partition {part_id} SHA-256 mismatch")
            continue

        prev_seq = None
        part_rows = 0

        for row in _iter_csv_rows(fpath):
            report.total_rows += 1
            part_rows += 1
            utc_ms = int(row["utc_ts_ms"])
            seq_idx = int(row["seq_idx"])

            if not _row_timestamp_valid(row, mode, utc_ms):
                report.timestamp_errors += 1

            if utc_ms < p_start_ms or utc_ms >= p_end_ms:
                report.manifest_ok = False
                report.manifest_errors.append(
                    f"Partition {part_id} row utc_ms={utc_ms} outside [{p_start_ms}, {p_end_ms})"
                )

            if prev_utc_ms is not None:
                if utc_ms < prev_utc_ms:
                    report.non_monotonic_ts += 1
                elif utc_ms == prev_utc_ms:
                    report.duplicate_ts_rows += 1
                    if prev_seq is not None and seq_idx <= prev_seq:
                        report.non_monotonic_ts += 1
            prev_utc_ms = utc_ms
            prev_seq = seq_idx

            row_ohlc: tuple[float, float, float, float] | None = None
            if mode == "ticks":
                bid = _parse_finite_float(row.get("bid"))
                ask = _parse_finite_float(row.get("ask"))
                if bid is None or ask is None or bid <= 0.0 or ask <= 0.0:
                    report.invalid_quotes += 1
                elif ask < bid:
                    report.negative_spreads += 1
                else:
                    row_ohlc = (bid, bid, bid, bid)
            else:
                o = _parse_finite_float(row.get("open"))
                h = _parse_finite_float(row.get("high"))
                l = _parse_finite_float(row.get("low"))
                c = _parse_finite_float(row.get("close"))
                if (
                    o is None
                    or h is None
                    or l is None
                    or c is None
                    or min(o, h, l, c) <= 0.0
                    or h < max(o, c, l)
                    or l > min(o, c, h)
                ):
                    report.invalid_quotes += 1
                else:
                    row_ohlc = (o, h, l, c)

            in_session = _is_in_active_ny_session(
                utc_ms,
                sunday_open_ny_hour=sunday_open_ny_hour,
                rollover_ny_hour=rollover_ny_hour,
                early_close_times=early_close_times,
            )
            if not in_session:
                report.out_of_session_rows += 1
                if report.out_of_session_rows <= 10:
                    report.coverage_errors.append(
                        f"Partition {part_id} out-of-session row utc_ms={utc_ms}"
                    )
                continue

            if utc_ms < dev_start_ms:
                d1_day = ny_trading_day_key(utc_ms)
                ny_dt = dt.datetime.fromtimestamp(utc_ms / 1000.0, tz=UTC).astimezone(NY_TZ)
                warmup_d1_hours[d1_day].add(utc_ms // 3_600_000)
                warmup_d1_ny_hours[d1_day].add(ny_dt.hour)
                m15_bucket = utc_ms // 900_000
                warmup_d1_m15[d1_day].add(m15_bucket)
                warmup_m15_buckets.add(m15_bucket)
                warmup_m15_m1_counts[m15_bucket].add(utc_ms // 60_000)
                if row_ohlc is not None:
                    _update_bar_ohlc(warmup_d1_ohlc, d1_day, *row_ohlc)
                    _update_bar_ohlc(warmup_m15_ohlc, m15_bucket, *row_ohlc)
            elif dev_start_ms <= utc_ms < dev_end_ms:
                u_dt = dt.datetime.fromtimestamp(utc_ms / 1000.0, tz=UTC)
                u_date = u_dt.date()
                dev_months.add(u_dt.strftime("%Y-%m"))
                dev_days.add(u_date)
                dev_hours[u_dt.hour].add(u_date)
                lo_h = london_open_utc_hour(u_date)
                if 0 <= u_dt.hour < lo_h:
                    h1_asian_m5_buckets[u_date].add(utc_ms // 300_000)
                    h1_asian_m1_buckets[u_date].add(utc_ms // 60_000)
                if lo_h <= u_dt.hour < lo_h + 4:
                    h1_exec_m5_buckets[u_date].add(utc_ms // 300_000)
                    h1_exec_m1_buckets[u_date].add(utc_ms // 60_000)
                if 7 <= u_dt.hour < 17:
                    h2_m15_buckets[u_date].add(utc_ms // 900_000)
                    h2_m1_buckets[u_date].add(utc_ms // 60_000)
                close_time = early_close_times.get(u_date.isoformat())
                if close_time and close_time <= "20:00":
                    hh, mm = map(int, close_time.split(":"))
                    close_dt = dt.datetime.combine(u_date, dt.time(hh, mm), tzinfo=UTC)
                    if row_ohlc is not None and close_dt - dt.timedelta(minutes=1) <= u_dt < close_dt:
                        early_exit_days.add(u_date)
                if u_dt.hour == 20:
                    exit_20z_days.add(u_date)
                    if u_dt.minute == 0:
                        exit_20z_m1_exact.add(u_date)

        if part_rows != rec.get("row_count"):
            report.manifest_ok = False
            report.manifest_errors.append(
                f"Partition {part_id} row_count mismatch: manifest={rec.get('row_count')} actual={part_rows}"
            )
        accounting_errors = _partition_accounting_errors(rec, part_rows, part_id)
        if accounting_errors:
            report.manifest_ok = False
            report.manifest_errors.extend(accounting_errors)

    # Require >= 101 complete D1 days (every expected NY 17:00 session M15 bucket present, excluding partial boundary bars)
    # and >= 201 M15 bars, with real prevClose from latest expected warm-up trading day & Wilder ATR seeds.
    complete_d1_set: set[dt.date] = set()
    partial_boundary_days: set[dt.date] = set()
    for d1_day in warmup_d1_ohlc:
        ec_hhmm = early_close_times.get(d1_day.isoformat())
        exp_m15, is_partial_b = _expected_d1_m15_buckets(
            d1_day,
            sunday_open_ny_hour=sunday_open_ny_hour,
            rollover_ny_hour=rollover_ny_hour,
            early_close_utc_hhmm=ec_hhmm,
        )
        if is_partial_b:
            partial_boundary_days.add(d1_day)
            continue
        if not exp_m15 or not (exp_m15 <= warmup_d1_m15.get(d1_day, set())):
            continue
        if mode == "m1" and any(len(warmup_m15_m1_counts.get(b, ())) != 15 for b in exp_m15):
            continue
        complete_d1_set.add(d1_day)
    complete_d1_days = sorted(complete_d1_set)
    complete_d1_bars = [tuple(warmup_d1_ohlc[d]) for d in complete_d1_days]  # type: ignore[misc]

    if mode == "m1":
        complete_m15_keys = sorted(
            b for b in warmup_m15_ohlc if len(warmup_m15_m1_counts.get(b, ())) == 15
        )
    else:
        complete_m15_keys = sorted(warmup_m15_ohlc)
    ordered_m15_bars = [tuple(warmup_m15_ohlc[b]) for b in complete_m15_keys]  # type: ignore[misc]

    # Verify all expected warm-up weekdays against session_authority and anchor prevClose to latest trading day.
    expected_warmup_days: list[dt.date] = []
    w_cur = WARMUP_START_DATE
    w_end = DEV_START.date()
    while w_cur < w_end:
        if w_cur.weekday() < 5 and w_cur.isoformat() not in verified_holidays:
            _, is_pb = _expected_d1_m15_buckets(
                w_cur,
                sunday_open_ny_hour=sunday_open_ny_hour,
                rollover_ny_hour=rollover_ny_hour,
                early_close_utc_hhmm=early_close_times.get(w_cur.isoformat()),
            )
            if not is_pb:
                expected_warmup_days.append(w_cur)
                if w_cur not in complete_d1_set:
                    report.coverage_errors.append(f"{w_cur.isoformat()}: incomplete or missing warm-up D1 bar")
        w_cur += dt.timedelta(days=1)

    latest_expected_warmup_day = expected_warmup_days[-1] if expected_warmup_days else None
    report.warmup_d1_count = max(0, len(complete_d1_days) - 1) if complete_d1_days else 0
    report.warmup_prev_close = (
        warmup_d1_ohlc[latest_expected_warmup_day][3]
        if (latest_expected_warmup_day is not None and latest_expected_warmup_day in complete_d1_set)
        else None
    )
    report.prev_close_ready = (
        len(complete_d1_bars) >= 2
        and report.warmup_prev_close is not None
        and math.isfinite(report.warmup_prev_close)
        and report.warmup_prev_close > 0.0
    )
    report.warmup_atr_d1_seed = (
        _compute_wilder_atr_seed(complete_d1_bars, 14) if report.warmup_d1_count >= 100 else None
    )
    report.atr_d1_seed_ready = (
        report.warmup_d1_count >= 100
        and report.warmup_atr_d1_seed is not None
        and report.warmup_atr_d1_seed > 0.0
    )
    report.warmup_m15_count = max(0, len(complete_m15_keys) - 1) if complete_m15_keys else 0
    report.warmup_atr_m15_seed = (
        _compute_wilder_atr_seed(ordered_m15_bars, 14) if report.warmup_m15_count >= 200 else None
    )
    report.atr_m15_seed_ready = (
        report.warmup_m15_count >= 200
        and report.warmup_atr_m15_seed is not None
        and report.warmup_atr_m15_seed > 0.0
    )
    report.warmup_ok = report.prev_close_ready and report.atr_d1_seed_ready and report.atr_m15_seed_ready

    report.dev_months_covered = len(dev_months)
    report.dev_trading_days = len(dev_days)
    report.dev_hours_covered = {h: len(days) for h, days in sorted(dev_hours.items())}
    report.h1_window_days = len(h1_asian_m5_buckets)
    report.h2_window_days = len(h2_m15_buckets)
    report.exit_20z_days = len(exit_20z_days)

    # Check every expected trading weekday in DEV 2025 (excluding verified holidays) for full closed-bar windows.
    d_cur = DEV_START.date()
    d_end = DEV_END.date()
    while d_cur < d_end:
        if d_cur.weekday() < 5:
            day_iso = d_cur.isoformat()
            if day_iso not in verified_holidays:
                if d_cur not in dev_days:
                    report.coverage_errors.append(f"{day_iso}: missing expected trading session")
                else:
                    lo_h = london_open_utc_hour(d_cur)
                    close_hhmm = early_close_times.get(day_iso, "23:59")
                    close_h, close_m = map(int, close_hhmm.split(":"))
                    close_minutes = close_h * 60 + close_m
                    asian_minutes = min(lo_h * 60, close_minutes)
                    exec_minutes = max(0, min((lo_h + 4) * 60, close_minutes) - lo_h * 60)
                    h2_minutes = max(0, min(17 * 60, close_minutes) - 7 * 60)
                    exp_h1_asian = (asian_minutes + 4) // 5  # 84 (07Z) or 96 (08Z) closed M5 bars
                    got_h1_asian = len(h1_asian_m5_buckets.get(d_cur, ()))
                    if got_h1_asian < exp_h1_asian:
                        report.coverage_errors.append(
                            f"{day_iso}: incomplete H1 Asian M5 bars ({got_h1_asian} < {exp_h1_asian})"
                        )
                    got_h1_exec = len(h1_exec_m5_buckets.get(d_cur, ()))
                    if got_h1_exec < (exec_minutes + 4) // 5:
                        report.coverage_errors.append(
                            f"{day_iso}: incomplete H1 execution M5 bars ({got_h1_exec} < {(exec_minutes + 4) // 5})"
                        )
                    got_h2 = len(h2_m15_buckets.get(d_cur, ()))
                    if got_h2 < (h2_minutes + 14) // 15:
                        report.coverage_errors.append(
                            f"{day_iso}: incomplete H2 M15 bars ({got_h2} < 40)"
                        )
                    has_early_exit = day_iso in early_close_times and close_minutes <= 20 * 60
                    if has_early_exit and d_cur not in early_exit_days:
                        report.coverage_errors.append(f"{day_iso}: missing final minute before early close exit coverage")
                    elif not has_early_exit and d_cur not in exit_20z_days:
                        report.coverage_errors.append(f"{day_iso}: missing 20:00Z exit coverage")

                    if mode == "m1":
                        exp_h1_asian_m1 = asian_minutes  # 420 (07Z) or 480 (08Z) closed M1 bars
                        got_h1_asian_m1 = len(h1_asian_m1_buckets.get(d_cur, ()))
                        if got_h1_asian_m1 < exp_h1_asian_m1:
                            report.coverage_errors.append(
                                f"{day_iso}: incomplete H1 Asian M1 bars ({got_h1_asian_m1} < {exp_h1_asian_m1})"
                            )
                        got_h1_exec_m1 = len(h1_exec_m1_buckets.get(d_cur, ()))
                        if got_h1_exec_m1 < exec_minutes:
                            report.coverage_errors.append(
                                f"{day_iso}: incomplete H1 execution M1 bars ({got_h1_exec_m1} < {exec_minutes})"
                            )
                        got_h2_m1 = len(h2_m1_buckets.get(d_cur, ()))
                        if got_h2_m1 < h2_minutes:
                            report.coverage_errors.append(
                                f"{day_iso}: incomplete H2 M1 bars ({got_h2_m1} < 600)"
                            )
                        if not has_early_exit and d_cur not in exit_20z_m1_exact:
                            report.coverage_errors.append(f"{day_iso}: missing 20:00Z M1 exit bar")
        d_cur += dt.timedelta(days=1)

    if calendar_csv and calendar_csv.exists():
        usd_cal_days: set[dt.date] = set()
        high_usd = 0
        usd_cal_days, high_usd, row_pit_errors = _read_calendar_pit(calendar_csv)
        auth_ok, verified_no_event_days, auth_errors = _verify_calendar_authority(
            calendar_authority, calendar_csv, usd_cal_days, base_dir=data_dir
        )
        if row_pit_errors:
            auth_ok = False
            auth_errors.extend(row_pit_errors)
        if auth_errors:
            report.manifest_errors.extend(auth_errors)
        report.calendar_days_covered = len(usd_cal_days) + (verified_no_event_days if auth_ok else 0)
        report.calendar_high_impact_usd = high_usd
        if auth_ok and report.calendar_days_covered == 365 and high_usd > 0:
            report.calendar_status = "VERIFIED"
        else:
            report.calendar_status = "BLOCKED_DATA_AUTHORITY"

    spec_ok, spec_errs = _verify_symbol_spec_authority(symbol_spec_authority, base_dir=data_dir)
    report.symbol_spec_ok = spec_ok
    report.authority_errors.extend(spec_errs)

    cost_ok, m1_spread_ok, cost_errs = _verify_cost_authority(
        cost_authority,
        mode,
        base_dir=data_dir,
        trusted_authority_root=trusted_authority_root,
    )
    report.cost_authority_ok = cost_ok
    report.m1_spread_ok = m1_spread_ok
    report.authority_errors.extend(cost_errs)

    data_ready = (
        report.manifest_ok
        and report.unverified_empty_partitions == 0
        and report.missing_partitions == 0
        and report.extra_partitions == 0
        and len(report.coverage_errors) == 0
        and len(report.authority_errors) == 0
        and report.total_rows > 0
        and report.invalid_quotes == 0
        and report.negative_spreads == 0
        and report.non_monotonic_ts == 0
        and report.timestamp_errors == 0
        and report.out_of_session_rows == 0
        and report.prev_close_ready
        and report.atr_d1_seed_ready
        and report.atr_m15_seed_ready
        and report.warmup_ok
        and report.dev_months_covered == 12
        and report.calendar_status == "VERIFIED"
        and report.cost_authority_ok
        and report.symbol_spec_ok
        and report.session_authority_ok
        and (mode != "m1" or report.m1_spread_ok)
    )
    broker_provenance_verified, probe_errs = _verify_broker_probe_evidence(
        broker_probe_evidence,
        trusted_authority_root=trusted_authority_root,
        data_dir=data_dir,
        manifest_path=manifest_path,
        partitions=partitions,
        mode=mode,
    )
    if validation_mode == "broker" and probe_errs:
        report.authority_errors.extend(probe_errs)

    if data_ready:
        if validation_mode == "synthetic":
            report.readiness_scope = "SYNTHETIC_ONLY"
            report.verdict = "SYNTHETIC_VALIDATED_TICKS" if mode == "ticks" else "SYNTHETIC_VALIDATED_M1"
        elif broker_provenance_verified:
            report.readiness_scope = "BROKER_EVIDENCE_VERIFIED"
            report.verdict = "DATA_READY_REAL_TICKS" if mode == "ticks" else "DATA_READY_M1_FALLBACK"
        else:
            report.readiness_scope = "SYNTHETIC_OR_UNVERIFIED_PROVENANCE"
            report.authority_errors.append(
                "Unverified broker provenance: cannot grant DATA_READY without trusted broker probe evidence"
            )
            report.verdict = "DATA_PARTIAL"
    elif report.total_rows == 0 and not report.manifest_ok:
        report.verdict = "DATA_BLOCKED"
    else:
        report.verdict = "DATA_PARTIAL"
    return report


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="R1-DATA-002 Dataset & Calendar Validator")
    p.add_argument("--data-dir", required=True)
    p.add_argument("--mode", choices=("ticks", "m1"), default="ticks")
    p.add_argument("--calendar-csv", default=None)
    p.add_argument("--calendar-authority-json", default=None)
    p.add_argument("--session-authority-json", default=None)
    p.add_argument("--cost-authority-json", default=None)
    p.add_argument("--symbol-spec-authority-json", default=None)
    p.add_argument("--trusted-authority-root", default=None)
    p.add_argument("--broker-probe-json", default=None)
    p.add_argument("--validation-mode", choices=("broker", "synthetic"), default="broker")
    p.add_argument("--out-json", default=None)
    args = p.parse_args(argv)

    cal_auth: dict[str, Any] | None = None
    if args.calendar_authority_json:
        cal_auth = json.loads(Path(args.calendar_authority_json).read_text(encoding="utf-8"))

    sess_auth: dict[str, Any] | None = None
    if args.session_authority_json:
        sess_auth = json.loads(Path(args.session_authority_json).read_text(encoding="utf-8"))

    cost_auth: dict[str, Any] | None = None
    if args.cost_authority_json:
        cost_auth = json.loads(Path(args.cost_authority_json).read_text(encoding="utf-8"))

    spec_auth: dict[str, Any] | None = None
    if args.symbol_spec_authority_json:
        spec_auth = json.loads(Path(args.symbol_spec_authority_json).read_text(encoding="utf-8"))

    broker_probe: dict[str, Any] | None = None
    if args.broker_probe_json:
        broker_probe = json.loads(Path(args.broker_probe_json).read_text(encoding="utf-8"))

    rep = validate_dataset(
        Path(args.data_dir),
        args.mode,
        calendar_csv=Path(args.calendar_csv) if args.calendar_csv else None,
        calendar_authority=cal_auth,
        session_authority=sess_auth,
        cost_authority=cost_auth,
        symbol_spec_authority=spec_auth,
        trusted_authority_root=Path(args.trusted_authority_root) if args.trusted_authority_root else None,
        broker_probe_evidence=broker_probe,
        validation_mode=args.validation_mode,
    )
    payload = json.dumps(rep.__dict__, indent=2, sort_keys=True)
    if args.out_json:
        Path(args.out_json).write_text(payload, encoding="utf-8")
    else:
        print(payload)
    if args.validation_mode == "synthetic":
        return 0 if rep.verdict.startswith("SYNTHETIC_VALIDATED") else 1
    return 0 if rep.verdict.startswith("DATA_READY") else 1


if __name__ == "__main__":
    raise SystemExit(main())
