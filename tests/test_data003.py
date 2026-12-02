"""GD0-DATA-003 regressions: Pine scope, EA contract values, and feed comparison.

Fixtures in this module are fabricated SYNTHETIC data only. They are not market
history, TradingView output, or evidence about any broker/feed.
"""
from __future__ import annotations

import csv
import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parity_helpers as H  # noqa: E402
from parity_helpers import P  # noqa: E402
from parity_schema import EA_HEADERS, EA_SPEC, InvalidData, parse_cell  # noqa: E402

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import feed_compare as FC  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PR1_FIXTURE = ROOT / "tests" / "fixtures" / "synthetic" / "pine_audit_v311_PR1_SYNTHETIC.txt"


class TestD07PrevX(unittest.TestCase):
    def test_bar_and_candidate_prev_x_are_nonnegative_integers(self):
        for kind in ("BAR", "CANDIDATE"):
            self.assertEqual(EA_SPEC[kind]["prev_x"], "int")
            for raw in ("0", "1", "2", "3"):
                with self.subTest(kind=kind, value=raw):
                    value = parse_cell(EA_SPEC[kind]["prev_x"], raw, f"{kind}.prev_x")
                    self.assertEqual(type(value), int)
                    self.assertEqual(value, int(raw))
            for raw in ("-1", "1.5", "true", "false", "NA", "noise"):
                with self.subTest(kind=kind, invalid=raw):
                    with self.assertRaises(InvalidData):
                        parse_cell(EA_SPEC[kind]["prev_x"], raw, f"{kind}.prev_x")


class TestPineAuditScope(unittest.TestCase):
    def _read_pr1(self, mutate=None):
        lines = PR1_FIXTURE.read_text(encoding="utf-8").splitlines()
        if mutate:
            lines = mutate(lines)
        handle = tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n", suffix=".txt", delete=False)
        self.addCleanup(lambda: Path(handle.name).unlink(missing_ok=True))
        handle.write("\n".join(lines))
        handle.close()
        return P.load_pine(handle.name)

    def test_pr1_v311_fixture_parses_and_full_history_summary_is_not_window_count(self):
        def more_global_positions(lines):
            for i, line in enumerate(lines):
                if line.startswith("AUDIT2,SUMMARY,"):
                    fields = line.split(",")
                    fields[2] = "4"  # closedPositions; global history may include omitted outside-window positions
                    lines[i] = ",".join(fields)
            return lines

        pine = self._read_pr1(more_global_positions)
        self.assertEqual(pine.version, "3.1.1")
        self.assertEqual(pine.meta["CONFIG_ID"], H.CONFIG)
        self.assertEqual(len(pine.orders), 1)
        self.assertEqual(sum(map(len, pine.positions.values())), 1)
        self.assertEqual(pine.summaries[0]["closedPositions"], 4)
        self.assertEqual(P.attach_pine(pine, H.CONFIG), [])
        rows, invalid, unverified = P.pine_checks(pine, H.CONFIG, H.WIN_START, H.WIN_END)
        self.assertEqual(invalid, [])
        scope = next(row for row in rows if row.name == "SUMMARY scope")
        self.assertEqual(scope.status, "INFO")
        self.assertIn("khong doi chieu bang nhau", scope.detail)
        self.assertTrue(any(row.status == "UNVERIFIED" and "start state" in row.name for row in rows))
        self.assertTrue(any("export completeness" in row.name for row in rows))
        self.assertTrue(unverified)

    def test_position_with_in_window_pkey_can_close_after_audit_to(self):
        audit_to = 1795798800000

        def close_late(lines):
            for i, line in enumerate(lines):
                if line.startswith("AUDIT2,POSITION,"):
                    fields = line.split(",")
                    fields[4] = str(audit_to)
                    lines[i] = ",".join(fields)
            return lines

        pine = self._read_pr1(close_late)
        self.assertEqual(P.attach_pine(pine, H.CONFIG), [])
        rows, invalid, _ = P.pine_checks(pine, H.CONFIG, H.WIN_START, H.WIN_END)
        self.assertEqual(invalid, [])
        late = next(row for row in rows if row.name == "POSITION dong sau auditTo")
        self.assertEqual(late.status, "INFO")
        self.assertIn("1 POSITION", late.detail)

    def test_summary_counters_map_to_distinct_pine_records(self):
        k1, k2 = H.ms(3, 10), H.ms(3, 15)
        lines = H.pine_complete([
            H.pine_order_line(k1), H.pine_fill_line(k1, fill_delta=0.02),
            H.pine_order_line(k2), H.pine_no_fill_line(k2),
            "QTY_MISMATCH,5979000,2.0,1.99",
            f"AUDIT2,SIZE_REJECT,{k1},1,0.00,10.00,50.00",
        ])
        path = tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n", suffix=".txt", delete=False)
        self.addCleanup(lambda: Path(path.name).unlink(missing_ok=True))
        path.write("\n".join(lines))
        path.close()
        pine = P.load_pine(path.name)
        self.assertEqual(pine.invalid, [])
        summary = pine.summaries[0]
        self.assertEqual(summary["rejectedOrders"], 1)
        self.assertEqual(summary["fillMismatches"], 1)
        self.assertEqual(summary["qtyMismatches"], 1)
        self.assertEqual(len(pine.refs["NO_FILL"]), 1)
        self.assertEqual(len(pine.refs["SIZE_REJECT"]), 1)
        self.assertEqual(len(pine.refs["QTY_MISMATCH"]), 1)
        P.attach_pine(pine, H.CONFIG)
        rows, invalid, _ = P.pine_checks(pine, H.CONFIG, H.WIN_START, H.WIN_END)
        self.assertEqual(invalid, [])
        by_name = {row.name: row for row in rows}
        self.assertEqual(by_name["SUMMARY.rejectedOrders ↔ NO_FILL"].status, "INFO")
        self.assertEqual(by_name["SUMMARY.fillMismatches / FILL delta"].status, "INFO")
        self.assertEqual(by_name["SUMMARY.qtyMismatches ↔ QTY_MISMATCH"].status, "INFO")
        self.assertEqual(by_name["SIZE_REJECT record"].status, "INFO")
        self.assertIn("khong gan vao", by_name["SIZE_REJECT record"].detail)


