from __future__ import annotations

import json
import zipfile
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from src.exploratory.histdata.adapter import Tick
from src.exploratory.histdata.calendars import build_calendar_manifest
from src.exploratory.histdata.contracts import (
    CALENDAR_NON_PIT_FLAG,
    EXPLORATORY_DISCLAIMER,
    TRACK_BASE_NO_NEWS,
    TRACK_CAL_RETRO,
    TZ_SCENARIO_NEW_YORK,
    TZ_SCENARIO_PROVIDER_EST,
    CalendarEvent,
    Direction,
    EvaluabilityStatus,
    ExitReason,
    Quote,
    canonical_sha256,
)
from src.exploratory.histdata.execution import simulate_h1_day, simulate_h2_day
from src.exploratory.histdata.market import build_bid_bars, build_market_snapshot, evaluate_warmup, london_open_utc
from src.exploratory.histdata.normalization import normalize_ticks
from src.exploratory.histdata.runner import (
    ExecutionBlockedError,
    TierRunSpec,
    build_locked_tier_plan,
    execute_synthetic_replay,
)
from src.exploratory.histdata.strategies import H1State, H2State, evaluate_h1, load_h1_grid, load_h2_grid
from tools import histdata_xauusd_normalize, histdata_xauusd_report, histdata_xauusd_run


def _tick_str(ts_est_wall: datetime) -> str:
    return ts_est_wall.strftime("%Y%m%d %H%M%S000")


def _generate_warmup_and_eval_ticks() -> list[Tick]:
    """Generate >= 105 weekday D1 days + >= 210 M15 bars in raw EST wall time, plus 2 primary days."""
    ticks: list[Tick] = []
    seq = 1
    # Start 2023-07-03 (Monday) through 2024-01-03 (Wednesday) in UTC, mapped to raw EST (-5h)
    cur_day = date(2023, 7, 3)
    end_day = date(2024, 1, 3)
    base_price = Decimal("2000.00")

    while cur_day <= end_day:
        if cur_day.weekday() < 5:
            # Emit M5-aligned quotes across 00:00..20:30 UTC (raw EST = UTC - 5h)
            day_start_utc = datetime(cur_day.year, cur_day.month, cur_day.day, 0, 0, tzinfo=timezone.utc)
            if cur_day in (date(2024, 1, 2), date(2024, 1, 3)):
                # Primary evaluation days with crafted Asia range [2000.00..2010.00] and breakout -> TP
                for m5_idx in range(96):  # 00:00..07:55 UTC
                    ts_u = day_start_utc + timedelta(minutes=5 * m5_idx + 1)
                    bid = Decimal("2010.00") if m5_idx == 10 else (Decimal("2000.00") if m5_idx == 20 else Decimal("2005.00"))
                    ticks.append(Tick(_tick_str(ts_u - timedelta(hours=5)), seq, bid, bid + Decimal("0.40"), Decimal("0"), "synth.csv"))
                    seq += 1
                # London Open 08:00Z -> breakout above BuyStop 2010.50 then hit TP 2021.50
                for offset_min, bid_s in [(5, "2010.20"), (15, "2011.00"), (30, "2022.00"), (60, "2015.00")]:
                    ts_u = day_start_utc + timedelta(hours=8, minutes=offset_min)
                    bid = Decimal(bid_s)
                    ticks.append(Tick(_tick_str(ts_u - timedelta(hours=5)), seq, bid, bid + Decimal("0.40"), Decimal("0"), "synth.csv"))
                    seq += 1
                # Fill M15 bars up to 20:15Z
                for h_u in range(9, 21):
                    for q_m in (1, 16, 31, 46):
                        ts_u = day_start_utc + timedelta(hours=h_u, minutes=q_m)
                        ticks.append(Tick(_tick_str(ts_u - timedelta(hours=5)), seq, Decimal("2015.00"), Decimal("2015.40"), Decimal("0"), "synth.csv"))
                        seq += 1
            else:
                # Warmup days: emit M15 quotes at 00:05..20:50 UTC so >=100 D1 & >=200 M15 complete
                for m15_idx in range(84):
                    ts_u = day_start_utc + timedelta(minutes=15 * m15_idx + 2)
                    bid = base_price + (Decimal("10.00") if m15_idx % 4 == 1 else Decimal("0.00"))
                    ticks.append(Tick(_tick_str(ts_u - timedelta(hours=5)), seq, bid, bid + Decimal("0.40"), Decimal("0"), "synth.csv"))
                    seq += 1
        cur_day += timedelta(days=1)
    return ticks


