#!/usr/bin/env python3
"""Read-only, chunked, resumable MT5 historical data exporter for R1-DATA-002.

Strictly enforces Demo-only OANDA_Global-Demo-1 / XAUUSD.sml guard,
half-open [start, end) UTC intervals, GD0_TZ_NY_CLOSE server-to-UTC mapping,
bounded-memory streaming, SHA-256 partition manifests, and no-overwrite safety.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import json
import logging
import os
import shutil
import time
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, Callable, Iterable, Protocol

UTC = dt.timezone.utc
EPOCH_UTC = dt.datetime(1970, 1, 1, tzinfo=UTC)
EXPECTED_COMPANY = "OANDA Global Markets Limited"
EXPECTED_SERVER = "OANDA_Global-Demo-1"
EXPECTED_SYMBOL = "XAUUSD.sml"
EXPECTED_CURRENCY = "USD"
EXPECTED_SYMBOL_SPEC: dict[str, int | float] = {
    "digits": 3,
    "point": 0.001,
    "contract_size": 100.0,
    "volume_min": 0.001,
    "volume_step": 0.001,
    "stops_level": 35,
    "calc_mode": 0,
}
TIMESTAMP_BASIS = "PYTHON_MT5_UTC_EPOCH"
MQL5_SERVER_TIMESTAMP_BASIS = "MT5_SERVER_EPOCH_GD0_TZ_NY_CLOSE"
DATASET_ID = "R1-DEV-XAUUSD-SML-2025"
TIMEZONE_AUTHORITY = "GD0_TZ_NY_CLOSE"
TZ_MAPPING_HASH = hashlib.sha256(
    b"GD0_TZ_NY_CLOSE|PYTHON_MT5_UTC_EPOCH|US_DST_2ND_SUN_MAR_07Z_1ST_SUN_NOV_06Z"
).hexdigest()
DEFAULT_MIN_FREE_BYTES = 1_073_741_824  # 1 GiB


class DemoGuardError(RuntimeError):
    """Raised when MT5 account/server/symbol fails Demo-only verification."""


class PartitionOverwriteError(RuntimeError):
    """Raised when attempting to overwrite an already verified partition."""


class InsufficientDiskSpaceError(RuntimeError):
    """Raised when free disk space is below the safety threshold."""


class ManifestIdentityError(RuntimeError):
    """Raised when resuming an export with conflicting manifest identity or bounds."""


def validate_safe_relative_path(rel_path: str, base_dir: Path) -> Path:
    """Validate that rel_path is a safe relative path strictly inside base_dir."""
    if not isinstance(rel_path, str) or not rel_path or not rel_path.strip():
        raise ValueError("Relative path must be a non-empty string")
    if rel_path.startswith(("/", "\\")):
        raise ValueError(f"Absolute or rooted relative_path is forbidden: {rel_path!r}")
    if (
        Path(rel_path).is_absolute()
        or PurePosixPath(rel_path).is_absolute()
        or PureWindowsPath(rel_path).is_absolute()
    ):
        raise ValueError(f"Absolute relative_path is forbidden: {rel_path!r}")
    norm_parts = rel_path.replace("\\", "/").split("/")
    if ".." in norm_parts:
        raise ValueError(f"Path traversal '..' is forbidden in relative_path: {rel_path!r}")
    base_resolved = base_dir.resolve()
    target = (base_resolved / rel_path).resolve()
    try:
        target.relative_to(base_resolved)
    except ValueError as exc:
        raise ValueError(f"relative_path escapes base_dir: {rel_path!r}") from exc
    if target == base_resolved:
        raise ValueError(f"relative_path must point to a file inside base_dir: {rel_path!r}")
    return target


class MT5Client(Protocol):
    """Minimal read-only MT5 client interface for dependency injection and testing."""

    def initialize(self) -> bool: ...
    def shutdown(self) -> None: ...
    def last_error(self) -> tuple[int, str]: ...
    def account_info(self) -> Any: ...
    def terminal_info(self) -> Any: ...
    def symbol_select(self, symbol: str, enable: bool) -> bool: ...
    def symbol_info(self, symbol: str) -> Any: ...
    def copy_ticks_range(self, symbol: str, date_from: dt.datetime, date_to: dt.datetime, flags: int) -> Any: ...
    def copy_rates_range(self, symbol: str, timeframe: int, date_from: dt.datetime, date_to: dt.datetime) -> Any: ...


def _nth_sunday_of_month(year: int, month: int, n: int) -> dt.date:
    first = dt.date(year, month, 1)
    # weekday(): Monday=0 .. Sunday=6
    days_until_sunday = (6 - first.weekday()) % 7
    first_sunday = first + dt.timedelta(days=days_until_sunday)
    return first_sunday + dt.timedelta(weeks=n - 1)


def us_dst_bounds_utc(year: int) -> tuple[dt.datetime, dt.datetime]:
    """Return (dst_start_utc, dst_end_utc) for US DST in a given year.

    US DST starts 2nd Sunday of March at 02:00 EST = 07:00 UTC,
    and ends 1st Sunday of November at 02:00 EDT = 06:00 UTC.
    """
    start_date = _nth_sunday_of_month(year, 3, 2)
    end_date = _nth_sunday_of_month(year, 11, 1)
    start_utc = dt.datetime.combine(start_date, dt.time(7, 0, 0), tzinfo=UTC)
    end_utc = dt.datetime.combine(end_date, dt.time(6, 0, 0), tzinfo=UTC)
    return start_utc, end_utc


def is_us_dst_utc(utc_dt: dt.datetime) -> bool:
    """Return True if US DST is active at the given UTC datetime."""
    if utc_dt.tzinfo is None:
        raise ValueError("utc_dt must be timezone-aware")
    u = utc_dt.astimezone(UTC)
    start_utc, end_utc = us_dst_bounds_utc(u.year)
    return start_utc <= u < end_utc


def utc_to_server_offset_hours(utc_dt: dt.datetime) -> int:
    """Return GD0_TZ_NY_CLOSE broker server offset (+3 in US DST, +2 otherwise)."""
    return 3 if is_us_dst_utc(utc_dt) else 2


def utc_ms_to_server_epoch_ms(utc_ms: int) -> int:
    """Convert true UTC epoch milliseconds to MT5 broker server-epoch milliseconds."""
    utc_dt = dt.datetime.fromtimestamp(utc_ms / 1000.0, tz=UTC)
    offset_h = utc_to_server_offset_hours(utc_dt)
    return utc_ms + offset_h * 3_600_000


def datetime_to_utc_ms(value: dt.datetime) -> int:
    """Convert a timezone-aware datetime to integer UTC epoch milliseconds."""
    if value.tzinfo is None:
        raise ValueError("value must be timezone-aware")
    delta = value.astimezone(UTC) - EPOCH_UTC
    return (delta.days * 86_400 + delta.seconds) * 1000 + (delta.microseconds // 1000)


def _server_ms_validity(raw_ts_ms: int) -> tuple[int, int, bool, bool]:
    cand3_ms = raw_ts_ms - 3 * 3_600_000
    cand2_ms = raw_ts_ms - 2 * 3_600_000
    cand3_dt = dt.datetime.fromtimestamp(cand3_ms / 1000.0, tz=UTC)
    cand2_dt = dt.datetime.fromtimestamp(cand2_ms / 1000.0, tz=UTC)
    valid3 = is_us_dst_utc(cand3_dt)
    valid2 = not is_us_dst_utc(cand2_dt)
    return cand3_ms, cand2_ms, valid3, valid2


def is_spring_forward_gap_server_ms(raw_ts_ms: int) -> bool:
    """Return True if raw_ts_ms falls inside the 1-hour US spring-forward gap."""
    _, _, valid3, valid2 = _server_ms_validity(raw_ts_ms)
    return not valid3 and not valid2


def server_epoch_ms_to_utc_ms(
    raw_ts_ms: int,
    *,
    is_dst_fold: bool | None = None,
) -> tuple[int, int]:
    """Convert MT5 server-epoch milliseconds to (utc_ts_ms, server_offset_hours).

    Handles the 1-hour November DST fallback overlap (08:00..08:59 server time)
    where both UTC+3 (05:xxZ) and UTC+2 (06:xxZ) map to the same server wall clock.
    Raises ValueError if raw_ts_ms falls inside the 1-hour US spring-forward gap.
    """
    cand3_ms, cand2_ms, valid3, valid2 = _server_ms_validity(raw_ts_ms)

    if valid3 and not valid2:
        return cand3_ms, 3
    if valid2 and not valid3:
        return cand2_ms, 2
    if valid3 and valid2:
        # 1-hour November fold: 05:00-05:59Z (offset 3) vs 06:00-06:59Z (offset 2).
        if is_dst_fold is True:
            return cand2_ms, 2
        return cand3_ms, 3
    raise ValueError(
        f"raw_ts_ms={raw_ts_ms} falls inside US spring-forward DST gap (09:00-09:59 server time)"
    )


def parse_utc_iso(value: str) -> dt.datetime:
    """Parse ISO-8601 UTC timestamp string (supporting trailing 'Z')."""
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = dt.datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def verify_demo_environment(
    client: MT5Client,
    *,
    expected_server: str = EXPECTED_SERVER,
    expected_company: str = EXPECTED_COMPANY,
    expected_symbol: str = EXPECTED_SYMBOL,
) -> dict[str, Any]:
    """Verify read-only Demo account, broker server, and symbol specification."""
    acct = client.account_info()
    if acct is None:
        raise DemoGuardError(f"account_info() returned None: {client.last_error()}")

    trade_mode = getattr(acct, "trade_mode", None)
    server = getattr(acct, "server", None)
    company = getattr(acct, "company", None)
    currency = getattr(acct, "currency", None)

    if trade_mode != 0:
        raise DemoGuardError(
            f"Refusing non-DEMO account (trade_mode={trade_mode}); only DEMO (0) is allowed."
        )
    if server != expected_server:
        raise DemoGuardError(f"Unexpected server '{server}', expected '{expected_server}'.")
    if expected_company and company != expected_company:
        raise DemoGuardError(f"Unexpected company '{company}', expected '{expected_company}'.")
    if currency != EXPECTED_CURRENCY:
        raise DemoGuardError(f"Unexpected account currency '{currency}', expected '{EXPECTED_CURRENCY}'.")

    if expected_symbol != EXPECTED_SYMBOL:
        raise DemoGuardError(f"Refusing symbol '{expected_symbol}', locked to '{EXPECTED_SYMBOL}'.")
    if not client.symbol_select(expected_symbol, True):
        raise DemoGuardError(f"Failed to select symbol '{expected_symbol}': {client.last_error()}")
    sym = client.symbol_info(expected_symbol)
    if sym is None:
        raise DemoGuardError(f"symbol_info('{expected_symbol}') returned None: {client.last_error()}")
    actual_sym = getattr(sym, "name", expected_symbol)
    if actual_sym != EXPECTED_SYMBOL:
        raise DemoGuardError(f"Unexpected symbol name '{actual_sym}', locked to '{EXPECTED_SYMBOL}'.")

    spec_attr_map = (
        ("digits", "digits", False),
        ("point", "point", True),
        ("contract_size", "trade_contract_size", True),
        ("volume_min", "volume_min", True),
        ("volume_step", "volume_step", True),
        ("stops_level", "trade_stops_level", False),
        ("calc_mode", "trade_calc_mode", False),
    )
    for spec_key, attr_name, is_float in spec_attr_map:
        expected_val = EXPECTED_SYMBOL_SPEC[spec_key]
        actual_val = getattr(sym, attr_name, None)
        if actual_val is None:
            raise DemoGuardError(
                f"Symbol '{expected_symbol}' missing attribute '{attr_name}' (expected {expected_val})."
            )
        if is_float:
            if abs(float(actual_val) - float(expected_val)) > 1e-9:
                raise DemoGuardError(
                    f"Symbol '{expected_symbol}' {attr_name}={actual_val!r} != expected {expected_val!r}."
                )
        elif actual_val != expected_val:
            raise DemoGuardError(
                f"Symbol '{expected_symbol}' {attr_name}={actual_val!r} != expected {expected_val!r}."
            )

    term = client.terminal_info()
    return {
        "terminal_build": getattr(term, "build", None),
        "terminal_connected": getattr(term, "connected", None),
        "terminal_maxbars": getattr(term, "maxbars", None),
        "account_trade_mode": trade_mode,
        "server": server,
        "company": company,
        "currency": currency,
        "symbol": getattr(sym, "name", expected_symbol),
        "digits": getattr(sym, "digits", None),
        "point": getattr(sym, "point", None),
        "contract_size": getattr(sym, "trade_contract_size", None),
        "volume_min": getattr(sym, "volume_min", None),
        "volume_step": getattr(sym, "volume_step", None),
        "volume_max": getattr(sym, "volume_max", None),
        "stops_level": getattr(sym, "trade_stops_level", None),
        "calc_mode": getattr(sym, "trade_calc_mode", None),
        "swap_long": getattr(sym, "swap_long", None),
        "swap_short": getattr(sym, "swap_short", None),
    }


def iter_utc_day_chunks(start_utc: dt.datetime, end_utc: dt.datetime) -> list[tuple[dt.datetime, dt.datetime]]:
    """Split [start_utc, end_utc) into half-open UTC day chunks."""
    if start_utc >= end_utc:
        raise ValueError(f"start_utc ({start_utc}) must be < end_utc ({end_utc})")
    chunks: list[tuple[dt.datetime, dt.datetime]] = []
    cur = start_utc
    while cur < end_utc:
        next_day = dt.datetime.combine(cur.date() + dt.timedelta(days=1), dt.time(0, 0), tzinfo=UTC)
        chunk_end = min(next_day, end_utc)
        chunks.append((cur, chunk_end))
        cur = chunk_end
    return chunks


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file in streaming 1 MiB blocks."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            block = f.read(1_048_576)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def check_disk_space(target_dir: Path, min_free_bytes: int = DEFAULT_MIN_FREE_BYTES) -> int:
    """Ensure target_dir has at least min_free_bytes available."""
    target_dir.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(target_dir).free
    if free < min_free_bytes:
        raise InsufficientDiskSpaceError(
            f"Free disk space {free} bytes < required {min_free_bytes} bytes at {target_dir}"
        )
    return free


@dataclass
class PartitionRecord:
    partition_id: str
    mode: str
    start_utc: str
    end_utc: str
    status: str  # VERIFIED | EMPTY_HOLIDAY | EMPTY_UNVERIFIED | FAILED
    row_count: int
    sha256: str | None
    relative_path: str | None
    exported_at_utc: str
    error: str | None = None
    fetched_count: int = 0
    filtered_out_count: int = 0
    filter_reasons: dict[str, int] | None = None


def load_manifest(manifest_path: Path) -> dict[str, Any]:
    if not manifest_path.exists():
        return {"partitions": {}, "metadata": {}}
    with manifest_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_manifest(manifest_path: Path, manifest: dict[str, Any]) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = manifest_path.with_suffix(".json.tmp")
    with tmp_path.open("w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    tmp_path.replace(manifest_path)


def _fetch_with_retry(
    fn: Callable[[], Any],
    last_error_fn: Callable[[], tuple[int, str]],
    *,
    max_retries: int = 3,
    backoff_sec: float = 2.0,
    logger: logging.Logger | None = None,
) -> tuple[Any, tuple[int, str]]:
    """Call an MT5 read-only fetch function with finite retries on transient errors."""
    last_err = (0, "unknown")
    for attempt in range(1, max_retries + 1):
        result = fn()
        last_err = last_error_fn()
        # None or last_err[0] != 1 indicates API failure; empty array with code==1 indicates genuine empty.
        if result is not None and last_err[0] == 1:
            return result, last_err
        if logger:
            logger.warning("MT5 fetch attempt %d/%d failed: %s", attempt, max_retries, last_err)
        if attempt < max_retries and backoff_sec > 0:
            time.sleep(backoff_sec * attempt)
    return None, last_err


def _extract_field(row: Any, name: str, idx: int, default: Any = 0) -> Any:
    if isinstance(row, dict):
        return row.get(name, default)
    try:
        return row[name]
    except (KeyError, IndexError, TypeError, ValueError):
        try:
            return row[idx]
        except (IndexError, TypeError):
            return default


def _export_partition(
    client: MT5Client,
    *,
    symbol: str,
    mode: str,
    chunk_start: dt.datetime,
    chunk_end: dt.datetime,
    out_dir: Path,
    manifest: dict[str, Any],
    max_retries: int = 3,
    backoff_sec: float = 2.0,
    min_free_bytes: int = DEFAULT_MIN_FREE_BYTES,
    compress: bool = True,
    verified_holidays: set[str] | None = None,
    logger: logging.Logger | None = None,
) -> PartitionRecord:
    """Export one half-open [chunk_start, chunk_end) partition with resume & no-overwrite."""
    if mode not in ("ticks", "m1"):
        raise ValueError(f"Unsupported mode: {mode}")

    partition_id = chunk_start.strftime("%Y-%m-%d")
    existing = manifest.get("partitions", {}).get(partition_id)
    req_start = chunk_start.isoformat().replace("+00:00", "Z")
    req_end = chunk_end.isoformat().replace("+00:00", "Z")
    if existing and existing.get("status") == "VERIFIED":
        if existing.get("start_utc") != req_start or existing.get("end_utc") != req_end:
            raise PartitionOverwriteError(
                f"Partition {partition_id} bounds mismatch ({existing.get('start_utc')}..{existing.get('end_utc')} vs {req_start}..{req_end}); refusing overwrite."
            )
        rel = existing.get("relative_path")
        if rel:
            existing_path = validate_safe_relative_path(rel, out_dir)
            if existing_path.exists() and sha256_file(existing_path) == existing.get("sha256"):
                if logger:
                    logger.info("Skipping already VERIFIED partition %s", partition_id)
                return PartitionRecord(**existing)
        raise PartitionOverwriteError(
            f"Partition {partition_id} is marked VERIFIED in manifest but file/hash mismatch; refusing overwrite."
        )

    check_disk_space(out_dir, min_free_bytes=min_free_bytes)

    # Python MetaTrader5 copy_*_range accepts timezone-aware UTC datetimes directly (no server offset shift).
    utc_from = chunk_start.astimezone(UTC)
    utc_to = chunk_end.astimezone(UTC)

    # COPY_TICKS_ALL = -1 in MetaTrader5; TIMEFRAME_M1 = 1
    if mode == "ticks":
        raw_rows, err = _fetch_with_retry(
            lambda: client.copy_ticks_range(symbol, utc_from, utc_to, -1),
            client.last_error,
            max_retries=max_retries,
            backoff_sec=backoff_sec,
            logger=logger,
        )
    else:
        raw_rows, err = _fetch_with_retry(
            lambda: client.copy_rates_range(symbol, 1, utc_from, utc_to),
            client.last_error,
            max_retries=max_retries,
            backoff_sec=backoff_sec,
            logger=logger,
        )

    now_iso = dt.datetime.now(UTC).isoformat().replace("+00:00", "Z")
    if raw_rows is None:
        rec = PartitionRecord(
            partition_id=partition_id,
            mode=mode,
            start_utc=chunk_start.isoformat().replace("+00:00", "Z"),
            end_utc=chunk_end.isoformat().replace("+00:00", "Z"),
            status="FAILED",
            row_count=0,
            sha256=None,
            relative_path=None,
            exported_at_utc=now_iso,
            error=f"{err}",
        )
        manifest.setdefault("partitions", {})[partition_id] = rec.__dict__
        return rec

    month_dir = out_dir / mode / chunk_start.strftime("%Y-%m")
    month_dir.mkdir(parents=True, exist_ok=True)
    ext = ".csv.gz" if compress else ".csv"
    safe_sym = symbol.replace(".", "_")
    file_path = month_dir / f"{safe_sym}_{mode}_{partition_id}{ext}"
    if file_path.exists():
        raise PartitionOverwriteError(f"Refusing to overwrite existing raw file: {file_path}")

    tmp_path = file_path.with_suffix(file_path.suffix + ".tmp")
    start_ms = datetime_to_utc_ms(chunk_start)
    end_ms = datetime_to_utc_ms(chunk_end)

    row_count = 0
    fetched_count = 0
    filtered_out_count = 0
    filter_reasons: dict[str, int] = {}

    opener: Callable[..., Any] = (
        (lambda p: gzip.open(p, "wt", encoding="utf-8", newline=""))
        if compress
        else (lambda p: p.open("w", encoding="utf-8", newline=""))
    )

    with opener(tmp_path) as f:
        writer = csv.writer(f)
        if mode == "ticks":
            writer.writerow(
                [
                    "seq_idx",
                    "raw_ts_ms",
                    "utc_ts_ms",
                    "utc_iso",
                    "server_offset_h",
                    "bid",
                    "ask",
                    "last",
                    "volume",
                    "volume_real",
                    "flags",
                ]
            )
        else:
            writer.writerow(
                [
                    "seq_idx",
                    "raw_ts_s",
                    "utc_ts_ms",
                    "utc_iso",
                    "server_offset_h",
                    "open",
                    "high",
                    "low",
                    "close",
                    "tick_volume",
                    "spread_pts",
                    "real_volume",
                ]
            )

        for seq_idx, r in enumerate(raw_rows):
            fetched_count += 1
            if mode == "ticks":
                raw_ms = int(_extract_field(r, "time_msc", 5, 0))
                if raw_ms == 0:
                    raw_ms = int(_extract_field(r, "time", 0, 0)) * 1000
            else:
                raw_s = int(_extract_field(r, "time", 0, 0))
                raw_ms = raw_s * 1000

            # Python MetaTrader5 returns true UTC epoch timestamps; do not shift by server offset.
            utc_ms = raw_ms
            offset_h = 0

            # Enforce half-open [start_ms, end_ms) boundary strictly.
            if utc_ms < start_ms or utc_ms >= end_ms:
                filtered_out_count += 1
                filter_reasons["out_of_bounds"] = filter_reasons.get("out_of_bounds", 0) + 1
                continue

            sec_part, ms_part = divmod(utc_ms, 1000)
            utc_iso = (
                (dt.datetime.fromtimestamp(sec_part, tz=UTC) + dt.timedelta(milliseconds=ms_part))
                .isoformat(timespec="milliseconds")
                .replace("+00:00", "Z")
            )
            if mode == "ticks":
                writer.writerow(
                    [
                        seq_idx,
                        raw_ms,
                        utc_ms,
                        utc_iso,
                        offset_h,
                        _extract_field(r, "bid", 1, 0.0),
                        _extract_field(r, "ask", 2, 0.0),
                        _extract_field(r, "last", 3, 0.0),
                        _extract_field(r, "volume", 4, 0),
                        _extract_field(r, "volume_real", 7, 0.0),
                        _extract_field(r, "flags", 6, 0),
                    ]
                )
            else:
                writer.writerow(
                    [
                        seq_idx,
                        raw_ms // 1000,
                        utc_ms,
                        utc_iso,
                        offset_h,
                        _extract_field(r, "open", 1, 0.0),
                        _extract_field(r, "high", 2, 0.0),
                        _extract_field(r, "low", 3, 0.0),
                        _extract_field(r, "close", 4, 0.0),
                        _extract_field(r, "tick_volume", 5, 0),
                        _extract_field(r, "spread", 6, 0),
                        _extract_field(r, "real_volume", 7, 0),
                    ]
                )
            row_count += 1

    if fetched_count != filtered_out_count + row_count:
        tmp_path.unlink(missing_ok=True)
        raise RuntimeError(
            f"Partition {partition_id} row reconciliation mismatch: "
            f"fetched={fetched_count} != filtered={filtered_out_count} + written={row_count}"
        )

    if row_count == 0:
        tmp_path.unlink(missing_ok=True)
        if chunk_start.weekday() == 5 or (verified_holidays is not None and partition_id in verified_holidays):
            empty_status = "EMPTY_HOLIDAY"
            empty_error = None
        else:
            empty_status = "EMPTY_UNVERIFIED"
            empty_error = (
                "all_fetched_rows_out_of_bounds"
                if fetched_count > 0
                else "no_rows_without_holiday_authority"
            )
        rec = PartitionRecord(
            partition_id=partition_id,
            mode=mode,
            start_utc=chunk_start.isoformat().replace("+00:00", "Z"),
            end_utc=chunk_end.isoformat().replace("+00:00", "Z"),
            status=empty_status,
            row_count=0,
            sha256=None,
            relative_path=None,
            exported_at_utc=now_iso,
            error=empty_error,
            fetched_count=fetched_count,
            filtered_out_count=filtered_out_count,
            filter_reasons=filter_reasons,
        )
    else:
        tmp_path.replace(file_path)
        readback_opener: Callable[..., Any] = (
            (lambda p: gzip.open(p, "rt", encoding="utf-8", newline=""))
            if compress
            else (lambda p: p.open("r", encoding="utf-8", newline=""))
        )
        with readback_opener(file_path) as rf:
            reader = csv.reader(rf)
            next(reader, None)  # skip CSV header
            readback_count = sum(1 for _ in reader)
        if readback_count != row_count:
            raise RuntimeError(
                f"Partition {partition_id} readback row_count mismatch: expected={row_count} actual={readback_count}"
            )
        digest = sha256_file(file_path)
        rel_path = file_path.relative_to(out_dir).as_posix()
        rec = PartitionRecord(
            partition_id=partition_id,
            mode=mode,
            start_utc=chunk_start.isoformat().replace("+00:00", "Z"),
            end_utc=chunk_end.isoformat().replace("+00:00", "Z"),
            status="VERIFIED",
            row_count=row_count,
            sha256=digest,
            relative_path=rel_path,
            exported_at_utc=now_iso,
            fetched_count=fetched_count,
            filtered_out_count=filtered_out_count,
            filter_reasons=filter_reasons,
        )

    manifest.setdefault("partitions", {})[partition_id] = rec.__dict__
    return rec


def export_partition(
    client: MT5Client, *, authority_paths: dict[str, Path] | None = None, **kwargs: Any
) -> PartitionRecord:
    """Export one partition after verifying the same authority contract as run_export."""
    holidays, _ = _verify_export_authorities(authority_paths, kwargs.get("mode", ""))
    if kwargs.get("verified_holidays") is not None and kwargs["verified_holidays"] != holidays:
        raise ValueError("verified_holidays differs from verified session authority")
    kwargs["verified_holidays"] = holidays
    return _export_partition(client, **kwargs)


def _verify_export_authorities(
    paths: dict[str, Path] | None, mode: str
) -> tuple[set[str], dict[str, str]]:
    """Validate all authority artifacts before opening or resuming an export."""
    import r1_data_validator as val  # lazy import avoids the module dependency cycle

    if mode not in ("ticks", "m1"):
        raise ValueError("Unsupported export mode")
    required = {"session", "calendar", "cost", "symbol_spec", "calendar_csv"}
    if not isinstance(paths, dict) or set(paths) != required:
        raise ValueError("Export requires session, calendar, cost, symbol_spec and calendar_csv authority paths")
    try:
        objects = {}
        for key in required - {"calendar_csv"}:
            obj = json.loads(Path(paths[key]).read_text(encoding="utf-8"))
            if not isinstance(obj, dict):
                raise ValueError(f"{key} authority must be a JSON object")
            objects[key] = obj
        session, calendar, cost, spec = (objects[k] for k in ("session", "calendar", "cost", "symbol_spec"))
        errors = []
        _, errs = val._verify_session_authority(session, base_dir=Path(paths["session"]).parent)
        errors.extend(errs)
        _, errs = val._verify_symbol_spec_authority(spec, base_dir=Path(paths["symbol_spec"]).parent)
        errors.extend(errs)
        _, _, errs = val._verify_cost_authority(
            cost, mode, base_dir=Path(paths["cost"]).parent,
            trusted_authority_root=val.REPO_TRUSTED_AUTHORITY_ROOT if mode == "m1" else None,
        )
        errors.extend(errs)
        csv_path = Path(paths["calendar_csv"])
        days = set()
        with csv_path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if not {"utc_iso", "known_at_utc", "currency", "importance"} <= set(reader.fieldnames or []):
                raise ValueError("calendar CSV missing required columns")
            for row in reader:
                instant = parse_utc_iso(row["utc_iso"])
                known = parse_utc_iso(row["known_at_utc"])
                if known > instant:
                    errors.append("calendar CSV contains retrospective event")
                if row["currency"] == "USD" and row["importance"] == "HIGH":
                    if val.DEV_START <= instant < val.DEV_END:
                        days.add(instant.date())
        ok, no_event, errs = val._verify_calendar_authority(
            calendar, csv_path, days, base_dir=Path(paths["calendar"]).parent
        )
        errors.extend(errs)
        if not ok or not days or len(days) + no_event != 365:
            errors.append("calendar authority does not cover DEV 2025")
        if errors:
            raise ValueError("; ".join(errors))
        refs = {"session_sha256": session["sha256"], "calendar_sha256": calendar["calendar_sha256"],
                "cost_sha256": cost["sha256"], "symbol_spec_sha256": spec["sha256"]}
        return set(session["verified_holidays"]), refs
    except (OSError, KeyError, TypeError, AttributeError, csv.Error, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid export authority: {exc}") from exc


def run_export(
    client: MT5Client,
    *,
    symbol: str,
    mode: str,
    start_utc: dt.datetime,
    end_utc: dt.datetime,
    out_dir: Path,
    max_retries: int = 3,
    backoff_sec: float = 2.0,
    min_free_bytes: int = DEFAULT_MIN_FREE_BYTES,
    compress: bool = True,
    verified_holidays: set[str] | None = None,
    authority_refs: dict[str, Any] | None = None,
    authority_paths: dict[str, Path] | None = None,
    logger: logging.Logger | None = None,
) -> dict[str, Any]:
    """Run full chunked export with Demo verification, resume, and manifest persistence."""
    verified_days, verified_refs = _verify_export_authorities(authority_paths, mode)
    if verified_holidays is not None and verified_holidays != verified_days:
        raise ValueError("verified_holidays differs from verified session authority")
    if authority_refs is not None and authority_refs != verified_refs:
        raise ValueError("authority_refs differs from verified authority")
    verified_holidays, authority_refs = verified_days, verified_refs
    if not client.initialize():
        raise RuntimeError(f"MT5 initialize() failed: {client.last_error()}")

    try:
        spec = verify_demo_environment(client, expected_symbol=symbol)
        manifest_path = out_dir / mode / "manifest.json"
        manifest = load_manifest(manifest_path)
        req_start_iso = start_utc.isoformat().replace("+00:00", "Z")
        req_end_iso = end_utc.isoformat().replace("+00:00", "Z")
        new_meta = {
            "dataset_id": DATASET_ID,
            "symbol_spec": spec,
            "mode": mode,
            "requested_start_utc": req_start_iso,
            "requested_end_utc": req_end_iso,
            "timezone_authority": TIMEZONE_AUTHORITY,
            "timestamp_basis": TIMESTAMP_BASIS,
            "tz_mapping_hash": TZ_MAPPING_HASH,
            "authority_refs": authority_refs or {},
        }
        existing_meta = manifest.get("metadata")
        if existing_meta:
            existing_spec = existing_meta.get("symbol_spec") or {}
            checks = (
                ("dataset_id", existing_meta.get("dataset_id"), new_meta["dataset_id"]),
                ("mode", existing_meta.get("mode"), mode),
                ("symbol", existing_spec.get("symbol"), spec.get("symbol")),
                ("server", existing_spec.get("server"), spec.get("server")),
                ("company", existing_spec.get("company"), spec.get("company")),
                ("currency", existing_spec.get("currency"), spec.get("currency")),
                ("timezone_authority", existing_meta.get("timezone_authority"), new_meta["timezone_authority"]),
                ("timestamp_basis", existing_meta.get("timestamp_basis"), new_meta["timestamp_basis"]),
                ("tz_mapping_hash", existing_meta.get("tz_mapping_hash"), new_meta["tz_mapping_hash"]),
                ("authority_refs", existing_meta.get("authority_refs"), new_meta["authority_refs"]),
                ("requested_start_utc", existing_meta.get("requested_start_utc"), req_start_iso),
                ("requested_end_utc", existing_meta.get("requested_end_utc"), req_end_iso),
                ("symbol_spec", existing_spec, spec),
            )
            for field_name, old_val, new_val in checks:
                if old_val != new_val:
                    raise ManifestIdentityError(
                        f"Manifest identity mismatch for '{field_name}': "
                        f"existing={old_val!r} != requested={new_val!r}"
                    )
            for pid, prec in manifest.get("partitions", {}).items():
                if prec.get("status") == "VERIFIED":
                    p_start = prec.get("start_utc", "")
                    p_end = prec.get("end_utc", "")
                    if p_start < req_start_iso or p_end > req_end_iso:
                        raise ManifestIdentityError(
                            f"Existing VERIFIED partition {pid} [{p_start}, {p_end}) "
                            f"conflicts with requested bounds [{req_start_iso}, {req_end_iso})"
                        )
        manifest["metadata"] = new_meta
        save_manifest(manifest_path, manifest)

        chunks = iter_utc_day_chunks(start_utc, end_utc)
        for c_start, c_end in chunks:
            _export_partition(
                client,
                symbol=symbol,
                mode=mode,
                chunk_start=c_start,
                chunk_end=c_end,
                out_dir=out_dir,
                manifest=manifest,
                max_retries=max_retries,
                backoff_sec=backoff_sec,
                min_free_bytes=min_free_bytes,
                compress=compress,
                verified_holidays=verified_holidays,
                logger=logger,
            )
            save_manifest(manifest_path, manifest)
        return manifest
    finally:
        client.shutdown()


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="R1-DATA-002 MT5 Demo Historical Exporter")
    p.add_argument("--mode", choices=("ticks", "m1"), default="ticks")
    p.add_argument("--symbol", default=EXPECTED_SYMBOL)
    p.add_argument("--start-utc", default="2024-07-01T00:00:00Z")
    p.add_argument("--end-utc", default="2026-01-01T00:00:00Z")
    p.add_argument("--out-dir", default="data/mt5/r1_dev_2025")
    p.add_argument("--max-retries", type=int, default=3)
    p.add_argument("--backoff-sec", type=float, default=2.0)
    p.add_argument("--no-compress", action="store_true")
    p.add_argument("--session-authority-json", default=None)
    p.add_argument("--calendar-authority-json", default=None)
    p.add_argument("--calendar-csv", default=None)
    p.add_argument("--cost-authority-json", default=None)
    p.add_argument("--symbol-spec-authority-json", default=None)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    out_dir = Path(args.out_dir)
    paths = {"session": args.session_authority_json, "calendar": args.calendar_authority_json,
             "cost": args.cost_authority_json, "symbol_spec": args.symbol_spec_authority_json,
             "calendar_csv": args.calendar_csv}
    try:
        if not all(paths.values()):
            raise ValueError("Export requires all authority JSON files and --calendar-csv")
        authority_paths = {key: Path(value) for key, value in paths.items()}
        _verify_export_authorities(authority_paths, args.mode)
    except ValueError as exc:
        print(f"Authority validation failed: {exc}")
        return 2
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logger = logging.getLogger("r1_mt5_data_export")
    import MetaTrader5 as mt5  # imported only after offline authority validation
    try:
        manifest = run_export(
            mt5, symbol=args.symbol, mode=args.mode,
            start_utc=parse_utc_iso(args.start_utc), end_utc=parse_utc_iso(args.end_utc),
            out_dir=out_dir, max_retries=args.max_retries, backoff_sec=args.backoff_sec,
            compress=not args.no_compress, authority_paths=authority_paths, logger=logger,
        )
    except ValueError as exc:
        print(f"Authority validation failed: {exc}")
        return 2
    parts = manifest.get("partitions", {})
    verified = sum(1 for p in parts.values() if p.get("status") == "VERIFIED")
    empty_holiday = sum(1 for p in parts.values() if p.get("status") == "EMPTY_HOLIDAY")
    empty_unverified = sum(1 for p in parts.values() if p.get("status") == "EMPTY_UNVERIFIED")
    failed = sum(1 for p in parts.values() if p.get("status") == "FAILED")
    logger.info(
        "Export summary: total=%d verified=%d empty_holiday=%d empty_unverified=%d failed=%d",
        len(parts),
        verified,
        empty_holiday,
        empty_unverified,
        failed,
    )
    return 0 if (failed == 0 and empty_unverified == 0) else 2


if __name__ == "__main__":
    raise SystemExit(main())
