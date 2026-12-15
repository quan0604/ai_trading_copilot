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
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator
from zoneinfo import ZoneInfo

from r1_mt5_data_export import (
    EXPECTED_CURRENCY,
    EXPECTED_SYMBOL,
    EXPECTED_SYMBOL_SPEC,
    TIMESTAMP_BASIS,
    datetime_to_utc_ms,
    load_manifest,
    parse_utc_iso,
    server_epoch_ms_to_utc_ms,
    sha256_file,
    utc_ms_to_server_epoch_ms,
    validate_safe_relative_path,
)

UTC = dt.timezone.utc
NY_TZ = ZoneInfo("America/New_York")
WARMUP_START_DATE = dt.date(2024, 7, 1)
DEV_START = dt.datetime(2025, 1, 1, 0, 0, tzinfo=UTC)
DEV_END = dt.datetime(2026, 1, 1, 0, 0, tzinfo=UTC)
MIN_DEV_TRADING_DAYS = 245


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
    unverified_empty_partitions: int = 0
    missing_partitions: int = 0
    coverage_errors: list[str] = field(default_factory=list)
    warmup_d1_count: int = 0
    warmup_m15_count: int = 0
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
    m1_spread_ok: bool = True
    authority_errors: list[str] = field(default_factory=list)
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
    """Verify raw_ts -> (utc_ts_ms, server_offset_h) and utc_iso consistency."""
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

    try:
        cand_false = server_epoch_ms_to_utc_ms(raw_ms, is_dst_fold=False)
        cand_true = server_epoch_ms_to_utc_ms(raw_ms, is_dst_fold=True)
    except ValueError:
        return False

    if (utc_ms, offset_h) not in (cand_false, cand_true):
        return False
    return utc_ms_to_server_epoch_ms(utc_ms) == raw_ms


def ny_trading_day_key(utc_ms: int) -> dt.date:
    """Assign a UTC millisecond timestamp to its 17:00 America/New_York D1 bar date.

    A D1 bar closes at 17:00 America/New_York; ticks at or after 17:00 NY belong
    to the next trading day's D1 bar.
    """
    ny_dt = dt.datetime.fromtimestamp(utc_ms / 1000.0, tz=UTC).astimezone(NY_TZ)
    if ny_dt.hour >= 17:
        return (ny_dt + dt.timedelta(days=1)).date()
    return ny_dt.date()


def _verify_calendar_authority(
    calendar_authority: Any,
    calendar_csv: Path,
    usd_cal_days: set[dt.date],
) -> tuple[bool, int, list[str]]:
    """Verify Calendar Point-in-Time authority manifest and count verified no-event days."""
    if calendar_authority is None:
        return False, 0, []
    if not isinstance(calendar_authority, dict):
        return False, 0, ["Invalid calendar_authority: expected JSON object"]

    errs: list[str] = []
    if calendar_authority.get("point_in_time_verified") is not True:
        errs.append("Calendar authority point_in_time_verified is not True")

    source = calendar_authority.get("source")
    if not isinstance(source, str) or not source.strip():
        errs.append("Calendar authority missing non-empty source")

    known_at = calendar_authority.get("known_at_utc")
    if not isinstance(known_at, str) or not known_at.strip():
        errs.append("Calendar authority missing non-empty known_at_utc")
    else:
        try:
            parse_utc_iso(known_at)
        except ValueError:
            errs.append(f"Calendar authority invalid known_at_utc: {known_at!r}")

    expected_sha = calendar_authority.get("calendar_sha256")
    actual_sha = sha256_file(calendar_csv)
    if not isinstance(expected_sha, str) or expected_sha != actual_sha:
        errs.append(f"Calendar SHA-256 mismatch: {expected_sha!r} != {actual_sha!r}")

    raw_no_event = calendar_authority.get("verified_no_event_days", [])
    if isinstance(raw_no_event, (list, tuple, set)):
        usd_day_strs = {d.isoformat() for d in usd_cal_days}
        verified_no_event_days = len({str(d) for d in raw_no_event} - usd_day_strs)
    elif isinstance(raw_no_event, int) and not isinstance(raw_no_event, bool):
        verified_no_event_days = max(0, raw_no_event)
    else:
        verified_no_event_days = 0

    return len(errs) == 0, verified_no_event_days, errs