def test_e2e_synthetic_quote_to_metrics_golden_and_deterministic_replay() -> None:
    ticks = _generate_warmup_and_eval_ticks()
    norm_est = normalize_ticks(ticks, scenario_id=TZ_SCENARIO_PROVIDER_EST, source_month="2024-01")
    norm_ny = normalize_ticks(ticks, scenario_id=TZ_SCENARIO_NEW_YORK, source_month="2024-01")

    h1_configs = {c.config_id: c for c in load_h1_grid(Path("configs/exploratory/h1_grid.json"))}
    h2_configs = {c.config_id: c for c in load_h2_grid(Path("configs/exploratory/h2_grid.json"))}
    cost_matrix = json.loads(Path("configs/exploratory/tier_cost_matrix.json").read_text(encoding="utf-8"))
    cost_cases = {c["cost_case_id"]: c for c in cost_matrix["cost_cases"]}
    eval_start = datetime(2024, 1, 2, 0, 0, tzinfo=timezone.utc)

    # T0 Data/Logic QA emits no strategy metrics
    spec_t0 = TierRunSpec("T0", "NONE", "DATA-QA", TZ_SCENARIO_PROVIDER_EST, TRACK_BASE_NO_NEWS, "OBSERVED-SPREAD", False)
    out_t0 = execute_synthetic_replay(
        spec_t0, norm_est.quotes, evaluation_start_utc=eval_start,
        h1_configs=h1_configs, h2_configs=h2_configs, cost_cases=cost_cases,
    )
    assert out_t0.metrics is None and out_t0.manifest.qa_status == "T0_DATA_QA_ONLY"

    # T1 H1-G08 golden hand-calculated ledger:
    # Asia High=2010, Low=2000, Range=10, BuyStop=2010.50, SL=2005.00, Planned_R=5.50, TP=2021.50
    # Entry Ask = 2010.20 + 0.40 = 2010.60 (gap 0.10), Exit Bid = 2022.00 (hit TP >= 2021.50)
    # Gross = 2022.00 - 2010.60 = 11.40; Net_R = 11.40 / 5.50 = 2.072727...
    spec_t1 = TierRunSpec("T1", "H1", "H1-G08", TZ_SCENARIO_PROVIDER_EST, TRACK_BASE_NO_NEWS, "OBSERVED-SPREAD", True)
    out1 = execute_synthetic_replay(
        spec_t1, norm_est.quotes, evaluation_start_utc=eval_start,
        h1_configs=h1_configs, h2_configs=h2_configs, cost_cases=cost_cases,
    )
    out2 = execute_synthetic_replay(
        spec_t1, norm_est.quotes, evaluation_start_utc=eval_start,
        h1_configs=h1_configs, h2_configs=h2_configs, cost_cases=cost_cases,
    )
    assert out1.manifest.run_fingerprint == out2.manifest.run_fingerprint
    assert out1.positions == out2.positions
    assert out1.metrics == out2.metrics
    assert out1.manifest.disclaimer == EXPLORATORY_DISCLAIMER
    assert len(out1.positions) == 2
    p0 = out1.positions[0]
    assert p0.planned_entry == Decimal("2010.50")
    assert p0.actual_entry == Decimal("2010.60")
    assert p0.entry_gap_distance == Decimal("0.10")
    assert p0.actual_exit == Decimal("2022.00")
    assert p0.gross_distance == Decimal("11.40")
    assert p0.net_r == Decimal("11.40") / Decimal("5.50")

    # T3 Severe corner with prior month median spread = 0.40:
    # Spread 2.0x -> Ask widens from +0.40 to +0.80 -> Entry Ask = 2010.20 + 0.80 = 2011.00 (at 08:05Z)!
    # Slippage 0.50*0.40 = 0.20 (1x for TP limit exit), Commission 1.00*0.40 = 0.40
    # Gross = 2022.00 - 2011.00 = 11.00; Net = 11.00 - 0.20 - 0.40 = 10.40
    spec_t3 = TierRunSpec("T3", "H1", "H1-G08", TZ_SCENARIO_PROVIDER_EST, TRACK_BASE_NO_NEWS, "SEVERE-CORNER", True)
    out_t3 = execute_synthetic_replay(
        spec_t3, norm_est.quotes, evaluation_start_utc=eval_start,
        h1_configs=h1_configs, h2_configs=h2_configs, cost_cases=cost_cases,
        prior_month_spreads={"2023-12": Decimal("0.40")},
    )
    assert out_t3.positions[0].actual_entry == Decimal("2011.00")
    assert out_t3.positions[0].slippage_distance == Decimal("0.20")
    assert out_t3.positions[0].commission_distance == Decimal("0.40")
    assert out_t3.positions[0].net_distance == Decimal("10.40")

    # Missing prior month spread -> COST_INPUT_MISSING
    out_t3_miss = execute_synthetic_replay(
        spec_t3, norm_est.quotes, evaluation_start_utc=eval_start,
        h1_configs=h1_configs, h2_configs=h2_configs, cost_cases=cost_cases,
        prior_month_spreads={},
    )
    assert out_t3_miss.manifest.qa_status == EvaluabilityStatus.COST_INPUT_MISSING.value

    # T4 CAL-RETRO blocks 2024-01-02 if USD HIGH event falls in [08:00Z, 11:00Z]
    cal_evt = CalendarEvent(
        "ev1", "USD", "HIGH", datetime(2024, 1, 2, 9, 30, tzinfo=timezone.utc),
        "ISM", "retro", CALENDAR_NON_PIT_FLAG,
    )
    spec_t4 = TierRunSpec("T4", "H1", "H1-G08", TZ_SCENARIO_PROVIDER_EST, TRACK_CAL_RETRO, "OBSERVED-SPREAD", True)
    cal_mf = build_calendar_manifest([cal_evt], source_id="retro", covered_dates=["2024-01-02", "2024-01-03"])
    out_t4 = execute_synthetic_replay(
        spec_t4, norm_est.quotes, evaluation_start_utc=eval_start,
        h1_configs=h1_configs, h2_configs=h2_configs, cost_cases=cost_cases,
        calendar_events=(cal_evt,), calendar_manifest=cal_mf,
    )
    assert len(out_t4.positions) == 1
    assert out_t4.positions[0].signal_utc.date() == date(2024, 1, 3)

    # TZ-NEW-YORK also runs cleanly on warmup
    spec_ny = TierRunSpec("T1", "H1", "H1-G08", TZ_SCENARIO_NEW_YORK, TRACK_BASE_NO_NEWS, "OBSERVED-SPREAD", True)
    out_ny = execute_synthetic_replay(
        spec_ny, norm_ny.quotes, evaluation_start_utc=eval_start,
        h1_configs=h1_configs, h2_configs=h2_configs, cost_cases=cost_cases,
    )
    assert out_ny.metrics is not None and out_ny.metrics.trade_count == 2