EA_CONTRACT_HEADERS = {
    "META": ["key", "value"],
    "BAR": ["bar_open_server", "bar_close_utc_ms", "open", "high", "low", "close", "ema_fast", "ema_slow",
            "ema_trend", "atr", "chop", "cross_up", "cross_dn", "prev_x", "session_ok", "spread_pts"],
    "CANDIDATE": ["signal_close_utc_ms", "bar_open_server", "dir", "result", "reasons", "close", "ema_fast",
                  "ema_slow", "atr", "chop", "sep_atr", "risk_atr", "ext_atr", "prev_x", "spread_pts"],
    "SIGNAL": ["signal_close_utc_ms", "bar_open_server", "signal_close_server", "signal_close_vn", "dir", "mode",
               "signal_close_price", "entry_expected", "entry_sim", "sl_initial", "tp1_expected", "tp2_expected",
               "risk_px", "qty_total_tv", "qty_tp1_tv", "qty_run_tv", "budget_tv", "risk_cash_tv", "unit_risk_tv",
               "zone_level", "atr", "ema_fast", "ema_slow", "spread_pts", "mt5_size_check"],
    "LEG": ["signal_close_utc_ms", "leg", "event_bar_close_utc_ms", "why", "fill", "leg_R", "expected_level", "fill_kind"],
    "SLMOVE": ["signal_close_utc_ms", "event_bar_close_utc_ms", "old_sl", "new_sl", "ext_extreme"],
    "POSITION": ["signal_close_utc_ms", "dir", "mode", "entry_sim", "sl_initial", "sl_final", "tp1_expected",
                 "tp1_post_fill", "tp1_fill", "tp2_expected", "tp2_post_fill", "tp2_fill", "tp1_hit", "part_why",
                 "run_why", "exit_bar_close_utc_ms", "R", "pnl_tv", "equity_tv"],
    "SIZE_REJECT": ["event_bar_close_utc_ms", "dir", "qty_tv", "dist_px", "budget_tv", "reason"],
    "SUMMARY": ["positions", "win", "loss", "be", "winrate_pct", "sumR", "net_tv", "equity_tv", "spread_n",
                "spread_median_pts", "spread_min_pts", "spread_max_pts", "spread_unit", "end_state", "stop_reason",
                "first_processed_bar_utc_ms", "last_processed_bar_utc_ms", "processed_bars", "skipped_bars",
                "process_resets", "data_gap_bars", "max_data_gap_sec", "data_missing_events", "write_errors",
                "run_complete", "incomplete_reason"],
}


