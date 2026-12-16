from __future__ import annotations

import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from src.exploratory.histdata.contracts import (
    CALENDAR_NON_PIT_FLAG,
    DATASET_ID,
    EXPLORATORY_DISCLAIMER,
    LONDON_TZ_NAME,
    NEW_YORK_TZ_NAME,
    NO_TICK_GRID_FLAG,
    TRACK_BASE_NO_NEWS,
    TRACK_CAL_RETRO,
    TZ_SCENARIO_NEW_YORK,
    TZ_SCENARIO_PROVIDER_EST,
    WARMUP_MIN_D1,
    WARMUP_MIN_M15,
    Bar,
    CalendarEvent,
    DataGapClass,
    Direction,
    EvaluabilityStatus,
    ExecutionEvent,
    ExitReason,
    ExperimentManifest,
    MarketSnapshot,
    Metrics,
    MetricsReport,
    OrderIntent,
    OrderType,
    PositionRecord,
    Quote,
    SourceRef,
    StrategyDecision,
    canonical_json_bytes,
    canonical_sha256,
    parse_decimal,
)


def test_constants_and_pinned_timezones() -> None:
    assert DATASET_ID == "HISTDATA-XAUUSD-ASCII-TICK-V1"
    assert EXPLORATORY_DISCLAIMER == "EXPLORATORY_ONLY"
    assert NO_TICK_GRID_FLAG == "NO_TICK_GRID_APPROXIMATION"
    assert CALENDAR_NON_PIT_FLAG == "RETROSPECTIVE_NON_PIT"
    assert TZ_SCENARIO_PROVIDER_EST == "TZ-PROVIDER-EST"
    assert TZ_SCENARIO_NEW_YORK == "TZ-NEW-YORK"
    assert LONDON_TZ_NAME == "Europe/London"
    assert NEW_YORK_TZ_NAME == "America/New_York"
    assert TRACK_BASE_NO_NEWS == "BASE-NO-NEWS"
    assert TRACK_CAL_RETRO == "CAL-RETRO"
    assert WARMUP_MIN_D1 == 100
    assert WARMUP_MIN_M15 == 200
    assert Metrics is MetricsReport


def test_parse_decimal_rejects_float_and_non_finite() -> None:
    assert parse_decimal("2650.123456", "bid") == Decimal("2650.123456")
    assert parse_decimal(10, "count") == Decimal("10")
    with pytest.raises(ValueError):
        parse_decimal(1.25, "bid")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        parse_decimal("NaN", "bid")
    with pytest.raises(ValueError):
        parse_decimal("Infinity", "bid")


def test_canonical_serialization_and_sha256_are_deterministic() -> None:
    a = {"b": Decimal("2650.500"), "a": Decimal("100.00"), "ts": datetime(2024, 1, 1, 8, 0, tzinfo=timezone.utc)}
    b = {"ts": datetime(2024, 1, 1, 8, 0, tzinfo=timezone.utc), "a": Decimal("100"), "b": Decimal("2650.5")}
    assert canonical_json_bytes(a) == canonical_json_bytes(b)
    assert canonical_sha256(a) == canonical_sha256(b)


