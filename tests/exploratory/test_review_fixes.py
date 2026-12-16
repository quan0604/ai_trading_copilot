from __future__ import annotations

import hashlib
import json
import subprocess
import zipfile
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from src.exploratory.histdata.acquisition import ACQUISITION_MONTHS, acquire_batch, acquire_month, run_preflight
from src.exploratory.histdata.adapter import HistDataError, Tick, build_manifest, parse_archive, write_manifest
from src.exploratory.histdata.calendars import build_calendar_manifest
from src.exploratory.histdata.contracts import (
    CALENDAR_NON_PIT_FLAG,
    TRACK_BASE_NO_NEWS,
    TRACK_CAL_RETRO,
    TZ_SCENARIO_NEW_YORK,
    TZ_SCENARIO_PROVIDER_EST,
    Bar,
    CalendarEvent,
    Direction,
    EvaluabilityStatus,
    MarketSnapshot,
    OrderIntent,
    OrderType,
    Quote,
)
from src.exploratory.histdata.execution import simulate_h2_day
from src.exploratory.histdata.market import build_bid_bars
from src.exploratory.histdata.normalization import normalize_ticks
from src.exploratory.histdata.runner import (
    ExecutionBlockedError,
    TierRunSpec,
    compute_exploratory_code_hash,
    execute_synthetic_replay,
    verify_qa_signoff,
)
from src.exploratory.histdata.strategies import H2Config, H2State, evaluate_h2, load_h1_grid, load_h2_grid
from tools import histdata_xauusd_normalize, histdata_xauusd_run


def _tick_ny_wall(dt_wall: datetime, seq: int, bid: str = "2150.00", ask: str = "2150.40") -> Tick:
    return Tick(dt_wall.strftime("%Y%m%d %H%M%S000"), seq, Decimal(bid), Decimal(ask), Decimal("0"), "m.csv")


def test_c1_dst_spring_forward_and_collision_do_not_crash_and_exclude_flagged_rows() -> None:
    # Spring forward 2024-03-10: 01:55 (EST -05 -> 06:55Z), 02:05 (nonexistent -> 07:05Z), 03:05 (EDT -04 -> 07:05Z!)
    ticks = [
        _tick_ny_wall(datetime(2024, 3, 10, 1, 55), 1, "2150.00", "2150.40"),
        _tick_ny_wall(datetime(2024, 3, 10, 2, 5), 2, "2199.00", "2199.40"),
        _tick_ny_wall(datetime(2024, 3, 10, 3, 5), 3, "2151.00", "2151.40"),
        # Normal day 2024-03-11
        _tick_ny_wall(datetime(2024, 3, 11, 3, 5), 4, "2152.00", "2152.40"),
    ]
    norm = normalize_ticks(ticks, scenario_id=TZ_SCENARIO_NEW_YORK, source_month="2024-03")
    assert "2024-03-10" in norm.not_evaluable_dates

    # build_bid_bars must NOT crash on spring-forward jump and must NOT include 2199.00 in bar High!
    bars = build_bid_bars(norm.quotes, "M15")
    for b in bars:
        assert b.high_bid < Decimal("2199.00")
        if b.open_utc.date() == date(2024, 3, 10) and b.open_utc.hour == 7:
            assert b.complete is False
            assert b.evaluability == EvaluabilityStatus.NOT_EVALUABLE

    # Runner must auto-derive not_evaluable_dates from flagged quotes even if caller omits not_evaluable_dates
    h1_configs = {c.config_id: c for c in load_h1_grid(Path("configs/exploratory/h1_grid.json"))}
    out = execute_synthetic_replay(
        TierRunSpec("T1", "H1", "H1-G08", TZ_SCENARIO_NEW_YORK, TRACK_BASE_NO_NEWS, "OBSERVED-SPREAD", True),
        norm.quotes,
        evaluation_start_utc=datetime(2024, 3, 10, 0, 0, tzinfo=timezone.utc),
        h1_configs=h1_configs,
        h2_configs={},
        cost_cases={},
        enforce_warmup=False,
    )
    assert out.metrics is not None
    assert out.metrics.excluded_days >= 1