def test_adversarial_lookahead_dual_trigger_early_close_and_guards(tmp_path: Path) -> None:
    # 1. Look-ahead invariance (R1-T37)
    base_ticks = _generate_warmup_and_eval_ticks()
    mutated_ticks = [
        Tick(t.source_timestamp_text, t.source_row_seq, t.bid + Decimal("500"), t.ask + Decimal("500"), t.source_volume_raw, t.source_member)
        if t.source_timestamp_text.startswith("20240103")
        else t
        for t in base_ticks
    ]
    q_base = normalize_ticks(base_ticks, scenario_id=TZ_SCENARIO_PROVIDER_EST, source_month="2024-01").quotes
    q_mut = normalize_ticks(mutated_ticks, scenario_id=TZ_SCENARIO_PROVIDER_EST, source_month="2024-01").quotes
    decision_t = datetime(2024, 1, 2, 8, 0, tzinfo=timezone.utc)

    snap_a = build_market_snapshot(
        decision_t, TZ_SCENARIO_PROVIDER_EST,
        d1_bars=build_bid_bars(q_base, "D1"), m15_bars=build_bid_bars(q_base, "M15"), m5_bars=build_bid_bars(q_base, "M5"),
    )
    snap_b = build_market_snapshot(
        decision_t, TZ_SCENARIO_PROVIDER_EST,
        d1_bars=build_bid_bars(q_mut, "D1"), m15_bars=build_bid_bars(q_mut, "M15"), m5_bars=build_bid_bars(q_mut, "M5"),
    )
    assert canonical_sha256(snap_a) == canonical_sha256(snap_b)

    # 2. Simultaneous OCO dual trigger -> AMBIGUOUS_EXECUTION with bounds
    h1_cfg = next(c for c in load_h1_grid(Path("configs/exploratory/h1_grid.json")) if c.config_id == "H1-G08")
    dec = evaluate_h1(snap_a, H1State(), h1_cfg)
    lo = london_open_utc(date(2024, 1, 2))
    # Wide quote triggering both BuyStop (2010.50) and SellStop (1999.50) simultaneously!
    q_dual = Quote("20240102 030500000", 1, Decimal("1999.00"), Decimal("2011.00"), Decimal("0"), None,
                   lo + timedelta(minutes=5), TZ_SCENARIO_PROVIDER_EST, -18000, 0, False, False, "2025.3", "h")
    q_end = Quote("20240102 150000000", 2, Decimal("2005.00"), Decimal("2005.40"), Decimal("0"), None,
                  datetime(2024, 1, 2, 20, 0, tzinfo=timezone.utc), TZ_SCENARIO_PROVIDER_EST, -18000, 0, False, False, "2025.3", "h")
    amb_pos, _ = simulate_h1_day(
        dec.intents, [q_dual, q_end], run_id="amb", tier_id="T1", scenario_id=TZ_SCENARIO_PROVIDER_EST,
        calendar_track=TRACK_BASE_NO_NEWS, cost_case_id="OBSERVED-SPREAD",
    )
    assert len(amb_pos) == 1
    assert amb_pos[0].status == EvaluabilityStatus.AMBIGUOUS_EXECUTION
    assert amb_pos[0].ambiguous_net_r_low is not None and amb_pos[0].ambiguous_net_r_high is not None
    assert amb_pos[0].net_r == amb_pos[0].ambiguous_net_r_low

    # 3. Early close time exit [17:59Z, 18:00Z) (R1-T13 case B)
    q_enter = Quote("20240102 030500000", 1, Decimal("2010.20"), Decimal("2010.60"), Decimal("0"), None,
                    lo + timedelta(minutes=5), TZ_SCENARIO_PROVIDER_EST, -18000, 0, False, False, "2025.3", "h")
    q_early = Quote("20240102 125930000", 2, Decimal("2012.00"), Decimal("2012.40"), Decimal("0"), None,
                    datetime(2024, 1, 2, 17, 59, 30, tzinfo=timezone.utc), TZ_SCENARIO_PROVIDER_EST, -18000, 0, False, False, "2025.3", "h")
    pos_early, _ = simulate_h1_day(
        dec.intents, [q_enter, q_early], run_id="ec", tier_id="T1", scenario_id=TZ_SCENARIO_PROVIDER_EST,
        calendar_track=TRACK_BASE_NO_NEWS, cost_case_id="OBSERVED-SPREAD",
        early_close_utc=datetime(2024, 1, 2, 18, 0, tzinfo=timezone.utc),
    )
    assert pos_early[0].exit_reason == ExitReason.TIME_EXIT
    assert pos_early[0].actual_exit == Decimal("2012.00")

    # 4. Fail-closed real execution guard & Cartesian rejection
    with pytest.raises(ValueError):
        build_locked_tier_plan(["T9"], Path("configs/exploratory/h1_grid.json"), Path("configs/exploratory/h2_grid.json"), Path("configs/exploratory/tier_cost_matrix.json"))
    with pytest.raises(ExecutionBlockedError):
        execute_synthetic_replay(
            TierRunSpec("T1", "H1", "H1-G08", TZ_SCENARIO_PROVIDER_EST, TRACK_BASE_NO_NEWS, "OBSERVED-SPREAD", True),
            q_base, evaluation_start_utc=datetime(2024, 1, 2, 0, 0, tzinfo=timezone.utc),
            h1_configs={h1_cfg.config_id: h1_cfg}, h2_configs={}, cost_cases={},
            data_mode="REAL", qa_signoff_path=None,
        )

    # 5. CLI smoke tests (normalize, run, report)
    zip_path = tmp_path / "DAT_202401.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("DAT_ASCII_XAUUSD_T_202401.csv", b"20240101 000000100,2000.0,2000.4,0\n")
        zf.writestr("status.txt", b"ok\n")
    norm_out = tmp_path / "norm_summary.json"
    assert histdata_xauusd_normalize.main(["--archive", str(zip_path), "--source-month", "2024-01", "--scenario", "TZ-PROVIDER-EST", "--output-summary", str(norm_out)]) == 0
    assert json.loads(norm_out.read_text(encoding="utf-8"))["quote_count"] == 1

    plan_out = tmp_path / "plan.json"
    assert histdata_xauusd_run.main(["--tiers", "T0", "T1", "--data-mode", "SYNTHETIC", "--output-plan", str(plan_out)]) == 0
    assert histdata_xauusd_run.main(["--tiers", "T1", "--data-mode", "REAL"]) == 2

    rep_in = tmp_path / "run.json"
    rep_in.write_text(json.dumps({"manifest": {"run_id": "r1", "disclaimer": "EXPLORATORY_ONLY", "tier_id": "T1", "config_id": "H1-G08", "scenario_id": "TZ-PROVIDER-EST", "calendar_track": "BASE-NO-NEWS", "cost_case_id": "OBSERVED-SPREAD", "data_mode": "SYNTHETIC", "qa_status": "SYNTHETIC_PRE_QA", "run_fingerprint": "abc"}}), encoding="utf-8")
    rep_out = tmp_path / "rep.md"
    assert histdata_xauusd_report.main(["--input-json", str(rep_in), "--output-md", str(rep_out)]) == 0
    assert "EXPLORATORY_ONLY" in rep_out.read_text(encoding="utf-8")