def test_contract_dataclasses_instantiate_and_hash() -> None:
    src = SourceRef(
        dataset_id=DATASET_ID,
        source_month="2024-01",
        source_member="DAT_ASCII_XAUUSD_T_202401.csv",
        source_timestamp_text="20240101 030000000",
        source_row_seq=1,
        archive_sha256="a" * 64,
    )
    q = Quote(
        source_timestamp_text="20240101 030000000",
        source_row_seq=1,
        bid=Decimal("2060.10"),
        ask=Decimal("2060.50"),
        source_volume_raw=Decimal("0"),
        normalized_volume=None,
        timestamp_utc=datetime(2024, 1, 1, 8, 0, tzinfo=timezone.utc),
        scenario_id=TZ_SCENARIO_PROVIDER_EST,
        utc_offset_seconds=-18000,
        fold=0,
        ambiguous=False,
        nonexistent=False,
        tzdb_version="2025.3",
        conversion_config_hash="b" * 64,
        source_ref=src,
    )
    bar = Bar(
        timeframe="M15",
        open_utc=datetime(2024, 1, 1, 8, 0, tzinfo=timezone.utc),
        close_utc=datetime(2024, 1, 1, 8, 15, tzinfo=timezone.utc),
        open_bid=Decimal("2060.10"),
        high_bid=Decimal("2061.00"),
        low_bid=Decimal("2059.50"),
        close_bid=Decimal("2060.80"),
        complete=True,
        evaluability=EvaluabilityStatus.EVALUABLE,
        tick_count=12,
    )
    evt = CalendarEvent(
        event_id="ev-1",
        currency="USD",
        impact="HIGH",
        scheduled_utc=datetime(2024, 1, 1, 13, 30, tzinfo=timezone.utc),
        title="NFP",
        source_id="retro-src",
        non_pit_flag=CALENDAR_NON_PIT_FLAG,
    )
    snap = MarketSnapshot(
        decision_utc=datetime(2024, 1, 1, 8, 15, tzinfo=timezone.utc),
        scenario_id=TZ_SCENARIO_PROVIDER_EST,
        asia_high=Decimal("2065.00"),
        asia_low=Decimal("2055.00"),
        asia_complete=True,
        atr_d1_prev=Decimal("15.00"),
        pdh=Decimal("2070.00"),
        pdl=Decimal("2050.00"),
        prev_close=Decimal("2062.00"),
        d1_complete=True,
        closed_m15_bar=bar,
        atr_m15_current=Decimal("2.50"),
        known_calendar=(evt,),
        active_h1_position=False,
        active_h2_position=False,
        evaluability=EvaluabilityStatus.EVALUABLE,
    )
    intent = OrderIntent(
        hypothesis_id="H1",
        config_id="H1-G08",
        signal_identity="H1:2024-01-01:LONG",
        signal_utc=datetime(2024, 1, 1, 8, 0, tzinfo=timezone.utc),
        direction=Direction.LONG,
        order_type=OrderType.BUY_STOP,
        planned_entry=Decimal("2065.50"),
        initial_sl=Decimal("2060.00"),
        initial_tp=Decimal("2076.50"),
        planned_r_distance=Decimal("5.50"),
        expiry_utc=datetime(2024, 1, 1, 11, 0, tzinfo=timezone.utc),
        oco_group="H1:2024-01-01",
        level_identity="ASIA_HIGH",
        no_tick_grid_flag=NO_TICK_GRID_FLAG,
    )
    dec = StrategyDecision(
        hypothesis_id="H1",
        config_id="H1-G08",
        decision_utc=snap.decision_utc,
        action="PLACE_OCO",
        intents=(intent,),
        skip_reasons=(),
        evaluability=EvaluabilityStatus.EVALUABLE,
    )
    ex_evt = ExecutionEvent(
        event_utc=datetime(2024, 1, 1, 8, 20, tzinfo=timezone.utc),
        source_row_seq=2,
        event_type="ENTRY_FILL",
        signal_identity=intent.signal_identity,
        direction=Direction.LONG,
        quote_side="ASK",
        planned_price=Decimal("2065.50"),
        actual_price=Decimal("2065.50"),
        gap_slippage_distance=Decimal("0"),
        status=EvaluabilityStatus.EVALUABLE,
    )
    pos = PositionRecord(
        run_id="run-1",
        tier_id="T1",
        hypothesis_id="H1",
        config_id="H1-G08",
        scenario_id=TZ_SCENARIO_PROVIDER_EST,
        calendar_track=TRACK_BASE_NO_NEWS,
        cost_case_id="OBSERVED-SPREAD",
        signal_identity=intent.signal_identity,
        signal_utc=intent.signal_utc,
        entry_utc=ex_evt.event_utc,
        exit_utc=datetime(2024, 1, 1, 10, 0, tzinfo=timezone.utc),
        direction=Direction.LONG,
        planned_entry=Decimal("2065.50"),
        actual_entry=Decimal("2065.50"),
        initial_sl=Decimal("2060.00"),
        initial_tp=Decimal("2076.50"),
        actual_exit=Decimal("2076.50"),
        exit_reason=ExitReason.TP,
        planned_r_distance=Decimal("5.50"),
        actual_sl_distance=Decimal("5.50"),
        entry_gap_distance=Decimal("0"),
        gross_distance=Decimal("11.00"),
        slippage_distance=Decimal("0"),
        commission_distance=Decimal("0"),
        net_distance=Decimal("11.00"),
        net_r=Decimal("2.0"),
        mfe_r=Decimal("2.0"),
        mae_r=Decimal("0"),
        holding_seconds=6000,
        overnight=False,
        status=EvaluabilityStatus.EVALUABLE,
        flags=(NO_TICK_GRID_FLAG,),
    )
    m = MetricsReport(
        run_id="run-1",
        scope_label="2024",
        trade_count=1,
        win_count=1,
        loss_count=0,
        flat_count=0,
        winrate=Decimal("1"),
        wilson_low=Decimal("0.206549"),
        wilson_high=Decimal("1"),
        expectancy_mean_r=Decimal("2"),
        expectancy_median_r=Decimal("2"),
        profit_factor="Infinity",
        avg_win_r=Decimal("2"),
        avg_loss_r=None,
        realized_payoff_ratio=None,
        cumulative_r=Decimal("2"),
        max_drawdown_r=Decimal("0"),
        max_win_streak=1,
        max_loss_streak=0,
        exposure_ratio=Decimal("0.1"),
        trades_per_month=Decimal("1"),
        ambiguous_count=0,
        incomplete_count=0,
        excluded_days=0,
        total_gross_distance=Decimal("11.00"),
        total_slippage_distance=Decimal("0"),
        total_commission_distance=Decimal("0"),
        total_net_distance=Decimal("11.00"),
    )
    manifest = ExperimentManifest(
        run_id="run-1",
        tier_id="T1",
        hypothesis_id="H1",
        config_id="H1-G08",
        scenario_id=TZ_SCENARIO_PROVIDER_EST,
        calendar_track=TRACK_BASE_NO_NEWS,
        cost_case_id="OBSERVED-SPREAD",
        data_mode="SYNTHETIC",
        disclaimer=EXPLORATORY_DISCLAIMER,
        protocol_sha256="c" * 64,
        config_sha256="d" * 64,
        input_sha256="e" * 64,
        tzdb_version="2025.3",
        git_commit="f" * 40,
        qa_status="SYNTHETIC_PRE_QA",
        run_fingerprint=canonical_sha256({"run_id": "run-1"}),
    )
    assert DataGapClass.ARCHIVE_MISSING.value == "ARCHIVE_MISSING"
    assert len(canonical_sha256(manifest)) == 64
    assert q.bid < q.ask
    assert dec.intents[0] == intent
    assert pos.net_r == Decimal("2.0")
    assert m.profit_factor == "Infinity"