def test_c2_day1_utc_cost_lookup_uses_fill_source_month_not_first_quote_month() -> None:
    # 2024-02-01 01:00Z belongs to raw EST 2024-01-31 20:00 (source_month=2024-01).
    # 2024-02-01 08:00Z..10:00Z belongs to raw EST 2024-02-01 03:00..05:00 (source_month=2024-02).
    # Only 2024-01 has prior spread (for 2024-02 fills); 2023-12 is MISSING!
    # Old code used day_quotes[0] (2024-01) -> looked up 2023-12 -> false COST_INPUT_MISSING!
    ticks_jan = [Tick("20240131 200000000", 1, Decimal("2005.00"), Decimal("2005.40"), Decimal("0"), "jan.csv")]
    ticks_feb = []
    seq = 2
    for m5_idx in range(12, 96):  # 01:00Z..07:55Z on 2024-02-01 (in 2024-02 EST if >= 05:00Z)
        ts_u = datetime(2024, 2, 1, 0, 0, tzinfo=timezone.utc) + timedelta(minutes=5 * m5_idx + 1)
        ts_est = ts_u - timedelta(hours=5)
        src_m = "2024-01" if ts_est.month == 1 else "2024-02"
        bid = Decimal("2010.00") if m5_idx == 20 else (Decimal("2000.00") if m5_idx == 30 else Decimal("2005.00"))
        if src_m == "2024-01":
            ticks_jan.append(Tick(ts_est.strftime("%Y%m%d %H%M%S000"), seq, bid, bid + Decimal("0.40"), Decimal("0"), "jan.csv"))
        else:
            ticks_feb.append(Tick(ts_est.strftime("%Y%m%d %H%M%S000"), seq, bid, bid + Decimal("0.40"), Decimal("0"), "feb.csv"))
        seq += 1
    # Complete 00:00..00:55Z in jan too so Asia range is complete
    jan_early = [
        Tick((datetime(2024, 1, 31, 19, 0, tzinfo=timezone.utc) + timedelta(minutes=5 * i + 1)).strftime("%Y%m%d %H%M%S000"),
             1000 + i, Decimal("2005.00"), Decimal("2005.40"), Decimal("0"), "jan.csv")
        for i in range(12)
    ]
    # Add breakout + TP in feb (08:05Z & 08:30Z)
    ticks_feb.append(Tick("20240201 030500000", seq + 1, Decimal("2010.20"), Decimal("2010.60"), Decimal("0"), "feb.csv"))
    ticks_feb.append(Tick("20240201 033000000", seq + 2, Decimal("2022.00"), Decimal("2022.40"), Decimal("0"), "feb.csv"))

    # Add 2024-01-31 D1 bar ticks so ATR_D1_prev exists
    d1_seed_ticks = []
    for d in range(1, 20):
        t_u = datetime(2024, 1, d, 12, 0, tzinfo=timezone.utc)
        d1_seed_ticks.append(Tick((t_u - timedelta(hours=5)).strftime("%Y%m%d %H%M%S000"), 2000 + d * 2, Decimal("2000"), Decimal("2000.40"), Decimal("0"), "jan.csv"))
        d1_seed_ticks.append(Tick((t_u - timedelta(hours=5) + timedelta(minutes=10)).strftime("%Y%m%d %H%M%S000"), 2001 + d * 2, Decimal("2010"), Decimal("2010.40"), Decimal("0"), "jan.csv"))

    all_jan = sorted(d1_seed_ticks + jan_early + ticks_jan, key=lambda t: t.source_timestamp_text)
    all_jan = [Tick(t.source_timestamp_text, i + 1, t.bid, t.ask, t.source_volume_raw, t.source_member) for i, t in enumerate(all_jan)]
    q_jan = normalize_ticks(all_jan, scenario_id=TZ_SCENARIO_PROVIDER_EST, source_month="2024-01").quotes
    q_feb = normalize_ticks(
        [Tick(t.source_timestamp_text, 10000 + i, t.bid, t.ask, t.source_volume_raw, t.source_member) for i, t in enumerate(ticks_feb)],
        scenario_id=TZ_SCENARIO_PROVIDER_EST, source_month="2024-02",
    ).quotes
    quotes = tuple(sorted(q_jan + q_feb, key=lambda q: (q.timestamp_utc, q.source_row_seq)))

    h1_configs = {c.config_id: c for c in load_h1_grid(Path("configs/exploratory/h1_grid.json"))}
    cost_matrix = json.loads(Path("configs/exploratory/tier_cost_matrix.json").read_text(encoding="utf-8"))
    cost_cases = {c["cost_case_id"]: c for c in cost_matrix["cost_cases"]}

    out = execute_synthetic_replay(
        TierRunSpec("T3", "H1", "H1-G08", TZ_SCENARIO_PROVIDER_EST, TRACK_BASE_NO_NEWS, "SEVERE-CORNER", True),
        quotes,
        evaluation_start_utc=datetime(2024, 2, 1, 0, 0, tzinfo=timezone.utc),
        h1_configs=h1_configs,
        h2_configs={},
        cost_cases=cost_cases,
        prior_month_spreads={"2024-01": Decimal("0.40")},  # 2023-12 omitted!
        enforce_warmup=False,
    )
    assert out.manifest.qa_status != EvaluabilityStatus.COST_INPUT_MISSING.value
    assert len(out.positions) == 1
    assert out.positions[0].slippage_distance == Decimal("0.20")


