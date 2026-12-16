"""Market Engine: deterministic quote replay, session clock, Bid-only OHLC, Wilder ATR, and warm-up."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Iterable, Iterator, Sequence
from zoneinfo import ZoneInfo

from .contracts import (
    LONDON_TZ_NAME,
    NEW_YORK_TZ_NAME,
    WARMUP_MIN_D1,
    WARMUP_MIN_M15,
    Bar,
    CalendarEvent,
    DataGapClass,
    EvaluabilityStatus,
    MarketSnapshot,
    Quote,
    SourceRef,
)
from .normalization import GapRecord

_LONDON_TZ = ZoneInfo(LONDON_TZ_NAME)
_NY_TZ = ZoneInfo(NEW_YORK_TZ_NAME)
_BLOCKING_GAP_CLASSES = frozenset(
    {
        DataGapClass.ARCHIVE_MISSING,
        DataGapClass.DOWNLOAD_ERROR,
        DataGapClass.PARSE_ERROR,
        DataGapClass.PROVIDER_REPORTED_GAP,
        DataGapClass.UNCLASSIFIED_GAP,
    }
)


@dataclass(frozen=True)
class WarmupStatus:
    status: EvaluabilityStatus
    complete_d1_count: int
    complete_m15_count: int
    prev_close: Decimal | None
    atr_d1_seed: Decimal | None
    atr_m15_seed: Decimal | None
    reason: str | None = None


class EventClock:
    """Deterministic quote replay enforcing non-decreasing UTC timestamps and increasing source sequence."""

    def __init__(self, quotes: Iterable[Quote]) -> None:
        self._quotes = quotes

    def __iter__(self) -> Iterator[Quote]:
        prev: Quote | None = None
        for q in self._quotes:
            if prev is not None:
                if q.timestamp_utc < prev.timestamp_utc:
                    raise ValueError(
                        f"quote stream out of deterministic replay order: {q.timestamp_utc} < {prev.timestamp_utc}"
                    )
                if q.timestamp_utc == prev.timestamp_utc and q.source_row_seq <= prev.source_row_seq:
                    raise ValueError(
                        f"quote stream out of deterministic sequence order at {q.timestamp_utc}: "
                        f"{q.source_row_seq} <= {prev.source_row_seq}"
                    )
            yield q
            prev = q


def london_open_utc(day_utc: date) -> datetime:
    """Return 08:00:00 Europe/London converted to UTC for the given calendar date."""
    local_dt = datetime(day_utc.year, day_utc.month, day_utc.day, 8, 0, 0, tzinfo=_LONDON_TZ)
    return local_dt.astimezone(timezone.utc)


def trading_date_for_utc(ts_utc: datetime) -> date:
    """Map UTC instant to NY-close (17:00 America/New_York) trading date, merging Sunday open into Monday."""
    if ts_utc.tzinfo is None:
        raise ValueError("ts_utc must be timezone-aware")
    ny_dt = ts_utc.astimezone(_NY_TZ)
    candidate = ny_dt.date() + timedelta(days=1) if ny_dt.time() >= time(17, 0) else ny_dt.date()
    if candidate.weekday() == 5:  # Saturday -> Monday
        candidate += timedelta(days=2)
    elif candidate.weekday() == 6:  # Sunday -> Monday (no Sunday D1 stub)
        candidate += timedelta(days=1)
    return candidate


def ny_trading_day_bounds(trading_date: date) -> tuple[datetime, datetime]:
    """Return [open_utc, close_utc) for a weekday NY-close trading date ending 17:00 America/New_York."""
    if trading_date.weekday() in (5, 6):
        raise ValueError(f"weekend date {trading_date} has no standalone D1 trading day")
    prev_day = trading_date - timedelta(days=1)
    open_utc = datetime(prev_day.year, prev_day.month, prev_day.day, 17, 0, 0, tzinfo=_NY_TZ).astimezone(timezone.utc)
    close_utc = datetime(trading_date.year, trading_date.month, trading_date.day, 17, 0, 0, tzinfo=_NY_TZ).astimezone(
        timezone.utc
    )
    return open_utc, close_utc


def _interval_for_quote(ts_utc: datetime, timeframe: str) -> tuple[datetime, datetime]:
    if ts_utc.tzinfo is None:
        raise ValueError("quote timestamp_utc must be timezone-aware")
    u = ts_utc.astimezone(timezone.utc)
    if timeframe == "M5":
        minute = (u.minute // 5) * 5
        open_u = u.replace(minute=minute, second=0, microsecond=0)
        return open_u, open_u + timedelta(minutes=5)
    if timeframe == "M15":
        minute = (u.minute // 15) * 15
        open_u = u.replace(minute=minute, second=0, microsecond=0)
        return open_u, open_u + timedelta(minutes=15)
    if timeframe == "D1":
        td = trading_date_for_utc(u)
        return ny_trading_day_bounds(td)
    raise ValueError(f"unsupported timeframe: {timeframe!r}")


def build_bid_bars(
    quotes: Iterable[Quote],
    timeframe: str,
    *,
    gaps: Sequence[GapRecord] = (),
    coverage_bounds: tuple[datetime, datetime] | None = None,
) -> list[Bar]:
    """Build Bid-only OHLC bars for M5, M15, or D1, excluding DST-flagged rows and marking gap/partial intervals NOT_EVALUABLE."""
    clean_quotes: list[Quote] = []
    flagged_intervals: set[tuple[datetime, datetime]] = set()
    for q in quotes:
        bounds = _interval_for_quote(q.timestamp_utc, timeframe)
        if q.ambiguous or q.nonexistent:
            flagged_intervals.add(bounds)
            continue
        clean_quotes.append(q)

    buckets: dict[tuple[datetime, datetime], list[Quote]] = defaultdict(list)
    for q in EventClock(clean_quotes):
        bounds = _interval_for_quote(q.timestamp_utc, timeframe)
        buckets[bounds].append(q)

    bars: list[Bar] = []
    for (open_u, close_u) in sorted(buckets):
        qs = buckets[(open_u, close_u)]
        has_dst_flag = (open_u, close_u) in flagged_intervals
        has_gap = any(
            g.gap_class in _BLOCKING_GAP_CLASSES and g.start_utc < close_u and g.end_utc > open_u
            for g in gaps
        )
        outside_cov = (
            coverage_bounds is not None and (open_u < coverage_bounds[0] or close_u > coverage_bounds[1])
        )
        complete = not has_dst_flag and not has_gap and not outside_cov
        evaluability = EvaluabilityStatus.EVALUABLE if complete else EvaluabilityStatus.NOT_EVALUABLE
        bids = [q.bid for q in qs]
        refs: tuple[SourceRef, ...] = tuple(q.source_ref for q in qs if q.source_ref is not None)
        bars.append(
            Bar(
                timeframe=timeframe,
                open_utc=open_u,
                close_utc=close_u,
                open_bid=bids[0],
                high_bid=max(bids),
                low_bid=min(bids),
                close_bid=bids[-1],
                complete=complete,
                evaluability=evaluability,
                tick_count=len(qs),
                source_refs=refs,
            )
        )
    return bars


def compute_wilder_atr(bars: Sequence[Bar], period: int = 14) -> list[Decimal | None]:
    """Compute exact Decimal Wilder RMA(period) seeded with SMA of the first `period` complete TRs."""
    if period <= 0:
        raise ValueError("period must be positive")
    out: list[Decimal | None] = [None] * len(bars)
    if len(bars) < period:
        return out

    trs: list[Decimal | None] = []
    prev_close: Decimal | None = None
    for bar in bars:
        if not bar.complete:
            trs.append(None)
            prev_close = None
            continue
        if prev_close is None:
            tr = bar.high_bid - bar.low_bid
        else:
            tr = max(
                bar.high_bid - bar.low_bid,
                abs(bar.high_bid - prev_close),
                abs(bar.low_bid - prev_close),
            )
        trs.append(tr)
        prev_close = bar.close_bid

    period_dec = Decimal(period)
    prev_factor = Decimal(period - 1)
    atr: Decimal | None = None
    run_trs: list[Decimal] = []

    for i, tr in enumerate(trs):
        if tr is None:
            atr = None
            run_trs.clear()
            continue
        if atr is None:
            run_trs.append(tr)
            if len(run_trs) == period:
                atr = sum(run_trs, Decimal("0")) / period_dec
                out[i] = atr
        else:
            atr = (atr * prev_factor + tr) / period_dec
            out[i] = atr
    return out


def evaluate_warmup(
    d1_bars: Sequence[Bar],
    m15_bars: Sequence[Bar],
    evaluation_start_utc: datetime,
) -> WarmupStatus:
    """Verify >= 100 complete D1, >= 200 complete M15, ATR seeds, and valid prior prevClose."""
    d1_prior = [b for b in d1_bars if b.complete and b.close_utc <= evaluation_start_utc]
    m15_prior = [b for b in m15_bars if b.complete and b.close_utc <= evaluation_start_utc]
    d1_atrs = compute_wilder_atr(d1_prior, period=14)
    m15_atrs = compute_wilder_atr(m15_prior, period=14)
    d1_seed = d1_atrs[-1] if d1_atrs else None
    m15_seed = m15_atrs[-1] if m15_atrs else None
    prev_close = d1_prior[-1].close_bid if d1_prior else None

    if (
        len(d1_prior) < WARMUP_MIN_D1
        or len(m15_prior) < WARMUP_MIN_M15
        or prev_close is None
        or d1_seed is None
        or m15_seed is None
    ):
        return WarmupStatus(
            status=EvaluabilityStatus.WARMUP_INSUFFICIENT,
            complete_d1_count=len(d1_prior),
            complete_m15_count=len(m15_prior),
            prev_close=prev_close,
            atr_d1_seed=d1_seed,
            atr_m15_seed=m15_seed,
            reason=(
                f"requires >={WARMUP_MIN_D1} D1 (got {len(d1_prior)}), "
                f">={WARMUP_MIN_M15} M15 (got {len(m15_prior)}), and valid prevClose"
            ),
        )
    return WarmupStatus(
        status=EvaluabilityStatus.EVALUABLE,
        complete_d1_count=len(d1_prior),
        complete_m15_count=len(m15_prior),
        prev_close=prev_close,
        atr_d1_seed=d1_seed,
        atr_m15_seed=m15_seed,
    )


def build_asian_range(
    day_utc: date,
    m5_bars: Sequence[Bar],
) -> tuple[Decimal | None, Decimal | None, bool, EvaluabilityStatus]:
    """Compute Bid Asian Range over complete M5 bars in [00:00:00 UTC, LO_utc)."""
    start_u = datetime(day_utc.year, day_utc.month, day_utc.day, 0, 0, 0, tzinfo=timezone.utc)
    lo_u = london_open_utc(day_utc)
    expected_count = int((lo_u - start_u).total_seconds() // 300)
    selected = [b for b in m5_bars if b.open_utc >= start_u and b.close_utc <= lo_u]
    if any((not b.complete or b.evaluability != EvaluabilityStatus.EVALUABLE) for b in selected):
        return None, None, False, EvaluabilityStatus.NOT_EVALUABLE
    if len(selected) != expected_count:
        return None, None, False, EvaluabilityStatus.ASIA_RANGE_INCOMPLETE
    return max(b.high_bid for b in selected), min(b.low_bid for b in selected), True, EvaluabilityStatus.EVALUABLE


def build_market_snapshot(
    decision_utc: datetime,
    scenario_id: str,
    *,
    d1_bars: Sequence[Bar],
    m15_bars: Sequence[Bar],
    m5_bars: Sequence[Bar],
    known_calendar: Sequence[CalendarEvent] = (),
    active_h1_position: bool = False,
    active_h2_position: bool = False,
    not_evaluable_dates: frozenset[str] = frozenset(),
) -> MarketSnapshot:
    """Build a look-ahead-free MarketSnapshot using strictly bars with close_utc <= decision_utc."""
    if decision_utc.tzinfo is None:
        raise ValueError("decision_utc must be timezone-aware")
    day_utc = decision_utc.astimezone(timezone.utc).date()

    closed_d1 = [b for b in d1_bars if b.close_utc <= decision_utc]
    d1_atrs = compute_wilder_atr(closed_d1, period=14)
    latest_d1 = closed_d1[-1] if closed_d1 else None
    latest_d1_atr = d1_atrs[-1] if d1_atrs else None
    d1_ok = latest_d1 is not None and latest_d1.complete and latest_d1_atr is not None

    closed_m15 = [b for b in m15_bars if b.close_utc <= decision_utc]
    m15_atrs = compute_wilder_atr(closed_m15, period=14)
    latest_m15 = closed_m15[-1] if closed_m15 else None
    latest_m15_atr = m15_atrs[-1] if m15_atrs else None

    closed_m5 = [b for b in m5_bars if b.close_utc <= decision_utc]
    lo_u = london_open_utc(day_utc)
    asia_high: Decimal | None = None
    asia_low: Decimal | None = None
    asia_complete = False
    asia_status = EvaluabilityStatus.EVALUABLE
    if decision_utc >= lo_u:
        asia_high, asia_low, asia_complete, asia_status = build_asian_range(day_utc, closed_m5)

    day_str = day_utc.isoformat()
    if day_str in not_evaluable_dates:
        evaluability = EvaluabilityStatus.NOT_EVALUABLE
    elif decision_utc >= lo_u and asia_status == EvaluabilityStatus.NOT_EVALUABLE:
        evaluability = EvaluabilityStatus.NOT_EVALUABLE
    else:
        evaluability = EvaluabilityStatus.EVALUABLE

    return MarketSnapshot(
        decision_utc=decision_utc,
        scenario_id=scenario_id,
        asia_high=asia_high,
        asia_low=asia_low,
        asia_complete=asia_complete,
        atr_d1_prev=latest_d1_atr if d1_ok else None,
        pdh=latest_d1.high_bid if d1_ok and latest_d1 is not None else None,
        pdl=latest_d1.low_bid if d1_ok and latest_d1 is not None else None,
        prev_close=latest_d1.close_bid if d1_ok and latest_d1 is not None else None,
        d1_complete=d1_ok,
        closed_m15_bar=latest_m15,
        atr_m15_current=latest_m15_atr,
        known_calendar=tuple(known_calendar),
        active_h1_position=active_h1_position,
        active_h2_position=active_h2_position,
        evaluability=evaluability,
    )