def test_locked_grid_and_matrix_configs_match_preregistration() -> None:
    scenarios = json.loads(Path("configs/exploratory/scenarios.json").read_text(encoding="utf-8"))
    h1 = json.loads(Path("configs/exploratory/h1_grid.json").read_text(encoding="utf-8"))
    h2 = json.loads(Path("configs/exploratory/h2_grid.json").read_text(encoding="utf-8"))
    mat = json.loads(Path("configs/exploratory/tier_cost_matrix.json").read_text(encoding="utf-8"))

    assert [s["scenario_id"] for s in scenarios["timezone_scenarios"]] == [
        "TZ-PROVIDER-EST",
        "TZ-NEW-YORK",
    ]
    assert scenarios["acquisition_months"]["start"] == "2023-07"
    assert scenarios["acquisition_months"]["end"] == "2025-12"
    assert scenarios["acquisition_months"]["count"] == 30

    assert len(h1["cells"]) == 18
    assert h1["baseline_id"] == "H1-G08"
    assert h1["orthogonal_neighbors"] == ["H1-G02", "H1-G14", "H1-G11", "H1-G07", "H1-G09"]
    assert h1["cells"][7] == {"config_id": "H1-G08", "tp_r": "2.0", "sl_mode": "midpoint", "window_hours": 3}

    assert len(h2["cells"]) == 18
    assert h2["baseline_id"] == "H2-G09"
    assert h2["orthogonal_neighbors"] == ["H2-G03", "H2-G15", "H2-G07", "H2-G11", "H2-G10"]
    assert h2["cells"][8] == {
        "config_id": "H2-G09",
        "tp_r": "2.0",
        "delta_atr": "0.10",
        "level_set": "PDH/PDL",
        "sl_buffer_atr": "0.10",
    }

    assert list(mat["tiers"].keys()) == ["T0", "T1", "T2", "T3", "T4"]
    assert len(mat["cost_cases"]) == 8
    assert Path("docs/research/R1_PROGRAM_STATUS.md").is_file()