def test_c3_overnight_position_and_concurrent_blocking_h1_and_h2() -> None:
    # Build >= 15 D1 bars before Jan 10 so Wilder ATR(D1,14) is valid
    ticks = []
    seq = 1
    cur = date(2023, 12, 18)
    while cur <= date(2024, 1, 9):
        if cur.weekday() < 5:
            t_u = datetime(cur.year, cur.month, cur.day, 12, 0, tzinfo=timezone.utc)
            ticks.append(Tick((t_u - timedelta(hours=5)).strftime("%Y%m%d %H%M%S000"), seq, Decimal("2000"), Decimal("2000.40"), Decimal("0"), "m.csv"))
            ticks.append(Tick((t_u - timedelta(hours=5) + timedelta(minutes=10)).strftime("%Y%m%d %H%M%S000"), seq + 1, Decimal("2010"), Decimal("2010.40"), Decimal("0"), "m.csv"))
            seq += 2
        cur += timedelta(days=1)

    # Day 10: Asia [2000..2010], Long triggers at 08:05Z (Ask 2010.60), no quotes after 08:05Z on Day 10.
    # Day 11: 00:01Z quote (2012.00) closes Day 10 position via overnight TIME_EXIT before Day 11 08:00Z LO.
    for day_num in (10, 11):
        d_u = datetime(2024, 1, day_num, 0, 0, tzinfo=timezone.utc)
        for m5_idx in range(96):
            ts_u = d_u + timedelta(minutes=5 * m5_idx + 1)
            bid = Decimal("2015.00") if m5_idx == 10 else (Decimal("2011.00") if m5_idx == 20 else Decimal("2012.00"))
            if day_num == 10:
                bid = Decimal("2010.00") if m5_idx == 10 else (Decimal("2000.00") if m5_idx == 20 else Decimal("2005.00"))
            ticks.append(Tick((ts_u - timedelta(hours=5)).strftime("%Y%m%d %H%M%S000"), seq, bid, bid + Decimal("0.40"), Decimal("0"), "m.csv"))
            seq += 1
        if day_num == 10:
            ticks.append(Tick((d_u + timedelta(hours=8, minutes=5) - timedelta(hours=5)).strftime("%Y%m%d %H%M%S000"), seq, Decimal("2010.20"), Decimal("2010.60"), Decimal("0"), "m.csv"))
            seq += 1

    quotes = normalize_ticks(ticks, scenario_id=TZ_SCENARIO_PROVIDER_EST, source_month="2024-01").quotes
    h1_configs = {c.config_id: c for c in load_h1_grid(Path("configs/exploratory/h1_grid.json"))}
    out = execute_synthetic_replay(
        TierRunSpec("T1", "H1", "H1-G08", TZ_SCENARIO_PROVIDER_EST, TRACK_BASE_NO_NEWS, "OBSERVED-SPREAD", True),
        quotes,
        evaluation_start_utc=datetime(2024, 1, 10, 0, 0, tzinfo=timezone.utc),
        h1_configs=h1_configs,
        h2_configs={},
        cost_cases={},
        enforce_warmup=False,
    )
    assert len(out.positions) >= 1
    assert out.positions[0].overnight is True
    assert out.positions[0].exit_utc == datetime(2024, 1, 11, 0, 1, tzinfo=timezone.utc)


