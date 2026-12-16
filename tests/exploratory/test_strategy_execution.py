from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from src.exploratory.histdata.contracts import (
    NO_TICK_GRID_FLAG,
    TRACK_BASE_NO_NEWS,
    TRACK_CAL_RETRO,
    TZ_SCENARIO_PROVIDER_EST,
    Bar,
    CalendarEvent,
    Direction,
    EvaluabilityStatus,
    ExitReason,
    MarketSnapshot,
    Quote,
)
from src.exploratory.histdata.execution import simulate_h1_day, simulate_h2_day
from src.exploratory.histdata.strategies import (
    H1Config,
    H1State,
    H2Config,
    H2State,
    evaluate_h1,
    evaluate_h2,
    load_h1_grid,
    load_h2_grid,
)


def _q(ts: datetime, seq: int, bid: str, ask: str) -> Quote:
    return Quote(
        source_timestamp_text=ts.strftime("%Y%m%d %H%M%S000"),
        source_row_seq=seq,
        bid=Decimal(bid),
        ask=Decimal(ask),
        source_volume_raw=Decimal("0"),
        normalized_volume=None,
        timestamp_utc=ts,
        scenario_id=TZ_SCENARIO_PROVIDER_EST,
        utc_offset_seconds=-18000,
        fold=0,
        ambiguous=False,
        nonexistent=False,
        tzdb_version="2025.3",
        conversion_config_hash="cfg",
    )


def test_grid_loaders_and_h1_atr_filter_and_opposite_edge_r1_t06_t07_t14() -> None:
    h1_grid = load_h1_grid(Path("configs/exploratory/h1_grid.json"))
    h2_grid = load_h2_grid(Path("configs/exploratory/h2_grid.json"))
    assert len(h1_grid) == 18 and len(h2_grid) == 18

    cfg_mid = next(c for c in h1_grid if c.config_id == "H1-G08")
    cfg_opp = next(c for c in h1_grid if c.config_id == "H1-G11")

    def make_snap(asia_hi: str, asia_lo: str, atr_d1: str) -> MarketSnapshot:
        return MarketSnapshot(
            decision_utc=datetime(2024, 1, 10, 8, 0, tzinfo=timezone.utc),
            scenario_id=TZ_SCENARIO_PROVIDER_EST,
            asia_high=Decimal(asia_hi),
            asia_low=Decimal(asia_lo),
            asia_complete=True,
            atr_d1_prev=Decimal(atr_d1),
            pdh=Decimal("2660"),
            pdl=Decimal("2630"),
            prev_close=Decimal("2645"),
            d1_complete=True,
            closed_m15_bar=None,
            atr_m15_current=None,
            known_calendar=(),
            active_h1_position=False,
            active_h2_position=False,
        )

    # Boundary 0.49 rejected, 0.50 and 2.00 accepted, 2.01 rejected (R1-T06)
    assert evaluate_h1(make_snap("2644.90", "2640.00", "10.00"), H1State(), cfg_mid).action == "SKIP"
    assert evaluate_h1(make_snap("2645.00", "2640.00", "10.00"), H1State(), cfg_mid).action == "PLACE_OCO"
    assert evaluate_h1(make_snap("2660.00", "2640.00", "10.00"), H1State(), cfg_mid).action == "PLACE_OCO"
    assert evaluate_h1(make_snap("2660.10", "2640.00", "10.00"), H1State(), cfg_mid).action == "SKIP"

    # R1-T07 & R1-T14 exact levels with NO_TICK_GRID_APPROXIMATION
    dec_mid = evaluate_h1(make_snap("2650.00", "2640.00", "10.00"), H1State(), cfg_mid)
    buy_mid = next(i for i in dec_mid.intents if i.direction == Direction.LONG)
    sell_mid = next(i for i in dec_mid.intents if i.direction == Direction.SHORT)
    assert buy_mid.planned_entry == Decimal("2650.50")
    assert sell_mid.planned_entry == Decimal("2639.50")
    assert buy_mid.initial_sl == Decimal("2645.00")
    assert buy_mid.initial_tp == Decimal("2661.50")
    assert buy_mid.no_tick_grid_flag == NO_TICK_GRID_FLAG

    dec_opp = evaluate_h1(make_snap("2650.00", "2640.00", "10.00"), H1State(), cfg_opp)
    buy_opp = next(i for i in dec_opp.intents if i.direction == Direction.LONG)
    assert buy_opp.initial_sl == Decimal("2640.00")
    assert buy_opp.planned_r_distance == Decimal("10.50")
    assert buy_opp.initial_tp == Decimal("2671.50")


