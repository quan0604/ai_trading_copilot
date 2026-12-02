"""Compare TradingView and MT5 M5 OHLC feeds without ranking either provider.

Accepts a TradingView OHLC CSV and one EA 1.1 BAR CSV. Matching is by candle
close timestamp in UTC. Naive TradingView timestamps require an explicit chart
timezone or UTC offset; candidate shifts are diagnostic only and never applied.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import re
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from parity_schema import EA_HEADERS, InvalidData, M5_MS, read_text


@dataclass(frozen=True)
class Bar:
    close_ms: int
    open: float
    high: float
    low: float
    close: float


def _number(raw: str, name: str) -> float:
    try:
        value = float(raw.strip())
    except (AttributeError, ValueError) as exc:
        raise ValueError(f"{name} is not numeric: {str(raw)[:40]}") from exc
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite")
    return value


def _timestamp_ms(raw: str, naive_tz: dt.tzinfo | None) -> int:
    text = raw.strip()
    if re.fullmatch(r"-?\d+", text):
        value = int(text)
        # Epochs exported as seconds have 10 digits today; milliseconds have 13.
        return value if abs(value) >= 100_000_000_000 else value * 1000
    try:
        parsed = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"unrecognized timestamp: {text[:48]}") from exc
    if parsed.tzinfo is None:
        if naive_tz is None:
            raise ValueError("naive timestamp requires --tv-timezone or --tv-utc-offset")
        if isinstance(naive_tz, ZoneInfo):
            fold0 = parsed.replace(tzinfo=naive_tz, fold=0)
            fold1 = parsed.replace(tzinfo=naive_tz, fold=1)
            if fold0.utcoffset() != fold1.utcoffset():
                raise ValueError(f"ambiguous DST timestamp requires explicit UTC offset: {text[:48]}")
            round_trip = fold0.astimezone(dt.timezone.utc).astimezone(naive_tz).replace(tzinfo=None)
            if round_trip != parsed:
                raise ValueError(f"nonexistent DST timestamp requires explicit UTC offset: {text[:48]}")
        parsed = parsed.replace(tzinfo=naive_tz)
    return int(round(parsed.timestamp() * 1000))


def _validate_ohlc(bar: Bar, source: str) -> None:
    if bar.close_ms % M5_MS:
        raise ValueError(f"{source}: timestamp {bar.close_ms} is not aligned to M5 UTC")
    if bar.high < bar.low or bar.high < max(bar.open, bar.close) or bar.low > min(bar.open, bar.close):
        raise ValueError(f"{source}: inconsistent OHLC at {bar.close_ms}")


def _read_csv(path: str) -> list[list[str]]:
    try:
        decoded = read_text(path)
    except (OSError, InvalidData) as exc:
        raise ValueError(f"cannot read {Path(path).name}: {exc}") from exc
    return list(csv.reader(decoded.splitlines()))


def load_tv_bars(path: str, *, time_column: str = "time", time_is: str = "open",
                 timezone: str | None = None, utc_offset_hours: float | None = None,
                 columns: tuple[str, str, str, str] = ("open", "high", "low", "close")) -> list[Bar]:
    if time_is not in ("open", "close"):
        raise ValueError("time_is must be 'open' or 'close'")
    if timezone and utc_offset_hours is not None:
        raise ValueError("choose only one of timezone and utc_offset_hours")
    naive_tz: dt.tzinfo | None = None
    if timezone:
        try:
            naive_tz = ZoneInfo(timezone)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"unknown timezone: {timezone}") from exc
    elif utc_offset_hours is not None:
        naive_tz = dt.timezone(dt.timedelta(hours=utc_offset_hours))

    rows = _read_csv(path)
    if not rows:
        raise ValueError("TradingView CSV is empty")
    header = [h.strip().lstrip("\ufeff").lower() for h in rows[0]]
    requested = (time_column.lower(), *(c.lower() for c in columns))
    try:
        indexes = [header.index(name) for name in requested]
    except ValueError as exc:
        raise ValueError(f"TradingView CSV missing required columns {requested}") from exc

    bars: list[Bar] = []
    errors: list[str] = []
    for line_no, row in enumerate(rows[1:], 2):
        if not row or all(not x.strip() for x in row):
            continue
        if len(row) <= max(indexes):
            errors.append(f"line {line_no}: truncated row")
            continue
        try:
            timestamp = _timestamp_ms(row[indexes[0]], naive_tz)
            close_ms = timestamp + (M5_MS if time_is == "open" else 0)
            values = [_number(row[i], requested[j]) for j, i in enumerate(indexes[1:], 1)]
            bar = Bar(close_ms, *values)
            _validate_ohlc(bar, f"TradingView line {line_no}")
            bars.append(bar)
        except ValueError as exc:
            errors.append(f"line {line_no}: {exc}")
    if errors:
        raise ValueError("TradingView rows contain invalid data: " + "; ".join(errors[:5]))
    return _unique_sorted(bars, "TradingView")


def load_ea_bars(path: str) -> tuple[list[Bar], dict[str, str]]:
    rows = _read_csv(path)
    expected = ["config_id", "run_id"] + EA_HEADERS["BAR"]
    if not rows or [h.strip().lstrip("\ufeff") for h in rows[0]] != expected:
        raise ValueError("EA BAR CSV header does not match the EA 1.1 contract")
    bars: list[Bar] = []
    identities: set[tuple[str, str]] = set()
    for line_no, row in enumerate(rows[1:], 2):
        if not row:
            continue
        if len(row) != len(expected):
            raise ValueError(f"EA BAR line {line_no}: expected {len(expected)} fields, got {len(row)}")
        identities.add((row[0], row[1]))
        try:
            bar = Bar(int(row[3]), *(_number(row[i], expected[i]) for i in (4, 5, 6, 7)))
        except (ValueError, IndexError) as exc:
            raise ValueError(f"EA BAR line {line_no}: invalid timestamp/OHLC: {exc}") from exc
        _validate_ohlc(bar, f"EA BAR line {line_no}")
        bars.append(bar)
    if len(identities) > 1:
        raise ValueError("EA BAR CSV mixes CONFIG_ID or RUN_ID")
    return _unique_sorted(bars, "EA"), ({"config_id": next(iter(identities))[0], "run_id": next(iter(identities))[1]}
                                          if identities else {})


def _unique_sorted(bars: Iterable[Bar], source: str) -> list[Bar]:
    result = sorted(bars, key=lambda b: b.close_ms)
    seen: set[int] = set()
    for bar in result:
        if bar.close_ms in seen:
            raise ValueError(f"{source} has duplicate M5 close timestamp {bar.close_ms}")
        seen.add(bar.close_ms)
    return result


def _quantile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * q
    lower = math.floor(position)
    upper = math.ceil(position)
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def _distribution(values: list[float]) -> dict[str, float | int | None]:
    return {"count": len(values), "median": _quantile(values, 0.5), "p95": _quantile(values, 0.95),
            "max": max(values) if values else None}


def _atr(bars: list[Bar], period: int = 14) -> list[float | None]:
    tr: list[float] = []
    for i, bar in enumerate(bars):
        if i == 0:
            tr.append(bar.high - bar.low)
        else:
            prev = bars[i - 1].close
            tr.append(max(bar.high - bar.low, abs(bar.high - prev), abs(bar.low - prev)))
    out: list[float | None] = [None] * len(bars)
    if len(bars) < period:
        return out
    value = sum(tr[:period]) / period
    out[period - 1] = value
    for i in range(period, len(tr)):
        value = (value * (period - 1) + tr[i]) / period
        out[i] = value
    return out


def _ema(bars: list[Bar], period: int) -> list[float]:
    if not bars:
        return []
    alpha = 2 / (period + 1)
    result = [bars[0].close]
    for bar in bars[1:]:
        result.append(alpha * bar.close + (1 - alpha) * result[-1])
    return result


def _crosses(bars: list[Bar], fast: list[float], slow: list[float]) -> set[tuple[int, str]]:
    events: set[tuple[int, str]] = set()
    for i in range(1, len(bars)):
        before, after = fast[i - 1] - slow[i - 1], fast[i] - slow[i]
        if before <= 0 < after:
            events.add((bars[i].close_ms, "UP"))
        elif before >= 0 > after:
            events.add((bars[i].close_ms, "DOWN"))
    return events


def _iso(ms: int) -> str:
    return dt.datetime.fromtimestamp(ms / 1000, tz=dt.timezone.utc).isoformat().replace("+00:00", "Z")


def _offset_candidates(tv_times: set[int], ea_times: set[int], exact: int) -> list[dict[str, int]]:
    candidates = []
    for shift_minutes in range(-14 * 60, 14 * 60 + 1, 30):
        if shift_minutes == 0:
            continue
        shift = shift_minutes * 60_000
        count = len({t + shift for t in tv_times} & ea_times)
        if count > exact:
            candidates.append({"shift_tv_minutes": shift_minutes, "matched_bars": count})
    candidates.sort(key=lambda x: (-x["matched_bars"], abs(x["shift_tv_minutes"]), x["shift_tv_minutes"]))
    return candidates[:5]


def compare_feeds(tv_bars: list[Bar], ea_bars: list[Bar], *, ea_identity: dict[str, str] | None = None,
                  synthetic: bool = False) -> dict:
    tv_by = {b.close_ms: b for b in tv_bars}
    ea_by = {b.close_ms: b for b in ea_bars}
    common = sorted(tv_by.keys() & ea_by.keys())
    tv_only, ea_only = sorted(tv_by.keys() - ea_by.keys()), sorted(ea_by.keys() - tv_by.keys())

    by_field: dict[str, list[float]] = {x: [] for x in ("open", "high", "low", "close")}
    all_price_diffs: list[float] = []
    for timestamp in common:
        t, e = tv_by[timestamp], ea_by[timestamp]
        for field in by_field:
            difference = abs(getattr(t, field) - getattr(e, field))
            by_field[field].append(difference)
            all_price_diffs.append(difference)

    tv_atr, ea_atr = _atr(tv_bars), _atr(ea_bars)
    tv_ema9, ea_ema9 = _ema(tv_bars, 9), _ema(ea_bars, 9)
    tv_ema20, ea_ema20 = _ema(tv_bars, 20), _ema(ea_bars, 20)
    index_tv = {bar.close_ms: i for i, bar in enumerate(tv_bars)}
    index_ea = {bar.close_ms: i for i, bar in enumerate(ea_bars)}
    indicator_diffs: dict[str, list[float]] = {x: [] for x in ("atr14", "ema9", "ema20")}
    for timestamp in common:
        ti, ei = index_tv[timestamp], index_ea[timestamp]
        if tv_atr[ti] is not None and ea_atr[ei] is not None:
            indicator_diffs["atr14"].append(abs(tv_atr[ti] - ea_atr[ei]))
        indicator_diffs["ema9"].append(abs(tv_ema9[ti] - ea_ema9[ei]))
        indicator_diffs["ema20"].append(abs(tv_ema20[ti] - ea_ema20[ei]))

    tv_crosses = _crosses(tv_bars, tv_ema9, tv_ema20)
    ea_crosses = _crosses(ea_bars, ea_ema9, ea_ema20)
    same_crosses = tv_crosses & ea_crosses
    offsets = _offset_candidates(set(tv_by), set(ea_by), len(common))
    return {
        "status": "SYNTHETIC" if synthetic else "DIAGNOSTIC",
        "timestamp_basis": "bar close, Unix milliseconds UTC; TV open timestamps are normalized by adding 5 minutes",
        "ea_identity": ea_identity or {},
        "counts": {"tradingview_bars": len(tv_bars), "mt5_bars": len(ea_bars), "matched": len(common),
                   "tv_only": len(tv_only), "mt5_only": len(ea_only)},
        "coverage_pct": {"tradingview": 100 * len(common) / len(tv_bars) if tv_bars else None,
                         "mt5": 100 * len(common) / len(ea_bars) if ea_bars else None},
        "ohlc_abs_price_difference": {**{k: _distribution(v) for k, v in by_field.items()},
                                       "all_ohlc": _distribution(all_price_diffs),
                                       "percentile_method": "linear interpolation on sorted absolute differences"},
        "indicator_abs_differences": {k: _distribution(v) for k, v in indicator_diffs.items()},
        "indicator_method": {"atr14": "True Range with first TR=high-low; Wilder RMA, SMA seed over 14 bars",
                             "ema9_ema20": "recursive EMA seeded from each feed's first close; feed comparison only"},
        "crosses": {"tradingview": len(tv_crosses), "mt5": len(ea_crosses), "same_time_same_direction": len(same_crosses),
                    "same_events": [{"close_utc": _iso(t), "direction": d} for t, d in sorted(same_crosses)],
                    "tv_unmatched": [{"close_utc": _iso(t), "direction": d} for t, d in sorted(tv_crosses - ea_crosses)],
                    "mt5_unmatched": [{"close_utc": _iso(t), "direction": d} for t, d in sorted(ea_crosses - tv_crosses)]},
        "missing_candles": {"tv_only_count": len(tv_only), "tv_only_close_utc_sample": [_iso(t) for t in tv_only[:10]],
                            "mt5_only_count": len(ea_only), "mt5_only_close_utc_sample": [_iso(t) for t in ea_only[:10]]},
        "timezone_suspicion": {"exact_matches": len(common), "candidate_offsets_only": offsets,
                               "interpretation": "Offsets are hypotheses to inspect; no timestamp shift is applied and they do not identify the better feed."},
        "conclusion": "No feed is ranked. Actual feed quality requires PO-provided TradingView and MT5 OHLC exports.",
    }


def _offset(value: str) -> float:
    try:
        hours = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("UTC offset must be numeric hours (example: 7 or 5.5)") from exc
    if not -14 <= hours <= 14:
        raise argparse.ArgumentTypeError("UTC offset must be within -14..14 hours")
    return hours


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tv-csv", required=True, help="TradingView M5 OHLC CSV")
    parser.add_argument("--ea-bar", required=True, help="one EA 1.1 BAR CSV")
    parser.add_argument("--tv-time-column", default="time")
    parser.add_argument("--tv-time-is", choices=("open", "close"), default="open")
    parser.add_argument("--tv-timezone", help="IANA zone used only for naive TV timestamps")
    parser.add_argument("--tv-utc-offset", type=_offset, help="fixed UTC offset in hours, used only for naive TV timestamps")
    parser.add_argument("--tv-open-column", default="open")
    parser.add_argument("--tv-high-column", default="high")
    parser.add_argument("--tv-low-column", default="low")
    parser.add_argument("--tv-close-column", default="close")
    parser.add_argument("--out", help="optional JSON report path; default stdout")
    parser.add_argument("--synthetic", action="store_true", help="label report as SYNTHETIC")
    args = parser.parse_args(argv)
    if args.tv_timezone and args.tv_utc_offset is not None:
        parser.error("choose only one of --tv-timezone and --tv-utc-offset")
    try:
        tv = load_tv_bars(args.tv_csv, time_column=args.tv_time_column, time_is=args.tv_time_is,
                          timezone=args.tv_timezone, utc_offset_hours=args.tv_utc_offset,
                          columns=(args.tv_open_column, args.tv_high_column, args.tv_low_column, args.tv_close_column))
        ea, identity = load_ea_bars(args.ea_bar)
        report = compare_feeds(tv, ea, ea_identity=identity, synthetic=args.synthetic)
        rendered = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
        if args.out:
            Path(args.out).write_text(rendered, encoding="utf-8", newline="\n")
        else:
            sys.stdout.write(rendered)
        return 0
    except (OSError, ValueError) as exc:
        print(f"feed_compare: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
