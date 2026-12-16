"""Dual-scenario timestamp normalization, DST ambiguity handling, gap inventory, and spread tables."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Iterable, Sequence
from zoneinfo import ZoneInfo

import tzdata

from .adapter import HistDataError, Tick, parse_archive
from .contracts import (
    DATASET_ID,
    NEW_YORK_TZ_NAME,
    TIMEZONE_SCENARIO_IDS,
    TZ_SCENARIO_NEW_YORK,
    TZ_SCENARIO_PROVIDER_EST,
    DataGapClass,
    EvaluabilityStatus,
    Quote,
    SourceRef,
    canonical_sha256,
)

_NY_TZ = ZoneInfo(NEW_YORK_TZ_NAME)
_EST_FIXED_OFFSET = timedelta(hours=-5)
_DEFAULT_TZDB_VERSION = getattr(tzdata, "__version__", "unknown")


@dataclass(frozen=True)
class GapRecord:
    gap_class: DataGapClass
    start_utc: datetime
    end_utc: datetime
    duration_seconds: int
    source_month: str
    detail: str


@dataclass(frozen=True)
class PartitionSummary:
    utc_month: str
    start_utc: datetime
    end_utc: datetime
    quote_count: int
    first_utc: datetime
    last_utc: datetime


@dataclass(frozen=True)
class NormalizationResult:
    scenario_id: str
    source_month: str
    tzdb_version: str
    conversion_config_hash: str
    quotes: tuple[Quote, ...]
    non_monotonic_utc_count: int
    utc_collision_count: int
    flagged_dst_count: int
    not_evaluable_dates: tuple[str, ...]
    day_evaluability: dict[str, EvaluabilityStatus]
    daily_quote_counts: dict[str, int]
    hourly_quote_counts: dict[str, int]
    gaps: tuple[GapRecord, ...]
    partitions: tuple[PartitionSummary, ...]
    month_median_spread: Decimal | None


def parse_source_timestamp_wall(ts_text: str) -> datetime:
    """Parse HistData 'YYYYMMDD HHMMSSNNN' source timestamp into naive wall time."""
    if not isinstance(ts_text, str) or not re.fullmatch(r"[0-9]{8} [0-9]{9}", ts_text):
        raise HistDataError(f"invalid HistData timestamp format: {ts_text!r}")
    year = int(ts_text[0:4])
    month = int(ts_text[4:6])
    day = int(ts_text[6:8])
    hour = int(ts_text[9:11])
    minute = int(ts_text[11:13])
    second = int(ts_text[13:15])
    millis = int(ts_text[15:18])
    try:
        return datetime(year, month, day, hour, minute, second, millis * 1000)
    except ValueError as exc:
        raise HistDataError(f"invalid wall datetime: {ts_text!r}") from exc


def scenario_config_hash(scenario_id: str, tzdb_version: str) -> str:
    if scenario_id not in TIMEZONE_SCENARIO_IDS:
        raise HistDataError(f"unsupported timezone scenario: {scenario_id!r}")
    return canonical_sha256(
        {
            "scenario_id": scenario_id,
            "tzdb_version": tzdb_version,
            "ny_tz": NEW_YORK_TZ_NAME,
            "fixed_offset_hours": -5 if scenario_id == TZ_SCENARIO_PROVIDER_EST else None,
        }
    )


def map_quote_to_scenario(
    tick: Tick,
    scenario_id: str,
    *,
    tzdb_version: str | None = None,
    conversion_config_hash: str | None = None,
    source_ref: SourceRef | None = None,
) -> Quote:
    """Map one raw HistData Tick into a timezone-scenario Quote preserving raw fields."""
    if scenario_id not in TIMEZONE_SCENARIO_IDS:
        raise HistDataError(f"unsupported timezone scenario: {scenario_id!r}")
    tz_ver = tzdb_version or _DEFAULT_TZDB_VERSION
    cfg_hash = conversion_config_hash or scenario_config_hash(scenario_id, tz_ver)
    wall = parse_source_timestamp_wall(tick.source_timestamp_text)

    if scenario_id == TZ_SCENARIO_PROVIDER_EST:
        offset_sec = int(_EST_FIXED_OFFSET.total_seconds())
        ts_utc = (wall - _EST_FIXED_OFFSET).replace(tzinfo=timezone.utc)
        fold = 0
        ambiguous = False
        nonexistent = False
    else:
        u0 = wall.replace(tzinfo=_NY_TZ, fold=0).astimezone(timezone.utc)
        u1 = wall.replace(tzinfo=_NY_TZ, fold=1).astimezone(timezone.utc)
        rt0 = u0.astimezone(_NY_TZ).replace(tzinfo=None)
        rt1 = u1.astimezone(_NY_TZ).replace(tzinfo=None)
        if rt0 != wall and rt1 != wall:
            nonexistent = True
            ambiguous = False
            fold = 0
            pre_offset = (wall - timedelta(hours=2)).replace(tzinfo=_NY_TZ).utcoffset()
            assert pre_offset is not None
            offset_sec = int(pre_offset.total_seconds())
            ts_utc = (wall - pre_offset).replace(tzinfo=timezone.utc)
        elif u0 != u1:
            ambiguous = True
            nonexistent = False
            fold = 0
            offset0 = wall.replace(tzinfo=_NY_TZ, fold=0).utcoffset()
            assert offset0 is not None
            offset_sec = int(offset0.total_seconds())
            ts_utc = u0
        else:
            ambiguous = False
            nonexistent = False
            fold = 0
            offset0 = wall.replace(tzinfo=_NY_TZ, fold=0).utcoffset()
            assert offset0 is not None
            offset_sec = int(offset0.total_seconds())
            ts_utc = u0

    norm_vol = None if tick.source_volume_raw == 0 else tick.source_volume_raw
    return Quote(
        source_timestamp_text=tick.source_timestamp_text,
        source_row_seq=tick.source_row_seq,
        bid=tick.bid,
        ask=tick.ask,
        source_volume_raw=tick.source_volume_raw,
        normalized_volume=norm_vol,
        timestamp_utc=ts_utc,
        scenario_id=scenario_id,
        utc_offset_seconds=offset_sec,
        fold=fold,
        ambiguous=ambiguous,
        nonexistent=nonexistent,
        tzdb_version=tz_ver,
        conversion_config_hash=cfg_hash,
        source_ref=source_ref,
    )


def compute_exact_median_spread(spreads: Sequence[Decimal]) -> Decimal:
    """Compute exact Decimal median (average of middle two elements when even)."""
    if not spreads:
        raise HistDataError("cannot compute median spread from empty sequence")
    ordered = sorted(spreads)
    n = len(ordered)
    mid = n // 2
    if n % 2 == 1:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / Decimal("2")


def _previous_month(month: str) -> str:
    y_s, m_s = month.split("-")
    y, m = int(y_s), int(m_s)
    if m == 1:
        return f"{y - 1:04d}-12"
    return f"{y:04d}-{m - 1:02d}"


def build_prior_month_spread_table(
    month_spreads: dict[str, Decimal | None],
    *,
    target_months: Sequence[str],
) -> dict[str, Decimal | None]:
    """Lookup completed previous source-month (m-1) median spread; missing -> None (COST_INPUT_MISSING)."""
    return {month: month_spreads.get(_previous_month(month)) for month in target_months}


def _utc_month_bounds(utc_month: str) -> tuple[datetime, datetime]:
    y, m = map(int, utc_month.split("-"))
    start = datetime(y, m, 1, 0, 0, tzinfo=timezone.utc)
    if m == 12:
        end = datetime(y + 1, 1, 1, 0, 0, tzinfo=timezone.utc)
    else:
        end = datetime(y, m + 1, 1, 0, 0, tzinfo=timezone.utc)
    return start, end


def normalize_ticks(
    ticks: Iterable[Tick],
    *,
    scenario_id: str,
    source_month: str,
    archive_sha256: str = "",
    tzdb_version: str | None = None,
    unclassified_gap_threshold_seconds: int = 3600,
    provider_reported_gaps: Sequence[tuple[datetime, datetime, str]] = (),
    market_closed_intervals: Sequence[tuple[datetime, datetime, str]] = (),
) -> NormalizationResult:
    """Normalize a tick stream into scenario UTC quotes, gap inventory, and partitions without reordering."""
    tz_ver = tzdb_version or _DEFAULT_TZDB_VERSION
    cfg_hash = scenario_config_hash(scenario_id, tz_ver)

    quotes: list[Quote] = []
    spreads: list[Decimal] = []
    daily_counts: Counter[str] = Counter()
    hourly_counts: Counter[str] = Counter()
    bad_dates: set[str] = set()
    all_dates: set[str] = set()
    gaps: list[GapRecord] = []
    partitions_map: dict[str, list[Quote]] = defaultdict(list)

    non_monotonic = 0
    collisions = 0
    flagged_dst = 0
    prev_quote: Quote | None = None

    for gap_start, gap_end, detail in provider_reported_gaps:
        gaps.append(
            GapRecord(
                gap_class=DataGapClass.PROVIDER_REPORTED_GAP,
                start_utc=gap_start,
                end_utc=gap_end,
                duration_seconds=int((gap_end - gap_start).total_seconds()),
                source_month=source_month,
                detail=detail,
            )
        )
    for cl_start, cl_end, detail in market_closed_intervals:
        gaps.append(
            GapRecord(
                gap_class=DataGapClass.MARKET_CLOSED_AUTHORITY,
                start_utc=cl_start,
                end_utc=cl_end,
                duration_seconds=int((cl_end - cl_start).total_seconds()),
                source_month=source_month,
                detail=detail,
            )
        )

    for tick in ticks:
        src_ref = SourceRef(
            dataset_id=DATASET_ID,
            source_month=source_month,
            source_member=tick.source_member,
            source_timestamp_text=tick.source_timestamp_text,
            source_row_seq=tick.source_row_seq,
            archive_sha256=archive_sha256,
        )
        q = map_quote_to_scenario(
            tick,
            scenario_id,
            tzdb_version=tz_ver,
            conversion_config_hash=cfg_hash,
            source_ref=src_ref,
        )
        quotes.append(q)
        spreads.append(q.ask - q.bid)
        day_key = q.timestamp_utc.date().isoformat()
        hour_key = q.timestamp_utc.strftime("%Y-%m-%dT%H:00:00Z")
        utc_month = q.timestamp_utc.strftime("%Y-%m")
        all_dates.add(day_key)
        daily_counts[day_key] += 1
        hourly_counts[hour_key] += 1
        partitions_map[utc_month].append(q)

        if q.ambiguous or q.nonexistent:
            flagged_dst += 1
            bad_dates.add(day_key)

        if prev_quote is not None:
            if q.timestamp_utc < prev_quote.timestamp_utc:
                non_monotonic += 1
                bad_dates.add(day_key)
                bad_dates.add(prev_quote.timestamp_utc.date().isoformat())
            elif q.timestamp_utc == prev_quote.timestamp_utc:
                collisions += 1
                if q.source_timestamp_text != prev_quote.source_timestamp_text:
                    bad_dates.add(day_key)
                    bad_dates.add(prev_quote.timestamp_utc.date().isoformat())
            else:
                delta_sec = int((q.timestamp_utc - prev_quote.timestamp_utc).total_seconds())
                if delta_sec > unclassified_gap_threshold_seconds:
                    covered = any(
                        g.start_utc <= prev_quote.timestamp_utc and q.timestamp_utc <= g.end_utc
                        for g in gaps
                    )
                    if not covered:
                        gaps.append(
                            GapRecord(
                                gap_class=DataGapClass.UNCLASSIFIED_GAP,
                                start_utc=prev_quote.timestamp_utc,
                                end_utc=q.timestamp_utc,
                                duration_seconds=delta_sec,
                                source_month=source_month,
                                detail=f"inter-quote gap {delta_sec}s > {unclassified_gap_threshold_seconds}s",
                            )
                        )
        prev_quote = q

    day_eval = {
        d: (EvaluabilityStatus.NOT_EVALUABLE if d in bad_dates else EvaluabilityStatus.EVALUABLE)
        for d in sorted(all_dates)
    }
    partitions = []
    for utc_month in sorted(partitions_map):
        p_quotes = partitions_map[utc_month]
        start_u, end_u = _utc_month_bounds(utc_month)
        partitions.append(
            PartitionSummary(
                utc_month=utc_month,
                start_utc=start_u,
                end_utc=end_u,
                quote_count=len(p_quotes),
                first_utc=p_quotes[0].timestamp_utc,
                last_utc=p_quotes[-1].timestamp_utc,
            )
        )

    median_spread = compute_exact_median_spread(spreads) if spreads else None
    return NormalizationResult(
        scenario_id=scenario_id,
        source_month=source_month,
        tzdb_version=tz_ver,
        conversion_config_hash=cfg_hash,
        quotes=tuple(quotes),
        non_monotonic_utc_count=non_monotonic,
        utc_collision_count=collisions,
        flagged_dst_count=flagged_dst,
        not_evaluable_dates=tuple(sorted(bad_dates)),
        day_evaluability=day_eval,
        daily_quote_counts=dict(sorted(daily_counts.items())),
        hourly_quote_counts=dict(sorted(hourly_counts.items())),
        gaps=tuple(gaps),
        partitions=tuple(partitions),
        month_median_spread=median_spread,
    )


def normalize_archive_file(
    archive_path: str | Path,
    *,
    source_month: str,
    scenario_id: str,
) -> NormalizationResult:
    """Stream an external ZIP archive through adapter.parse_archive and normalize it."""
    ticks, meta = parse_archive(archive_path, expected_source_month=source_month)
    return normalize_ticks(
        ticks,
        scenario_id=scenario_id,
        source_month=source_month,
        archive_sha256=meta["archive_sha256"],
    )