def _verify_symbol_spec_authority(symbol_spec_authority: Any) -> tuple[bool, list[str]]:
    """Verify 2025 symbol & contract specification authority against EXPECTED_SYMBOL_SPEC."""
    if symbol_spec_authority is None:
        return False, ["Missing symbol_spec_authority for 2025"]
    if not isinstance(symbol_spec_authority, dict):
        return False, ["Invalid symbol_spec_authority: expected JSON object"]

    errs: list[str] = []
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

    return len(errs) == 0, errs


def _verify_cost_authority(cost_authority: Any, mode: str) -> tuple[bool, bool, list[str]]:
    """Verify 2025 historical cost authority and M1 hourly spread sample sufficiency."""
    if cost_authority is None:
        return False, mode != "m1", ["Missing cost_authority for 2025"]
    if not isinstance(cost_authority, dict):
        return False, mode != "m1", ["Invalid cost_authority: expected JSON object"]

    errs: list[str] = []
    if cost_authority.get("period") != "2025":
        errs.append(f"cost_authority period={cost_authority.get('period')!r} != '2025'")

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
        samples = cost_authority.get("hourly_spread_samples")
        if not isinstance(samples, dict):
            m1_spread_ok = False
            errs.append("SPREAD_DATA_INSUFFICIENT")
        else:
            for h in (*range(0, 22), 23):
                raw_cnt = samples.get(h, samples.get(str(h)))
                if isinstance(raw_cnt, bool) or not isinstance(raw_cnt, int) or raw_cnt < 30:
                    m1_spread_ok = False
                    errs.append("SPREAD_DATA_INSUFFICIENT")
                    break

    return len(errs) == 0 and m1_spread_ok, m1_spread_ok, errs