def test_h1_execution_gap_at_lo_expiry_and_incomplete_position_r1_t08_t09_t30() -> None:
    cfg = H1Config("H1-G08", Decimal("2.0"), "midpoint", 3)
    lo = datetime(2024, 1, 10, 8, 0, tzinfo=timezone.utc)
    snap = MarketSnapshot(
        decision_utc=lo,
        scenario_id=TZ_SCENARIO_PROVIDER_EST,
        asia_high=Decimal("2650.00"),
        asia_low=Decimal("2640.00"),
        asia_complete=True,
        atr_d1_prev=Decimal("10.00"),
        pdh=Decimal("2660"),
        pdl=Decimal("2630"),
        prev_close=Decimal("2645"),
        d1_complete=True,
        closed_m15_bar=None,
        atr_m15_current=None,
        known_calendar=(),
        active_h1_position=False,
        active_h2_position=False,
    )
    dec = evaluate_h1(snap, H1State(), cfg)

    # Gap at LO (R1-T09): Ask opens 2651.20 > BuyStop 2650.50, later hits TP 2661.50 on Bid
    quotes_gap = [
        _q(lo, 1, "2650.80", "2651.20"),
        _q(lo + timedelta(minutes=30), 2, "2661.50", "2661.90"),
    ]
    pos_list, _ = simulate_h1_day(
        dec.intents, quotes_gap, run_id="r1", tier_id="T1", scenario_id=TZ_SCENARIO_PROVIDER_EST,
        calendar_track=TRACK_BASE_NO_NEWS, cost_case_id="OBSERVED-SPREAD",
    )
    assert len(pos_list) == 1
    p = pos_list[0]
    assert p.planned_entry == Decimal("2650.50")
    assert p.actual_entry == Decimal("2651.20")
    assert p.entry_gap_distance == Decimal("0.70")
    assert p.planned_r_distance == Decimal("5.50")
    assert p.exit_reason == ExitReason.TP
    assert p.net_distance == Decimal("10.30")

    # Expiry at LO + 3h (R1-T08): quote at 11:00:00Z must NOT trigger
    quotes_exp = [_q(lo + timedelta(hours=3), 1, "2655.00", "2655.40")]
    pos_exp, ev_exp = simulate_h1_day(
        dec.intents, quotes_exp, run_id="r1", tier_id="T1", scenario_id=TZ_SCENARIO_PROVIDER_EST,
        calendar_track=TRACK_BASE_NO_NEWS, cost_case_id="OBSERVED-SPREAD",
    )
    assert pos_exp == []
    assert any(e.event_type == "EXPIRED" for e in ev_exp)

    # Incomplete position when stream ends before 20:00Z (R1-T30)
    quotes_inc = [_q(lo + timedelta(minutes=10), 1, "2650.10", "2650.50")]
    pos_inc, _ = simulate_h1_day(
        dec.intents, quotes_inc, run_id="r1", tier_id="T1", scenario_id=TZ_SCENARIO_PROVIDER_EST,
        calendar_track=TRACK_BASE_NO_NEWS, cost_case_id="OBSERVED-SPREAD",
    )
    assert len(pos_inc) == 1
    assert pos_inc[0].exit_reason == ExitReason.UNCLOSED
    assert pos_inc[0].status == EvaluabilityStatus.INCOMPLETE_POSITION
    assert pos_inc[0].net_r is None