def test_c4_exp090_guard_binds_real_code_hash_and_rejects_unset_or_bad_json(tmp_path: Path) -> None:
    code_hash = compute_exploratory_code_hash()
    assert len(code_hash) == 64

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{not-json", encoding="utf-8")
    with pytest.raises(ExecutionBlockedError, match="EXECUTION_BLOCKED_PRE_QA"):
        verify_qa_signoff(bad_json, expected_code_hash=code_hash)

    unset_json = tmp_path / "unset.json"
    unset_json.write_text(json.dumps({"package_id": "EXP-090", "verdict": "PASS", "code_hash": "UNSET"}), encoding="utf-8")
    with pytest.raises(ExecutionBlockedError):
        verify_qa_signoff(unset_json, expected_code_hash="UNSET")  # must reject non-64-hex expected hash too!

    wrong_pkg = tmp_path / "wrong_pkg.json"
    wrong_pkg.write_text(json.dumps({"package_id": "OTHER", "verdict": "PASS", "code_hash": code_hash}), encoding="utf-8")
    with pytest.raises(ExecutionBlockedError):
        verify_qa_signoff(wrong_pkg, expected_code_hash=code_hash)

    assert histdata_xauusd_run.main(["--tiers", "T1", "--data-mode", "REAL", "--qa-signoff", str(unset_json)]) == 2


def test_i1_i2_i3_i4_i5_edge_cases(tmp_path: Path) -> None:
    # I1: H2 must NOT fill if first quote arrives after 15m bar i+1 window
    intent = OrderIntent(
        "H2", "H2-G09", "sig", datetime(2024, 1, 10, 10, 15, tzinfo=timezone.utc),
        Direction.SHORT, OrderType.MARKET, Decimal("2649"), Decimal("2652"), Decimal("2643"),
        Decimal("3"), None, None, "PDH",
    )
    late_q = Quote("20240110 053500000", 1, Decimal("2649"), Decimal("2649.40"), Decimal("0"), None,
                   datetime(2024, 1, 10, 10, 35, tzinfo=timezone.utc), TZ_SCENARIO_PROVIDER_EST, -18000, 0, False, False, "2025.3", "h")
    pos_late, _, consumed = simulate_h2_day(
        intent, [late_q], run_id="r", tier_id="T1", scenario_id=TZ_SCENARIO_PROVIDER_EST,
        calendar_track=TRACK_BASE_NO_NEWS, cost_case_id="OBSERVED-SPREAD",
    )
    assert pos_late == [] and consumed is False

    # I2: normalize CLI rejects output path inside repo worktree
    zip_path = tmp_path / "DAT_202401.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("DAT_ASCII_XAUUSD_T_202401.csv", b"20240101 000000100,2000.0,2000.4,0\n")
        zf.writestr("status.txt", b"ok\n")
    in_repo_out = Path("reports/should_not_write.json").resolve()
    with pytest.raises(HistDataError):
        histdata_xauusd_normalize.main(["--archive", str(zip_path), "--source-month", "2024-01", "--scenario", "TZ-PROVIDER-EST", "--output-summary", str(in_repo_out)])

    # I2: preflight rejects absolute worktree path directly
    with pytest.raises(HistDataError):
        run_preflight(Path(".").resolve(), min_free_bytes=1024)

    # I3: H2-G10 (PDH/PDL + Asia) after LO_utc rejects ASIA_RANGE_INCOMPLETE instead of silently degrading
    cfg_asia = H2Config("H2-G10", Decimal("2.0"), Decimal("0.10"), "PDH/PDL + Asia", Decimal("0.10"))
    b_after_lo = Bar("M15", datetime(2024, 1, 10, 10, 0, tzinfo=timezone.utc), datetime(2024, 1, 10, 10, 15, tzinfo=timezone.utc),
                     Decimal("2645"), Decimal("2652"), Decimal("2644"), Decimal("2649"), True, EvaluabilityStatus.EVALUABLE, 10)
    snap_inc = MarketSnapshot(
        decision_utc=b_after_lo.close_utc, scenario_id=TZ_SCENARIO_PROVIDER_EST,
        asia_high=None, asia_low=None, asia_complete=False,
        atr_d1_prev=Decimal("10"), pdh=Decimal("2650"), pdl=Decimal("2630"), prev_close=Decimal("2645"),
        d1_complete=True, closed_m15_bar=b_after_lo, atr_m15_current=Decimal("10"),
        known_calendar=(), active_h1_position=False, active_h2_position=False,
    )
    dec_inc = evaluate_h2(snap_inc, H2State(), cfg_asia)
    assert dec_inc.action == "SKIP"
    assert dec_inc.evaluability == EvaluabilityStatus.ASIA_RANGE_INCOMPLETE

    # I4: CAL-RETRO without valid CalendarManifest returns CALENDAR_INPUT_MISSING
    h1_configs = {c.config_id: c for c in load_h1_grid(Path("configs/exploratory/h1_grid.json"))}
    q_dummy = [late_q]
    out_cal = execute_synthetic_replay(
        TierRunSpec("T4", "H1", "H1-G08", TZ_SCENARIO_PROVIDER_EST, TRACK_CAL_RETRO, "OBSERVED-SPREAD", True),
        q_dummy, evaluation_start_utc=datetime(2024, 1, 10, 0, 0, tzinfo=timezone.utc),
        h1_configs=h1_configs, h2_configs={}, cost_cases={},
        calendar_manifest=build_calendar_manifest([], source_id="none"),
        enforce_warmup=False,
    )
    assert out_cal.manifest.qa_status == EvaluabilityStatus.CALENDAR_INPUT_MISSING.value

    # I3: coverage_bounds marks boundary D1 bar incomplete
    d1_edge = build_bid_bars(
        [
            Quote("20240101 000000000", 1, Decimal("2000"), Decimal("2000.4"), Decimal("0"), None,
                  datetime(2024, 1, 1, 5, 0, tzinfo=timezone.utc), TZ_SCENARIO_PROVIDER_EST, -18000, 0, False, False, "2025.3", "h"),
        ],
        "D1",
        coverage_bounds=(datetime(2024, 1, 1, 5, 0, tzinfo=timezone.utc), datetime(2024, 1, 2, 0, 0, tzinfo=timezone.utc)),
    )
    assert len(d1_edge) == 1 and d1_edge[0].complete is False


def test_r1_t10_all_5_cases_long_and_short() -> None:
    """Verify all 5 R1-T10 cases (valid, equal SL, beyond SL, exit-side spread cross, open-position gap) for Long & Short."""
    t_sig = datetime(2024, 1, 10, 10, 15, tzinfo=timezone.utc)
    long_intent = OrderIntent(
        "H2", "H2-G09", "sigL", t_sig, Direction.LONG, OrderType.MARKET,
        Decimal("2641"), Decimal("2640.00"), Decimal("2645.00"), Decimal("1"), None, None, "PDL",
    )
    short_intent = OrderIntent(
        "H2", "H2-G09", "sigS", t_sig, Direction.SHORT, OrderType.MARKET,
        Decimal("2649"), Decimal("2650.00"), Decimal("2645.00"), Decimal("1"), None, None, "PDH",
    )

    def _q(dt_u: datetime, seq: int, bid: str, ask: str) -> Quote:
        return Quote(dt_u.strftime("%Y%m%d %H%M%S000"), seq, Decimal(bid), Decimal(ask), Decimal("0"), None,
                     dt_u, TZ_SCENARIO_PROVIDER_EST, -18000, 0, False, False, "2025.3", "h")

    # Cases 2, 3, 4 for Long (Ask==SL, Ask<SL, Ask>SL but Bid<=SL) -> ENTRY_INVALIDATED_BY_GAP
    for bid_s, ask_s in [("2639.60", "2640.00"), ("2639.00", "2639.50"), ("2640.00", "2640.40")]:
        p, ev, c = simulate_h2_day(long_intent, [_q(t_sig, 1, bid_s, ask_s)], run_id="r", tier_id="T1", scenario_id=TZ_SCENARIO_PROVIDER_EST, calendar_track=TRACK_BASE_NO_NEWS, cost_case_id="OBSERVED-SPREAD")
        assert p == [] and c is False and ev[0].status == EvaluabilityStatus.ENTRY_INVALIDATED_BY_GAP

    # Cases 2, 3, 4 for Short (Bid==SL, Bid>SL, Bid<SL but Ask>=SL) -> ENTRY_INVALIDATED_BY_GAP
    for bid_s, ask_s in [("2650.00", "2650.40"), ("2650.50", "2650.90"), ("2649.60", "2650.00")]:
        p, ev, c = simulate_h2_day(short_intent, [_q(t_sig, 1, bid_s, ask_s)], run_id="r", tier_id="T1", scenario_id=TZ_SCENARIO_PROVIDER_EST, calendar_track=TRACK_BASE_NO_NEWS, cost_case_id="OBSERVED-SPREAD")
        assert p == [] and c is False and ev[0].status == EvaluabilityStatus.ENTRY_INVALIDATED_BY_GAP

    # Case 1 & 5: Valid entry then gap through SL on open position -> realized gap loss
    p_l, _, c_l = simulate_h2_day(
        long_intent,
        [_q(t_sig, 1, "2640.50", "2640.90"), _q(t_sig + timedelta(minutes=5), 2, "2637.00", "2637.40")],
        run_id="r", tier_id="T1", scenario_id=TZ_SCENARIO_PROVIDER_EST, calendar_track=TRACK_BASE_NO_NEWS, cost_case_id="OBSERVED-SPREAD",
    )
    assert c_l is True and len(p_l) == 1 and p_l[0].actual_exit == Decimal("2637.00") and p_l[0].net_r < Decimal("-1")

    p_s, _, c_s = simulate_h2_day(
        short_intent,
        [_q(t_sig, 1, "2649.10", "2649.50"), _q(t_sig + timedelta(minutes=5), 2, "2652.60", "2653.00")],
        run_id="r", tier_id="T1", scenario_id=TZ_SCENARIO_PROVIDER_EST, calendar_track=TRACK_BASE_NO_NEWS, cost_case_id="OBSERVED-SPREAD",
    )
    assert c_s is True and len(p_s) == 1 and p_s[0].actual_exit == Decimal("2653.00") and p_s[0].net_r < Decimal("-1")
