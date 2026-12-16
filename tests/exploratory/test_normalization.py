from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

import pytest

from src.exploratory.histdata.adapter import HistDataError, Tick
from src.exploratory.histdata.contracts import (
    TZ_SCENARIO_NEW_YORK,
    TZ_SCENARIO_PROVIDER_EST,
    DataGapClass,
    EvaluabilityStatus,
)
from src.exploratory.histdata.normalization import (
    build_prior_month_spread_table,
    compute_exact_median_spread,
    map_quote_to_scenario,
    normalize_ticks,
)


def test_tz_provider_est_and_tz_new_york_dst_fold_and_nonexistent() -> None:
    # Fall back 2024-11-03 01:30:00 (ambiguous in America/New_York: EDT -04:00 or EST -05:00)
    t_amb = Tick("20241103 013000100", 1, Decimal("2700.10"), Decimal("2700.50"), Decimal("0"), "m.csv")
    q_est = map_quote_to_scenario(t_amb, TZ_SCENARIO_PROVIDER_EST, tzdb_version="2025.3", conversion_config_hash="cfg1")
    q_ny = map_quote_to_scenario(t_amb, TZ_SCENARIO_NEW_YORK, tzdb_version="2025.3", conversion_config_hash="cfg1")

    assert q_est.timestamp_utc == datetime(2024, 11, 3, 6, 30, 0, 100000, tzinfo=timezone.utc)
    assert q_est.utc_offset_seconds == -18000
    assert q_est.ambiguous is False
    assert q_est.nonexistent is False
    assert q_est.normalized_volume is None

    assert q_ny.ambiguous is True
    assert q_ny.nonexistent is False
    assert q_ny.fold == 0
    assert q_ny.utc_offset_seconds == -14400
    assert q_ny.timestamp_utc == datetime(2024, 11, 3, 5, 30, 0, 100000, tzinfo=timezone.utc)

    # Spring forward 2024-03-10 02:30:00 (nonexistent in America/New_York; pre-transition offset is -05:00)
    t_non = Tick("20240310 023000000", 2, Decimal("2150.00"), Decimal("2150.40"), Decimal("5"), "m.csv")
    q_non = map_quote_to_scenario(t_non, TZ_SCENARIO_NEW_YORK, tzdb_version="2025.3", conversion_config_hash="cfg1")
    assert q_non.nonexistent is True
    assert q_non.ambiguous is False
    assert q_non.utc_offset_seconds == -18000
    assert q_non.timestamp_utc == datetime(2024, 3, 10, 7, 30, 0, tzinfo=timezone.utc)
    assert q_non.normalized_volume == Decimal("5")

    with pytest.raises(HistDataError):
        map_quote_to_scenario(t_amb, "TZ-EDT", tzdb_version="2025.3", conversion_config_hash="cfg1")


def test_normalize_ticks_preserves_order_flags_not_evaluable_and_gaps() -> None:
    # 01:59 EST -> 05:59 UTC (EDT -04:00 vs EST -05:00 across DST fall-back creates UTC backward jump in TZ-NEW-YORK)
    ticks = [
        Tick("20241103 005000000", 1, Decimal("2700.00"), Decimal("2700.40"), Decimal("0"), "m.csv"),
        Tick("20241103 013000000", 2, Decimal("2700.10"), Decimal("2700.50"), Decimal("0"), "m.csv"),
        Tick("20241103 013000000", 3, Decimal("2700.15"), Decimal("2700.55"), Decimal("0"), "m.csv"),  # collision
        Tick("20241103 050000000", 4, Decimal("2701.00"), Decimal("2701.40"), Decimal("0"), "m.csv"),
    ]
    res = normalize_ticks(
        ticks,
        scenario_id=TZ_SCENARIO_NEW_YORK,
        source_month="2024-11",
        unclassified_gap_threshold_seconds=3600,
    )
    assert [q.source_row_seq for q in res.quotes] == [1, 2, 3, 4]
    assert res.utc_collision_count == 1
    assert res.flagged_dst_count == 2
    assert "2024-11-03" in res.not_evaluable_dates
    assert res.day_evaluability["2024-11-03"] == EvaluabilityStatus.NOT_EVALUABLE
    assert any(g.gap_class == DataGapClass.UNCLASSIFIED_GAP for g in res.gaps)
    assert res.month_median_spread == Decimal("0.40")


def test_exact_median_spread_and_prior_month_lookup() -> None:
    assert compute_exact_median_spread([Decimal("0.30"), Decimal("0.10"), Decimal("0.20")]) == Decimal("0.20")
    assert compute_exact_median_spread([Decimal("0.10"), Decimal("0.20"), Decimal("0.30"), Decimal("0.50")]) == Decimal("0.25")
    table = build_prior_month_spread_table(
        {"2023-12": Decimal("0.32"), "2024-01": Decimal("0.35"), "2024-03": Decimal("0.40")},
        target_months=("2024-01", "2024-02", "2024-03"),
    )
    assert table["2024-01"] == Decimal("0.32")
    assert table["2024-02"] == Decimal("0.35")
    assert table["2024-03"] is None  # 2024-02 missing -> COST_INPUT_MISSING downstream