def test_h2_reclaim_multilevel_quota_and_gap_invalidation_r1_t10_t18_t20_t21_t22() -> None:
    cfg_base = H2Config("H2-G09", Decimal("2.0"), Decimal("0.10"), "PDH/PDL", Decimal("0.10"))
    cfg_asia = H2Config("H2-G10", Decimal("2.0"), Decimal("0.10"), "PDH/PDL + Asia", Decimal("0.10"))

    # Winter day: LO = 08:00Z. Bar 07:30..07:45Z (open < LO) must NOT use Asia levels (R1-T20)
    b_early = Bar(
        "M15",
        datetime(2024, 1, 10, 7, 30, tzinfo=timezone.utc),
        datetime(2024, 1, 10, 7, 45, tzinfo=timezone.utc),
        Decimal("2645"), Decimal("2649.50"), Decimal("2644"), Decimal("2647.50"), True, EvaluabilityStatus.EVALUABLE, 10,
    )
    snap_early = MarketSnapshot(
        decision_utc=b_early.close_utc, scenario_id=TZ_SCENARIO_PROVIDER_EST,
        asia_high=Decimal("2648.00"), asia_low=Decimal("2640.00"), asia_complete=True,
        atr_d1_prev=Decimal("10"), pdh=Decimal("2650.00"), pdl=Decimal("2630.00"), prev_close=Decimal("2640"),
        d1_complete=True, closed_m15_bar=b_early, atr_m15_current=Decimal("10.00"),
        known_calendar=(), active_h1_position=False, active_h2_position=False,
    )
    assert evaluate_h2(snap_early, H2State(), cfg_asia).action == "SKIP"

    # Multi-level sweep: High > PDH + 0.1*10 (2651.0) & Close < PDL (2629.5) -> Short PDH VALID (R1-T18 & R1-T21)
    b_multi = Bar(
        "M15",
        datetime(2024, 1, 10, 10, 0, tzinfo=timezone.utc),
        datetime(2024, 1, 10, 10, 15, tzinfo=timezone.utc),
        Decimal("2647"), Decimal("2651.10"), Decimal("2629.00"), Decimal("2629.50"), True, EvaluabilityStatus.EVALUABLE, 10,
    )
    # Only PDH swept (Low >= 2629.00 -> PDL - 1 = 2629.00, not strictly <)
    snap_multi = MarketSnapshot(
        decision_utc=b_multi.close_utc, scenario_id=TZ_SCENARIO_PROVIDER_EST,
        asia_high=Decimal("2648.00"), asia_low=Decimal("2640.00"), asia_complete=True,
        atr_d1_prev=Decimal("10"), pdh=Decimal("2650.00"), pdl=Decimal("2630.00"), prev_close=Decimal("2640"),
        d1_complete=True, closed_m15_bar=b_multi, atr_m15_current=Decimal("10.00"),
        known_calendar=(), active_h1_position=False, active_h2_position=False,
    )
    st = H2State()
    dec_ok = evaluate_h2(snap_multi, st, cfg_asia)
    assert dec_ok.action == "ENTER_MARKET"
    assert dec_ok.intents[0].level_identity == "PDH"
    assert dec_ok.intents[0].initial_sl == Decimal("2652.10")  # 2651.10 + 0.10*10

    # If PDH quota consumed, must NOT fall back to inner ASIA_HIGH (R1-T21)
    st_used = H2State(used_levels_by_day={date(2024, 1, 10): {"PDH"}})
    assert evaluate_h2(snap_multi, st_used, cfg_asia).action == "SKIP"

    # Opposite sweeps on same bar -> SKIP (R1-T22)
    b_both = Bar(
        "M15",
        datetime(2024, 1, 10, 10, 0, tzinfo=timezone.utc),
        datetime(2024, 1, 10, 10, 15, tzinfo=timezone.utc),
        Decimal("2640"), Decimal("2651.50"), Decimal("2628.50"), Decimal("2640.00"), True, EvaluabilityStatus.EVALUABLE, 10,
    )
    snap_both = MarketSnapshot(
        decision_utc=b_both.close_utc, scenario_id=TZ_SCENARIO_PROVIDER_EST,
        asia_high=None, asia_low=None, asia_complete=False,
        atr_d1_prev=Decimal("10"), pdh=Decimal("2650.00"), pdl=Decimal("2630.00"), prev_close=Decimal("2640"),
        d1_complete=True, closed_m15_bar=b_both, atr_m15_current=Decimal("10.00"),
        known_calendar=(), active_h1_position=False, active_h2_position=False,
    )
    assert evaluate_h2(snap_both, H2State(), cfg_base).action == "SKIP"

    # H2 ENTRY_INVALIDATED_BY_GAP when Ask already >= SL for Short (R1-T10 case 4)
    quotes_bad_gap = [_q(b_multi.close_utc, 1, "2651.80", "2652.20")]
    pos_bad, ev_bad, consumed = simulate_h2_day(
        dec_ok.intents[0], quotes_bad_gap, run_id="r1", tier_id="T1", scenario_id=TZ_SCENARIO_PROVIDER_EST,
        calendar_track=TRACK_BASE_NO_NEWS, cost_case_id="OBSERVED-SPREAD",
    )
    assert pos_bad == []
    assert consumed is False
    assert any(e.status == EvaluabilityStatus.ENTRY_INVALIDATED_BY_GAP for e in ev_bad)
