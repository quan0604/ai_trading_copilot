#!/usr/bin/env python3
"""Exact-UTC adapter for Feed Inspector M5 exports; separates feed values from coverage."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import os
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from feed_compare import Bar, load_ea_bars, load_tv_bars
from parity_schema import InvalidData, M5_MS, parse_time_ms
from tick_inventory import validate_output_paths

M5_HEADERS = (
    "record_type", "bar_open_server", "bar_open_utc", "bar_close_server", "bar_close_utc",
    "open", "high", "low", "close", "tick_volume", "real_volume", "spread_points", "note",
)
PRICE_FIELDS = ("open", "high", "low", "close")


@dataclass
class FeedInspectorData:
    bars: list[Bar] = field(default_factory=list)
    record_types: Counter[str] = field(default_factory=Counter)
    issues: list[dict[str, Any]] = field(default_factory=list)
    duplicate_keys: list[int] = field(default_factory=list)
    bar_metadata: dict[int, dict[str, Any]] = field(default_factory=dict)


def _timestamp_utc_ms(raw: str, name: str, line_no: int) -> int:
    text = raw.strip()
    try:
        if text.endswith(("Z", "z")) and "." in text:
            parsed = dt.datetime.strptime(text[:-1], "%Y.%m.%d %H:%M:%S").replace(tzinfo=dt.timezone.utc)
        else:
            parsed = dt.datetime.fromisoformat(text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text)
    except ValueError:
        parsed = None
        for pattern in ("%Y.%m.%d %H:%M:%S", "%Y.%m.%d %H:%M"):
            try:
                parsed = dt.datetime.strptime(text, pattern)
                break
            except ValueError:
                pass
        if parsed is None:
            raise InvalidData(f"Feed Inspector M5 line {line_no}: {name} timestamp invalid")
    # The _utc column is the explicit source contract. If its value has no
    # offset, interpret the wall time as UTC; do not infer from server columns.
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    if parsed.utcoffset() != dt.timedelta(0):
        raise InvalidData(f"Feed Inspector M5 line {line_no}: {name} must be UTC")
    delta = parsed.astimezone(dt.timezone.utc) - dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)
    if delta.microseconds % 1000:
        raise InvalidData(f"Feed Inspector M5 line {line_no}: {name} is more precise than milliseconds")
    return (delta.days * 86_400 + delta.seconds) * 1000 + delta.microseconds // 1000


def _number(raw: str, name: str, line_no: int) -> float:
    try:
        value = float(raw.strip())
    except (AttributeError, ValueError) as exc:
        raise InvalidData(f"Feed Inspector M5 line {line_no}: {name} is not numeric") from exc
    if not math.isfinite(value):
        raise InvalidData(f"Feed Inspector M5 line {line_no}: {name} must be finite")
    return value


def _integer(raw: str, name: str, line_no: int) -> int:
    text = raw.strip()
    if not text.isdecimal():
        raise InvalidData(f"Feed Inspector M5 line {line_no}: {name} must be a non-negative integer")
    return int(text)


def _status_words(record_type: str, note: str, open_utc: str = "", close_utc: str = "") -> set[str]:
    text = f"{record_type} {open_utc} {close_utc} {note}".upper()
    return {word for word in ("DST_AMBIGUOUS", "QUERY_ERROR") if word in text}


def load_feed_inspector_m5(path: str) -> FeedInspectorData:
    data = FeedInspectorData()
    try:
        fh = open(path, "r", encoding="utf-8-sig", newline="")
    except OSError as exc:
        raise InvalidData(f"Feed Inspector M5 CSV cannot be read: {Path(path).name}") from exc
    with fh:
        try:
            reader = csv.DictReader(fh, strict=True)
            if not reader.fieldnames or tuple(name.strip() for name in reader.fieldnames) != M5_HEADERS:
                raise InvalidData("Feed Inspector M5 CSV schema mismatch: expected the documented 13-column order")
            seen: dict[int, int] = {}
            for line_no, row in enumerate(reader, 2):
                if None in row or any(value is None for value in row.values()):
                    raise InvalidData(f"Feed Inspector M5 CSV malformed field count near line {reader.line_num}")
                record_type = (row["record_type"] or "").strip().upper()
                note = (row["note"] or "").strip()
                data.record_types[record_type or "(EMPTY)"] += 1
                open_utc = (row["bar_open_utc"] or "").strip()
                close_utc = (row["bar_close_utc"] or "").strip()
                statuses = _status_words(record_type, note, open_utc, close_utc)
                for status in sorted(statuses):
                    data.issues.append({"line": line_no, "category": status, "detail": note[:240] or record_type})
                if record_type not in {"BAR", "M5", "DST_AMBIGUOUS", "QUERY_ERROR", "RUN_STATUS"}:
                    data.issues.append({"line": line_no, "category": "UNKNOWN_RECORD_TYPE",
                                        "detail": f"record_type={record_type or '(empty)'}; row not used as a bar"})
                    continue
                if record_type in {"DST_AMBIGUOUS", "QUERY_ERROR", "RUN_STATUS"} or statuses:
                    if record_type == "RUN_STATUS":
                        data.issues.append({"line": line_no, "category": "RUN_STATUS", "detail": note[:240]})
                    continue
                for name in ("bar_open_server", "bar_close_server"):
                    if not (row[name] or "").strip():
                        raise InvalidData(f"Feed Inspector M5 line {line_no}: {name} is empty")
                open_ms = _timestamp_utc_ms(row["bar_open_utc"], "bar_open_utc", line_no)
                close_ms = _timestamp_utc_ms(row["bar_close_utc"], "bar_close_utc", line_no)
                if close_ms - open_ms != M5_MS or close_ms % M5_MS:
                    raise InvalidData(f"Feed Inspector M5 line {line_no}: UTC open/close is not an exact aligned M5 bar")
                values = {name: _number(row[name], name, line_no) for name in PRICE_FIELDS}
                bar = Bar(close_ms, values["open"], values["high"], values["low"], values["close"])
                if (bar.high < bar.low or bar.high < max(bar.open, bar.close)
                        or bar.low > min(bar.open, bar.close)):
                    data.issues.append({"line": line_no, "category": "INVALID_OHLC",
                                        "detail": "high/low do not contain open/close or high < low"})
                    continue
                tick_volume = _integer(row["tick_volume"], "tick_volume", line_no)
                real_volume = _integer(row["real_volume"], "real_volume", line_no)
                spread_points = _integer(row["spread_points"], "spread_points", line_no)
                if close_ms in seen:
                    data.duplicate_keys.append(close_ms)
                    data.issues.append({"line": line_no, "category": "DUPLICATE_UTC_BAR_CLOSE",
                                        "detail": f"same exact UTC close as line {seen[close_ms]}"})
                else:
                    seen[close_ms] = line_no
                data.bars.append(bar)
                data.bar_metadata.setdefault(close_ms, {
                    "tick_volume": tick_volume, "real_volume": real_volume,
                    "spread_points": spread_points, "note": note,
                    "bar_open_server": row["bar_open_server"], "bar_close_server": row["bar_close_server"],
                })
        except csv.Error as exc:
            raise InvalidData(f"Feed Inspector M5 malformed CSV quoting near line {reader.line_num}: {exc}") from exc
    return data


def compare_feed_inspector(data: FeedInspectorData, reference_bars: list[Bar], *,
                           audit_from: str | int, audit_to: str | int,
                           warmup_from: str | int | None = None,
                           warmup_to: str | int | None = None,
                           reference_source: str = "reference") -> dict[str, Any]:
    start_ms, end_ms = parse_time_ms(audit_from), parse_time_ms(audit_to)
    if start_ms >= end_ms:
        raise InvalidData("audit_from must precede audit_to")
    if (warmup_from is None) != (warmup_to is None):
        raise InvalidData("warmup requires both --warmup-from and --warmup-to")
    warm_start = warm_end = None
    if warmup_from is not None and warmup_to is not None:
        warm_start, warm_end = parse_time_ms(warmup_from), parse_time_ms(warmup_to)
        if warm_start >= warm_end or warm_end != start_ms:
            raise InvalidData("warmup must be a non-empty range ending exactly at audit_from")

    if len(data.duplicate_keys):
        duplicate_set = set(data.duplicate_keys)
        fi_by_key = {bar.close_ms: bar for bar in data.bars if bar.close_ms not in duplicate_set}
    else:
        fi_by_key = {bar.close_ms: bar for bar in data.bars}
    ref_counts = Counter(bar.close_ms for bar in reference_bars)
    duplicate_reference_keys = {key for key, count in ref_counts.items() if count > 1}
    ref_by_key = {bar.close_ms: bar for bar in reference_bars if bar.close_ms not in duplicate_reference_keys}

    def scope(start: int, end: int) -> dict[str, Any]:
        fi = {k: v for k, v in fi_by_key.items() if start <= k < end}
        ref = {k: v for k, v in ref_by_key.items() if start <= k < end}
        common = sorted(fi.keys() & ref.keys())
        missing = sorted(ref.keys() - fi.keys())
        extra = sorted(fi.keys() - ref.keys())
        differences: list[dict[str, Any]] = []
        for key in common:
            left, right = fi[key], ref[key]
            diffs = {name: abs(getattr(left, name) - getattr(right, name)) for name in PRICE_FIELDS}
            if any(value != 0 for value in diffs.values()):
                differences.append({"bar_close_utc_ms": key, "absolute_differences": diffs})
        return {
            "reference_bar_count": len(ref), "feed_inspector_bar_count": len(fi),
            "exact_timestamp_matches": len(common),
            "missing_in_feed_inspector_count": len(missing),
            "missing_in_feed_inspector_utc_ms": missing[:100],
            "missing_classification": "COVERAGE_DIFFERENCE_WHERE_REFERENCE_HAS_BAR",
            "extra_in_feed_inspector_count": len(extra), "extra_in_feed_inspector_utc_ms": extra[:100],
            "extra_classification": "COVERAGE_DIFFERENCE_WHERE_FEED_INSPECTOR_HAS_BAR",
            "common_timestamp_feed_difference_count": len(differences),
            "feed_differences": differences[:100],
            "coverage_note": ("missing/extra timestamps are unclassified coverage differences; they are not labeled "
                              "lost data or market closures. OHLC differences are reported only on exact shared UTC closes"),
            "market_session_coverage": ("NOT_EVALUATED: no approved session/closure calendar supplied; timestamps absent "
                                        "from both feeds cannot be classified as closures or missing exports"),
        }

    audit = scope(start_ms, end_ms)
    warmup = scope(warm_start, warm_end) if warm_start is not None and warm_end is not None else None
    statuses = Counter(issue["category"] for issue in data.issues)
    return {
        "schema_version": 1,
        "source": "Feed Inspector M5 CSV contract (BAR; legacy M5 accepted)",
        "reference_source": reference_source,
        "audit_window": {"from_utc_ms": start_ms, "to_utc_ms": end_ms, "boundary": "[from,to)"},
        "warmup_window": ({"from_utc_ms": warm_start, "to_utc_ms": warm_end, "boundary": "[from,to)"}
                           if warm_start is not None else None),
        "warmup_status": "INCLUDED" if warmup is not None else "NOT_REQUESTED",
        "audit": audit,
        "warmup": warmup,
        "record_type_counts": dict(data.record_types),
        "bar_record_count": data.record_types.get("BAR", 0),
        "parsed_bar_record_count": len(data.bars),
        "duplicate_utc_bar_close_count": len(data.duplicate_keys),
        "duplicate_reference_utc_bar_close_count": len(duplicate_reference_keys),
        "issue_counts": dict(statuses),
        "issues": data.issues[:100],
        "qualification": ("UNVERIFIED" if data.issues or duplicate_reference_keys
                          or _has_coverage_difference(audit, warmup) else "STRUCTURAL_COMPARE_ONLY"),
        "join_rule": "exact bar_close_utc milliseconds UTC; no fuzzy matching, shifting, or DST inference",
        "utc_time_interpretation": ("bar_*_utc is parsed from its UTC field only; YYYY.MM.DD HH:MM:SSZ is explicit UTC; "
                                    "no conversion from server time or inferred timezone is performed"),
    }


def _has_coverage_difference(audit: dict[str, Any], warmup: dict[str, Any] | None) -> bool:
    scopes = [audit] + ([warmup] if warmup is not None else [])
    return any(scope["missing_in_feed_inspector_count"] or scope["extra_in_feed_inspector_count"]
               for scope in scopes)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Compare Feed Inspector M5 against a reference by exact UTC close.")
    parser.add_argument("--m5-csv", required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--reference-tv-csv")
    group.add_argument("--reference-ea-bar")
    parser.add_argument("--reference-label", default="reference")
    parser.add_argument("--tv-time-column", default="time")
    parser.add_argument("--tv-time-is", choices=("open", "close"), default="open")
    parser.add_argument("--tv-timezone")
    parser.add_argument("--tv-utc-offset", type=float)
    parser.add_argument("--audit-from", required=True)
    parser.add_argument("--audit-to", required=True)
    parser.add_argument("--warmup-from")
    parser.add_argument("--warmup-to")
    parser.add_argument("--out", help="JSON report path; default stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        # Reject every input/output collision before any Feed Inspector or reference data is read.
        validate_output_paths([args.m5_csv, args.reference_tv_csv, args.reference_ea_bar], [args.out])
        data = load_feed_inspector_m5(args.m5_csv)
        if args.reference_ea_bar:
            reference, identity = load_ea_bars(args.reference_ea_bar)
            label = args.reference_label if args.reference_label != "reference" else (
                f"EA BAR {identity.get('config_id', 'unknown')} / {identity.get('run_id', 'unknown')}")
        else:
            reference = load_tv_bars(
                args.reference_tv_csv, time_column=args.tv_time_column, time_is=args.tv_time_is,
                timezone=args.tv_timezone, utc_offset_hours=args.tv_utc_offset,
            )
            label = args.reference_label
        report = compare_feed_inspector(
            data, reference, audit_from=args.audit_from, audit_to=args.audit_to,
            warmup_from=args.warmup_from, warmup_to=args.warmup_to, reference_source=label,
        )
        rendered = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
        if args.out:
            with open(args.out, "x", encoding="utf-8", newline="\n") as fh:
                fh.write(rendered)
            print(f"Wrote {args.out}")
        else:
            sys.stdout.write(rendered)
        return 0
    except (InvalidData, ValueError, OSError) as exc:
        print(f"feed_inspector.py: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