def test_e2e_h2_golden_hand_calculated_and_state_isolation() -> None:
    """Verify golden H2-G09 sweep/reclaim -> market entry -> TP and cross-run state isolation."""
    ticks = _generate_warmup_and_eval_ticks()
    # Replace 2024-01-02 M15 bar 10:00..10:15 UTC with an explicit PDH sweep & reclaim!
    # In warmup, prior D1 (2024-01-01) has High=2010.00, Low=2000.00, Close=2000.00 -> PDH=2010.00, PDL=2000.00.
    # Warmup M15 bars have High=2010, Low=2000 -> ATR(M15,14) stabilizes at 10.00.
    # For H2-G09 (delta=0.10): Short requires High > 2010 + 0.10*10 = 2011.00 and Close < 2010.00.
    filtered = [
        t for t in ticks
        if not (t.source_timestamp_text.startswith("20240102 05") or t.source_timestamp_text.startswith("20240102 06"))
    ]
    # Note: 05:xx EST = 10:xx UTC, 06:xx EST = 11:xx UTC
    seq_base = len(ticks) + 100
    extra = [
        # 10:01Z..10:14Z -> M15 bar 10:00..10:15Z: O=2009, H=2012.00 (>2011), L=2008, C=2009.00 (<2010)
        Tick(_tick_str(datetime(2024, 1, 2, 5, 1, tzinfo=timezone.utc)), seq_base + 1, Decimal("2009.00"), Decimal("2009.40"), Decimal("0"), "synth.csv"),
        Tick(_tick_str(datetime(2024, 1, 2, 5, 5, tzinfo=timezone.utc)), seq_base + 2, Decimal("2012.00"), Decimal("2012.40"), Decimal("0"), "synth.csv"),
        Tick(_tick_str(datetime(2024, 1, 2, 5, 10, tzinfo=timezone.utc)), seq_base + 3, Decimal("2008.00"), Decimal("2008.40"), Decimal("0"), "synth.csv"),
        Tick(_tick_str(datetime(2024, 1, 2, 5, 14, tzinfo=timezone.utc)), seq_base + 4, Decimal("2009.00"), Decimal("2009.40"), Decimal("0"), "synth.csv"),
        # 10:15Z entry quote: Bid = 2009.00 (< SL), then 10:30Z Ask drops to hit TP
        Tick(_tick_str(datetime(2024, 1, 2, 5, 15, tzinfo=timezone.utc)), seq_base + 5, Decimal("2009.00"), Decimal("2009.40"), Decimal("0"), "synth.csv"),
        Tick(_tick_str(datetime(2024, 1, 2, 5, 30, tzinfo=timezone.utc)), seq_base + 6, Decimal("1999.00"), Decimal("1999.40"), Decimal("0"), "synth.csv"),
    ]
    combined = sorted(filtered + extra, key=lambda x: (x.source_timestamp_text, x.source_row_seq))
    # Re-sequence monotonically for EventClock
    reseq = [Tick(t.source_timestamp_text, i + 1, t.bid, t.ask, t.source_volume_raw, t.source_member) for i, t in enumerate(combined)]
    norm = normalize_ticks(reseq, scenario_id=TZ_SCENARIO_PROVIDER_EST, source_month="2024-01")

    h1_configs = {c.config_id: c for c in load_h1_grid(Path("configs/exploratory/h1_grid.json"))}
    h2_configs = {c.config_id: c for c in load_h2_grid(Path("configs/exploratory/h2_grid.json"))}
    cost_matrix = json.loads(Path("configs/exploratory/tier_cost_matrix.json").read_text(encoding="utf-8"))
    cost_cases = {c["cost_case_id"]: c for c in cost_matrix["cost_cases"]}
    eval_start = datetime(2024, 1, 2, 0, 0, tzinfo=timezone.utc)

    spec_h2 = TierRunSpec("T1", "H2", "H2-G09", TZ_SCENARIO_PROVIDER_EST, TRACK_BASE_NO_NEWS, "OBSERVED-SPREAD", True)
    out_a = execute_synthetic_replay(
        spec_h2, norm.quotes, evaluation_start_utc=eval_start,
        h1_configs=h1_configs, h2_configs=h2_configs, cost_cases=cost_cases,
    )
    # Run H1 in between to confirm zero state leakage across runs
    _ = execute_synthetic_replay(
        TierRunSpec("T1", "H1", "H1-G08", TZ_SCENARIO_PROVIDER_EST, TRACK_BASE_NO_NEWS, "OBSERVED-SPREAD", True),
        norm.quotes, evaluation_start_utc=eval_start,
        h1_configs=h1_configs, h2_configs=h2_configs, cost_cases=cost_cases,
    )
    out_b = execute_synthetic_replay(
        spec_h2, norm.quotes, evaluation_start_utc=eval_start,
        h1_configs=h1_configs, h2_configs=h2_configs, cost_cases=cost_cases,
    )
    assert out_a.positions == out_b.positions
    assert len(out_a.positions) >= 1
    p = out_a.positions[0]
    assert p.hypothesis_id == "H2"
    assert p.direction == Direction.SHORT
    assert p.actual_entry == Decimal("2009.00")
    assert p.exit_reason == ExitReason.TP
    assert p.actual_exit == Decimal("1999.40")
    assert p.gross_distance == Decimal("9.60")
    assert p.net_r is not None and p.net_r > Decimal("2.0")

