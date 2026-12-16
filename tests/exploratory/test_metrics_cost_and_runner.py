from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from src.exploratory.histdata.calendars import build_calendar_manifest, load_retro_calendar
from src.exploratory.histdata.contracts import (
    CALENDAR_NON_PIT_FLAG,
    NO_TICK_GRID_FLAG,
    TRACK_BASE_NO_NEWS,
    TZ_SCENARIO_PROVIDER_EST,
    Direction,
    EvaluabilityStatus,
    ExitReason,
    PositionRecord,
    Quote,
)
from src.exploratory.histdata.metrics import (
    apply_fixed_bid_spread_stress,
    best_month_exclusion_expectancy,
    compute_cohort_metrics,
    compute_metrics,
    compute_quote_spread_quantiles,
    resolve_cost_inputs,
)
from src.exploratory.histdata.runner import (
    ExecutionBlockedError,
    build_locked_tier_plan,
    verify_qa_signoff,
)


def _pos(sig_dt: datetime, net_r: str, net_dist: str, *, reason: ExitReason = ExitReason.TP) -> PositionRecord:
    return PositionRecord(
        run_id="r1",
        tier_id="T1",
        hypothesis_id="H1",
        config_id="H1-G08",
        scenario_id=TZ_SCENARIO_PROVIDER_EST,
        calendar_track=TRACK_BASE_NO_NEWS,
        cost_case_id="OBSERVED-SPREAD",
        signal_identity=f"sig:{sig_dt.isoformat()}",
        signal_utc=sig_dt,
        entry_utc=sig_dt,
        exit_utc=sig_dt + timedelta(hours=1),
        direction=Direction.LONG,
        planned_entry=Decimal("2000"),
        actual_entry=Decimal("2000"),
        initial_sl=Decimal("1990"),
        initial_tp=Decimal("2020"),
        actual_exit=Decimal("2020"),
        exit_reason=reason,
        planned_r_distance=Decimal("10"),
        actual_sl_distance=Decimal("10"),
        entry_gap_distance=Decimal("0"),
        gross_distance=Decimal(net_dist),
        slippage_distance=Decimal("0"),
        commission_distance=Decimal("0"),
        net_distance=Decimal(net_dist),
        net_r=Decimal(net_r),
        mfe_r=Decimal("2"),
        mae_r=Decimal("0"),
        holding_seconds=3600,
        overnight=False,
        status=EvaluabilityStatus.EVALUABLE,
        flags=(NO_TICK_GRID_FLAG,),
    )


def test_fixed_bid_spread_stress_and_cost_lookup_missing_prior_month() -> None:
    q = Quote(
        "20240101 100000000", 1, Decimal("2000.00"), Decimal("2000.40"), Decimal("0"), None,
        datetime(2024, 1, 1, 15, 0, tzinfo=timezone.utc), TZ_SCENARIO_PROVIDER_EST, -18000, 0, False, False, "2025.3", "h",
    )
    q15 = apply_fixed_bid_spread_stress(q, Decimal("1.5"))
    q20 = apply_fixed_bid_spread_stress(q, Decimal("2.0"))
    assert q15.bid == Decimal("2000.00") and q15.ask == Decimal("2000.60")
    assert q20.bid == Decimal("2000.00") and q20.ask == Decimal("2000.80")

    quantiles = compute_quote_spread_quantiles([q, q15, q20])
    assert quantiles["p50"] == Decimal("0.60")
    assert quantiles["max"] == Decimal("0.80")

    # Severe corner uses m-1 median spread; missing m-1 returns COST_INPUT_MISSING
    case = {"cost_case_id": "SEVERE-CORNER", "spread_mult": "2.0", "slippage_mult": "0.50", "commission_mult": "1.00"}
    sm, slip, comm, status_ok = resolve_cost_inputs("2024-01", case, {"2023-12": Decimal("0.40")})
    assert status_ok == EvaluabilityStatus.EVALUABLE
    assert sm == Decimal("2.0") and slip == Decimal("0.20") and comm == Decimal("0.40")

    _, _, _, status_miss = resolve_cost_inputs("2024-01", case, {"2024-01": Decimal("0.40")})
    assert status_miss == EvaluabilityStatus.COST_INPUT_MISSING