class TestCrossContractAndEaReadiness(unittest.TestCase):
    def _ea(self, kinds=None, meta=None, bars=None, summary=None):
        with tempfile.TemporaryDirectory() as directory:
            H.write_ea(directory, kinds or H.ea_kinds(meta=meta, bars=bars, summary=summary))
            paths = P.discover_ea_files(directory, None)
            return P.load_ea(paths, H.CONFIG, None)[0]

    def test_ea_11_nine_kinds_and_headers_match_contract(self):
        self.assertEqual(["META", "BAR", "CANDIDATE", "SIGNAL", "LEG", "SLMOVE", "POSITION", "SIZE_REJECT", "SUMMARY"],
                         list(EA_CONTRACT_HEADERS))
        self.assertEqual(EA_HEADERS, EA_CONTRACT_HEADERS)

    def test_actual_pr1_fixture_cross_checks_values_against_ea_meta(self):
        pine = P.load_pine(str(PR1_FIXTURE))
        # Pine input is the exact fixture from PR #1; the EA META is generated
        # from EA 1.1's declared keys with matching SYNTHETIC values.
        ea = self._ea()
        rows, invalid, unverified = P.cross_contract_checks(pine, ea, H.CONFIG)
        self.assertEqual(invalid, [])
        by_name = {row.name: row for row in rows}
        for name in ("CONFIG_ID Pine/EA", "symbol compatibility", "timeframe compatibility", "EA PAPER Strategy Tester",
                     "TV tick size", "TV quantity step", "TV point value", "FX rate", "initial capital",
                     "risk percentage", "slippage ticks", "slippage price"):
            self.assertEqual(by_name[name].status, "OK", name)
        self.assertEqual(by_name["feed identity"].status, "UNVERIFIED")
        self.assertTrue(any("feed identity" in message for message in unverified))

    def test_incompatible_tv_settings_are_unverified_with_actual_values(self):
        pine = P.load_pine(str(PR1_FIXTURE))
        ea = self._ea(meta=H.ea_meta(overrides={"tv_tick_size": "0.02", "risk_pct": "0.80"}))
        rows, invalid, unverified = P.cross_contract_checks(pine, ea, H.CONFIG)
        self.assertEqual(invalid, [])
        by_name = {row.name: row for row in rows}
        self.assertEqual(by_name["TV tick size"].status, "UNVERIFIED")
        self.assertEqual(by_name["risk percentage"].status, "UNVERIFIED")
        self.assertTrue(unverified)

        # Pine META has no FX field, so USD's implied 1.0 must not mask ORDER.FXRate.
        pine.orders[0].vals["fx_rate"] = 1.5
        fx_rows, fx_invalid, fx_unverified = P.cross_contract_checks(pine, self._ea(), H.CONFIG)
        self.assertEqual(fx_invalid, [])
        self.assertTrue(fx_unverified)
        self.assertTrue(all(row.status == "UNVERIFIED" for row in fx_rows if row.name == "FX rate"))

    def test_ea_spread_count_must_match_bar_count_but_is_not_syntax_invalid(self):
        ea = self._ea(summary=H.ea_summary(n_bars=3))
        rows, invalid, unverified = P.ea_checks(ea, H.CONFIG, H.WIN_START, H.WIN_END)
        self.assertEqual(invalid, [])
        row = next(x for x in rows if x.name == "SUMMARY spread sample count vs BAR")
        self.assertEqual(row.status, "UNVERIFIED")
        self.assertIn("BAR rows=2", row.detail)
        self.assertTrue(unverified)

    def test_open_position_at_stop_and_warmup_gaps_are_unverified(self):
        ea = self._ea(summary=H.ea_summary(end_state="OPEN_AT_STOP"),
                      meta=H.ea_meta(drop=("warmup_status", "warmup_received_bars")))
        rows, invalid, unverified = P.ea_checks(ea, H.CONFIG, H.WIN_START, H.WIN_END)
        self.assertEqual(invalid, [])
        by_name = {x.name: x for x in rows}
        self.assertEqual(by_name["SUMMARY end state"].status, "UNVERIFIED")
        self.assertEqual(by_name["META warmup/start-state evidence"].status, "UNVERIFIED")
        self.assertTrue(unverified)

    def test_warmup_and_start_state_are_reported_from_meta(self):
        ea = self._ea()
        rows, invalid, _ = P.ea_checks(ea, H.CONFIG, H.WIN_START, H.WIN_END)
        self.assertEqual(invalid, [])
        row = next(x for x in rows if x.name == "META warmup/start-state evidence")
        self.assertEqual(row.status, "INFO")
        self.assertIn("received=1500/1500", row.detail)
        self.assertIn("EA start FLAT", row.detail)

    def test_long_bar_gap_is_reported_as_info_not_a_market_closed_error(self):
        bars = [H.ea_bar(H.WIN_START), H.ea_bar(H.WIN_END - H.M5)]
        ea = self._ea(bars=bars, summary=H.ea_summary(n_bars=2, data_gap_bars=1))
        rows, invalid, _ = P.ea_checks(ea, H.CONFIG, H.WIN_START, H.WIN_END)
        self.assertEqual(invalid, [])
        gap = next(x for x in rows if x.name == "BAR gap > 1 M5")
        self.assertEqual(gap.status, "INFO")
        self.assertIn("khong phai loi", gap.detail)


