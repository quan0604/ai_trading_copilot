from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from src.exploratory.histdata.contracts import (
    TZ_SCENARIO_PROVIDER_EST,
    Bar,
    DataGapClass,
    EvaluabilityStatus,
    Quote,
)
from src.exploratory.histdata.market import (
    EventClock,
    build_asian_range,
    build_bid_bars,
    build_market_snapshot,
    compute_wilder_atr,
    evaluate_warmup,
    london_open_utc,
    ny_trading_day_bounds,
    trading_date_for_utc,
)
from src.exploratory.histdata.normalization import GapRecord


def _quote(ts_utc: datetime, seq: int, bid: str, ask: str, *, ambiguous: bool = False) -> Quote:
    return Quote(
        source_timestamp_text=ts_utc.strftime("%Y%m%d %H%M%S000"),
        source_row_seq=seq,
        bid=Decimal(bid),
        ask=Decimal(ask),
        source_volume_raw=Decimal("0"),
        normalized_volume=None,
        timestamp_utc=ts_utc,
        scenario_id=TZ_SCENARIO_PROVIDER_EST,
        utc_offset_seconds=-18000,
        fold=0,
        ambiguous=ambiguous,
        nonexistent=False,
        tzdb_version="2025.3",
        conversion_config_hash="cfg",
    )


def test_london_open_ny_close_and_sunday_merge_r1_t01_t02_t17() -> None:
    assert london_open_utc(date(2024, 3, 30)) == datetime(2024, 3, 30, 8, 0, tzinfo=timezone.utc)
    assert london_open_utc(date(2024, 3, 31)) == datetime(2024, 3, 31, 7, 0, tzinfo=timezone.utc)
    # Between US DST (2024-03-10) and UK DST (2024-03-31): London is 08:00Z, NY close 17:00 EDT is 21:00Z
    assert london_open_utc(date(2024, 3, 15)) == datetime(2024, 3, 15, 8, 0, tzinfo=timezone.utc)
    _, ny_close = ny_trading_day_bounds(date(2024, 3, 15))
    assert ny_close == datetime(2024, 3, 15, 21, 0, tzinfo=timezone.utc)

    # Sunday open 2024-01-07 23:00Z (18:00 EST) merges into Monday 2024-01-08 trading day
    assert trading_date_for_utc(datetime(2024, 1, 7, 23, 0, tzinfo=timezone.utc)) == date(2024, 1, 8)


def test_bid_only_ohlc_and_closed_bar_lookahead_guard_r1_t04() -> None:
    t0 = datetime(2024, 1, 10, 10, 0, tzinfo=timezone.utc)
    quotes = [
        _quote(t0 + timedelta(minutes=1), 1, "2050.00", "2055.00"),
        _quote(t0 + timedelta(minutes=5), 2, "2052.00", "2099.00"),  # huge ask spike must NOT enter Bid OHLC
        _quote(t0 + timedelta(minutes=10), 3, "2049.50", "2050.00"),
        _quote(t0 + timedelta(minutes=14), 4, "2051.00", "2051.40"),
        _quote(t0 + timedelta(minutes=16), 5, "2060.00", "2060.40"),
    ]
    bars = build_bid_bars(quotes, "M15")
    assert len(bars) == 2
    b0 = bars[0]
    assert (b0.open_bid, b0.high_bid, b0.low_bid, b0.close_bid) == (
        Decimal("2050.00"),
        Decimal("2052.00"),
        Decimal("2049.50"),
        Decimal("2051.00"),
    )
    snap_mid = build_market_snapshot(
        decision_utc=t0 + timedelta(minutes=10),
        scenario_id=TZ_SCENARIO_PROVIDER_EST,
        d1_bars=(),
        m15_bars=bars,
        m5_bars=(),
    )
    assert snap_mid.closed_m15_bar is None  # bar 10:00..10:15 not closed at 10:10!

    snap_close = build_market_snapshot(
        decision_utc=t0 + timedelta(minutes=15),
        scenario_id=TZ_SCENARIO_PROVIDER_EST,
        d1_bars=(),
        m15_bars=bars,
        m5_bars=(),
    )
    assert snap_close.closed_m15_bar == b0


def test_wilder_atr_and_warmup_thresholds_r1_t15() -> None:
    d1_bars = []
    start = datetime(2023, 7, 1, 21, 0, tzinfo=timezone.utc)
    for i in range(15):
        hi = Decimal("2010") if i < 14 else Decimal("2024")
        cl = Decimal("2010") if i < 14 else Decimal("2024")
        d1_bars.append(
            Bar("D1", start + timedelta(days=i), start + timedelta(days=i + 1),
                Decimal("2000"), hi, Decimal("2000"), cl, True, EvaluabilityStatus.EVALUABLE, 10)
        )
    atrs = compute_wilder_atr(d1_bars, period=14)
    assert atrs[12] is None
    assert atrs[13] == Decimal("10")
    assert atrs[14] == Decimal("11")

    w_bad = evaluate_warmup(d1_bars, [], datetime(2024, 1, 1, 0, 0, tzinfo=timezone.utc))
    assert w_bad.status == EvaluabilityStatus.WARMUP_INSUFFICIENT


def test_asian_range_completeness_and_gap_exclusion_r1_t05() -> None:
    day = date(2024, 1, 10)  # winter -> LO 08:00Z -> 96 M5 bars expected
    lo = london_open_utc(day)
    quotes = []
    seq = 1
    for i in range(96):
        ts = datetime(2024, 1, 10, 0, 0, tzinfo=timezone.utc) + timedelta(minutes=5 * i + 1)
        quotes.append(_quote(ts, seq, "2050.00", "2050.40"))
        seq += 1
    m5_full = build_bid_bars(quotes, "M5")
    ah, al, complete, status = build_asian_range(day, m5_full)
    assert complete is True and status == EvaluabilityStatus.EVALUABLE
    assert ah == Decimal("2050.00") and al == Decimal("2050.00")

    # Drop one bar -> ASIA_RANGE_INCOMPLETE
    ah2, al2, complete2, status2 = build_asian_range(day, m5_full[:-1])
    assert complete2 is False and status2 == EvaluabilityStatus.ASIA_RANGE_INCOMPLETE
    assert ah2 is None and al2 is None

    # Gap intersecting a bar -> bar incomplete / NOT_EVALUABLE
    gap = GapRecord(
        DataGapClass.UNCLASSIFIED_GAP,
        datetime(2024, 1, 10, 2, 0, tzinfo=timezone.utc),
        datetime(2024, 1, 10, 2, 10, tzinfo=timezone.utc),
        600,
        "2024-01",
        "gap",
    )
    m5_gapped = build_bid_bars(quotes, "M5", gaps=(gap,))
    _, _, complete3, status3 = build_asian_range(day, m5_gapped)
    assert complete3 is False and status3 == EvaluabilityStatus.NOT_EVALUABLE


def test_event_clock_enforces_deterministic_replay_order() -> None:
    t1 = datetime(2024, 1, 10, 8, 0, tzinfo=timezone.utc)
    t2 = datetime(2024, 1, 10, 8, 1, tzinfo=timezone.utc)
    clock = EventClock([_quote(t2, 2, "2050", "2051"), _quote(t1, 1, "2049", "2050")])
    with pytest.raises(ValueError, match="order"):
        list(clock)