def test_metrics_wilson_pf_dd_streaks_cohorts_and_best_month_tiebreak_r1_t32_t33() -> None:
    # (+2R, -1R, 0R) -> E=+1/3R, Winrate=1/3, PF=2.0
    p1 = _pos(datetime(2024, 3, 5, 8, 0, tzinfo=timezone.utc), "2", "20")
    p2 = _pos(datetime(2024, 3, 6, 8, 0, tzinfo=timezone.utc), "-1", "-10", reason=ExitReason.SL)
    p3 = _pos(datetime(2024, 8, 5, 8, 0, tzinfo=timezone.utc), "0", "0", reason=ExitReason.TIME_EXIT)
    m = compute_metrics([p1, p2, p3], run_id="r1", scope_label="all", total_observed_seconds=36000)
    assert m.trade_count == 3
    assert m.win_count == 1 and m.loss_count == 1 and m.flat_count == 1
    assert m.expectancy_mean_r == Decimal("1") / Decimal("3")
    assert m.profit_factor == "2"
    assert m.max_drawdown_r == Decimal("1")
    assert m.wilson_low is not None and m.wilson_high is not None
    assert Decimal("0.06") < m.wilson_low < Decimal("0.07")

    # Best month tie-break: 2024-03 sum_r=+3.2 (dist=32), 2024-08 sum_r=+3.2 (dist=40) -> removes 2024-08 (R1-T32)
    t_mar = _pos(datetime(2024, 3, 10, 8, 0, tzinfo=timezone.utc), "3.2", "32")
    t_aug = _pos(datetime(2024, 8, 10, 8, 0, tzinfo=timezone.utc), "3.2", "40")
    t_sep = _pos(datetime(2024, 9, 10, 8, 0, tzinfo=timezone.utc), "1.0", "10")
    cohorts = compute_cohort_metrics([t_mar, t_aug, t_sep], run_id="r1")
    assert "2024-03" in cohorts and "2024-Q1" in cohorts
    best_m, e_wo_best = best_month_exclusion_expectancy([t_mar, t_aug, t_sep])
    assert best_m == "2024-08"
    assert e_wo_best == Decimal("2.1")


def test_cal_retro_labeling_and_locked_t0_t4_guard(tmp_path: Path) -> None:
    cal_file = tmp_path / "cal.json"
    cal_file.write_text(
        json.dumps(
            {
                "source_id": "public-retro-cal",
                "source_url": "https://example.org/cal",
                "version": "v1",
                "retrieved_utc": "2026-12-16T01:00:00Z",
                "taxonomy": "USD_HIGH_IMPACT",
                "timezone": "UTC",
                "covered_dates": ["2024-01-10"],
                "missing_dates": ["2024-01-11"],
                "events": [
                    {
                        "event_id": "e1",
                        "currency": "USD",
                        "impact": "HIGH",
                        "scheduled_utc": "2024-01-10T08:30:00Z",
                        "title": "CPI",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    events, cal_manifest = load_retro_calendar(cal_file)
    assert events[0].non_pit_flag == CALENDAR_NON_PIT_FLAG
    assert cal_manifest.non_pit_flag == CALENDAR_NON_PIT_FLAG
    assert "2024-01-11" in cal_manifest.missing_dates
    assert build_calendar_manifest([], source_id="none").status == EvaluabilityStatus.CALENDAR_INPUT_MISSING

    plan = build_locked_tier_plan(
        ["T0", "T1", "T2", "T3", "T4"],
        Path("configs/exploratory/h1_grid.json"),
        Path("configs/exploratory/h2_grid.json"),
        Path("configs/exploratory/tier_cost_matrix.json"),
    )
    # T0: 2 scenarios; T1: 2*2=4; T2: 36*1=36; T3: 2*8=16; T4: 2*2=4 => total 62 runs (no Cartesian explosion!)
    assert len(plan) == 62

    with pytest.raises(ExecutionBlockedError, match="EXECUTION_BLOCKED_PRE_QA"):
        verify_qa_signoff(None, expected_code_hash="abc")