def validate_dataset(
    data_dir: Path,
    mode: str,
    *,
    calendar_csv: Path | None = None,
    calendar_authority: dict[str, Any] | None = None,
    session_authority: dict[str, Any] | None = None,
    cost_authority: dict[str, Any] | None = None,
    symbol_spec_authority: dict[str, Any] | None = None,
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
    if isinstance(metadata, dict) and metadata:
        if metadata.get("timestamp_basis") != TIMESTAMP_BASIS:
            report.manifest_ok = False
            report.manifest_errors.append(
                f"Invalid or missing timestamp_basis in manifest metadata: "
                f"{metadata.get('timestamp_basis')!r} != {TIMESTAMP_BASIS!r}"
            )
    partitions = manifest.get("partitions", {})

    warmup_d1_hours: dict[dt.date, set[int]] = defaultdict(set)
    warmup_d1_m15: dict[dt.date, set[int]] = defaultdict(set)
    warmup_m15_buckets: set[int] = set()
    dev_months: set[str] = set()
    dev_days: set[dt.date] = set()
    dev_hours: dict[int, set[dt.date]] = defaultdict(set)
    h1_m5_buckets: dict[dt.date, set[int]] = defaultdict(set)
    h2_m15_buckets: dict[dt.date, set[int]] = defaultdict(set)
    exit_20z_days: set[dt.date] = set()

    dev_start_ms = int(DEV_START.timestamp() * 1000)
    dev_end_ms = int(DEV_END.timestamp() * 1000)

    prev_utc_ms: int | None = None
    prev_seq: int | None = None
    verified_holidays = set((session_authority or {}).get("verified_holidays", []))
    early_close_days = set(
        (session_authority or {}).get("early_close_days", [])
        or (session_authority or {}).get("early_closes", [])
        or (session_authority or {}).get("early_close_holidays", [])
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

        p_start_ms = int(parse_utc_iso(rec["start_utc"]).timestamp() * 1000)
        p_end_ms = int(parse_utc_iso(rec["end_utc"]).timestamp() * 1000)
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

            if mode == "ticks":
                bid = _parse_finite_float(row.get("bid"))
                ask = _parse_finite_float(row.get("ask"))
                if bid is None or ask is None or bid <= 0.0 or ask <= 0.0:
                    report.invalid_quotes += 1
                elif ask < bid:
                    report.negative_spreads += 1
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

            if utc_ms < dev_start_ms:
                d1_day = ny_trading_day_key(utc_ms)
                warmup_d1_hours[d1_day].add(utc_ms // 3_600_000)
                m15_bucket = utc_ms // 900_000
                warmup_d1_m15[d1_day].add(m15_bucket)
                warmup_m15_buckets.add(m15_bucket)
            elif dev_start_ms <= utc_ms < dev_end_ms:
                u_dt = dt.datetime.fromtimestamp(utc_ms / 1000.0, tz=UTC)
                u_date = u_dt.date()
                dev_months.add(u_dt.strftime("%Y-%m"))
                dev_days.add(u_date)
                dev_hours[u_dt.hour].add(u_date)
                if 0 <= u_dt.hour < 8:
                    h1_m5_buckets[u_date].add(utc_ms // 300_000)
                if 7 <= u_dt.hour < 17:
                    h2_m15_buckets[u_date].add(utc_ms // 900_000)
                if u_dt.hour == 20:
                    exit_20z_days.add(u_date)

        if part_rows != rec.get("row_count"):
            report.manifest_ok = False
            report.manifest_errors.append(
                f"Partition {part_id} row_count mismatch: manifest={rec.get('row_count')} actual={part_rows}"
            )

    # Require >= 101 complete D1 days (100 completed bars + 1 prior close) and >= 201 M15 bars.
    complete_d1_days = {
        d1_day
        for d1_day in warmup_d1_hours
        if len(warmup_d1_hours[d1_day]) >= 12 or len(warmup_d1_m15[d1_day]) >= 48
    }
    report.warmup_d1_count = max(0, len(complete_d1_days) - 1) if complete_d1_days else 0
    report.prev_close_ready = len(complete_d1_days) >= 2
    report.atr_d1_seed_ready = report.warmup_d1_count >= 100
    report.warmup_m15_count = max(0, len(warmup_m15_buckets) - 1) if warmup_m15_buckets else 0
    report.atr_m15_seed_ready = report.warmup_m15_count >= 200
    report.warmup_ok = report.prev_close_ready and report.atr_d1_seed_ready and report.atr_m15_seed_ready

    report.dev_months_covered = len(dev_months)
    report.dev_trading_days = len(dev_days)
    report.dev_hours_covered = {h: len(days) for h, days in sorted(dev_hours.items())}
    report.h1_window_days = len(h1_m5_buckets)
    report.h2_window_days = len(h2_m15_buckets)
    report.exit_20z_days = len(exit_20z_days)

    if report.dev_trading_days < MIN_DEV_TRADING_DAYS:
        report.coverage_errors.append(
            f"dev_trading_days={report.dev_trading_days} < {MIN_DEV_TRADING_DAYS}"
        )
    if report.h1_window_days < MIN_DEV_TRADING_DAYS:
        report.coverage_errors.append(
            f"h1_window_days={report.h1_window_days} < {MIN_DEV_TRADING_DAYS}"
        )
    if report.h2_window_days < MIN_DEV_TRADING_DAYS:
        report.coverage_errors.append(
            f"h2_window_days={report.h2_window_days} < {MIN_DEV_TRADING_DAYS}"
        )
    if report.exit_20z_days < MIN_DEV_TRADING_DAYS:
        report.coverage_errors.append(
            f"exit_20z_days={report.exit_20z_days} < {MIN_DEV_TRADING_DAYS}"
        )

    for u_date in sorted(dev_days):
        if u_date.weekday() >= 5:
            continue
        day_iso = u_date.isoformat()
        if len(h1_m5_buckets.get(u_date, ())) < 1:
            report.coverage_errors.append(f"{day_iso}: missing H1 Asian (00:00-07:59Z) coverage")
        if len(h2_m15_buckets.get(u_date, ())) < 1:
            report.coverage_errors.append(f"{day_iso}: missing H2 (07:00-16:45Z) coverage")
        if u_date not in exit_20z_days and day_iso not in early_close_days:
            report.coverage_errors.append(f"{day_iso}: missing 20:00Z exit coverage")

    if calendar_csv and calendar_csv.exists():
        usd_cal_days: set[dt.date] = set()
        high_usd = 0
        cal_text = None
        for enc in ("utf-8-sig", "utf-16", "cp1252"):
            try:
                cal_text = calendar_csv.read_text(encoding=enc)
                break
            except UnicodeDecodeError:
                continue
        if cal_text is None:
            report.manifest_ok = False
            report.manifest_errors.append(f"Unable to decode calendar CSV: {calendar_csv}")
            report.calendar_status = "BLOCKED_DATA_AUTHORITY"
        else:
            reader = csv.DictReader(cal_text.splitlines())
            for row in reader:
                utc_iso = row.get("utc_iso") or row.get("scheduled_utc")
                if not utc_iso:
                    continue
                c_dt = parse_utc_iso(utc_iso)
                if DEV_START <= c_dt < DEV_END:
                    if row.get("currency", "").upper() == "USD":
                        usd_cal_days.add(c_dt.date())
                        if row.get("importance", "").upper() in ("HIGH", "CALENDAR_IMPORTANCE_HIGH", "3"):
                            high_usd += 1
            auth_ok, verified_no_event_days, auth_errors = _verify_calendar_authority(
                calendar_authority, calendar_csv, usd_cal_days
            )
            if auth_errors:
                report.manifest_errors.extend(auth_errors)
            report.calendar_days_covered = len(usd_cal_days) + verified_no_event_days
            report.calendar_high_impact_usd = high_usd
            if auth_ok and report.calendar_days_covered >= 250 and report.calendar_high_impact_usd > 0:
                report.calendar_status = "VERIFIED"
            else:
                report.calendar_status = "BLOCKED_DATA_AUTHORITY"

    spec_ok, spec_errs = _verify_symbol_spec_authority(symbol_spec_authority)
    report.symbol_spec_ok = spec_ok
    report.authority_errors.extend(spec_errs)

    cost_ok, m1_spread_ok, cost_errs = _verify_cost_authority(cost_authority, mode)
    report.cost_authority_ok = cost_ok
    report.m1_spread_ok = m1_spread_ok
    report.authority_errors.extend(cost_errs)

    data_ready = (
        report.manifest_ok
        and report.unverified_empty_partitions == 0
        and report.missing_partitions == 0
        and len(report.coverage_errors) == 0
        and report.total_rows > 0
        and report.invalid_quotes == 0
        and report.negative_spreads == 0
        and report.non_monotonic_ts == 0
        and report.timestamp_errors == 0
        and report.prev_close_ready
        and report.atr_d1_seed_ready
        and report.atr_m15_seed_ready
        and report.warmup_ok
        and report.dev_months_covered == 12
        and report.calendar_status == "VERIFIED"
        and report.cost_authority_ok
        and report.symbol_spec_ok
        and (mode != "m1" or report.m1_spread_ok)
    )
    if data_ready:
        report.verdict = "DATA_READY_REAL_TICKS" if mode == "ticks" else "DATA_READY_M1_FALLBACK"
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
    p.add_argument("--cost-authority-json", default=None)
    p.add_argument("--symbol-spec-authority-json", default=None)
    p.add_argument("--out-json", default=None)
    args = p.parse_args(argv)

    cal_auth: dict[str, Any] | None = None
    if args.calendar_authority_json:
        cal_auth = json.loads(Path(args.calendar_authority_json).read_text(encoding="utf-8"))

    cost_auth: dict[str, Any] | None = None
    if args.cost_authority_json:
        cost_auth = json.loads(Path(args.cost_authority_json).read_text(encoding="utf-8"))

    spec_auth: dict[str, Any] | None = None
    if args.symbol_spec_authority_json:
        spec_auth = json.loads(Path(args.symbol_spec_authority_json).read_text(encoding="utf-8"))

    rep = validate_dataset(
        Path(args.data_dir),
        args.mode,
        calendar_csv=Path(args.calendar_csv) if args.calendar_csv else None,
        calendar_authority=cal_auth,
        cost_authority=cost_auth,
        symbol_spec_authority=spec_auth,
    )
    payload = json.dumps(rep.__dict__, indent=2, sort_keys=True)
    if args.out_json:
        Path(args.out_json).write_text(payload, encoding="utf-8")
    else:
        print(payload)
    return 0 if rep.verdict.startswith("DATA_READY") else 1


if __name__ == "__main__":
    raise SystemExit(main())