class TestFeedCompare(unittest.TestCase):
    @staticmethod
    def _bars(start: int | None = None, count: int = 70) -> list[FC.Bar]:
        start = H.WIN_START if start is None else start
        closes = [100.0] * 25 + [100.0 + i for i in range(25)] + [150.0 - i * 1.5 for i in range(20)]
        bars = []
        for i, close in enumerate(closes[:count]):
            bars.append(FC.Bar(start + i * H.M5, close, close + 0.5, close - 0.5, close))
        return bars

    def _write_ea_bar(self, path: Path, bars: list[FC.Bar]):
        with path.open("w", encoding="ascii", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\r\n")
            writer.writerow(["config_id", "run_id"] + P.EA_HEADERS["BAR"])
            for b in bars:
                writer.writerow([H.CONFIG, H.RUN, "2026.11.01 00:00", b.close_ms, b.open, b.high, b.low, b.close,
                                 max(b.close, 1), max(b.close, 1), "NA", "NA", "NA", "0", "0", "0", "1", "25"])

    def test_exact_feed_match_reports_ohlc_indicators_and_same_crosses(self):
        bars = self._bars()
        report = FC.compare_feeds(bars, bars, synthetic=True)
        self.assertEqual(report["status"], "SYNTHETIC")
        self.assertEqual(report["counts"]["matched"], len(bars))
        self.assertEqual(report["ohlc_abs_price_difference"]["all_ohlc"]["median"], 0)
        self.assertEqual(report["ohlc_abs_price_difference"]["all_ohlc"]["p95"], 0)
        self.assertEqual(report["crosses"]["same_time_same_direction"], report["crosses"]["tradingview"])
        self.assertEqual(report["indicator_abs_differences"]["atr14"]["median"], 0)

    def test_missing_bar_is_counted_and_not_filled_or_shifted(self):
        tv, ea = self._bars(), self._bars()
        ea.pop(20)
        report = FC.compare_feeds(tv, ea)
        self.assertEqual(report["counts"]["tv_only"], 1)
        self.assertEqual(report["counts"]["mt5_only"], 0)
        self.assertEqual(report["missing_candles"]["tv_only_count"], 1)

    def test_timezone_shift_is_only_a_candidate_and_never_auto_applied(self):
        tv = self._bars(start=H.WIN_START + 7 * 60 * 60 * 1000)
        ea = self._bars()
        report = FC.compare_feeds(tv, ea)
        self.assertEqual(report["counts"]["matched"], 0)
        offsets = report["timezone_suspicion"]["candidate_offsets_only"]
        self.assertIn({"shift_tv_minutes": -420, "matched_bars": len(ea)}, offsets)
        self.assertIn("no timestamp shift is applied", report["timezone_suspicion"]["interpretation"])

    def test_tv_open_timestamp_is_normalized_to_close_and_naive_needs_timezone(self):
        with tempfile.TemporaryDirectory() as directory:
            tv_path = Path(directory) / "tv.csv"
            tv_path.write_text("time,open,high,low,close\n2026-11-03 17:00:00,1,2,0.5,1.5\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "requires --tv-timezone"):
                FC.load_tv_bars(str(tv_path), time_is="open")
            bars = FC.load_tv_bars(str(tv_path), time_is="open", utc_offset_hours=7)
            expected = int(dt.datetime(2026, 11, 3, 10, 5, tzinfo=dt.timezone.utc).timestamp() * 1000)
            self.assertEqual(bars[0].close_ms, expected)

    def test_ea_bar_parser_validates_contract_and_run_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bar.csv"
            bars = self._bars(count=20)
            self._write_ea_bar(path, bars)
            loaded, identity = FC.load_ea_bars(str(path))
            self.assertEqual(len(loaded), 20)
            self.assertEqual(identity, {"config_id": H.CONFIG, "run_id": H.RUN})


if __name__ == "__main__":
    unittest.main()
