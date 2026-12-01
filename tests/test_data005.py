"""GD0-DATA-005 synthetic regression tests; no real market or user evidence."""
from __future__ import annotations

import csv
import contextlib
import datetime as dt
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parity_helpers as H  # noqa: E402
from parity_helpers import P  # noqa: E402

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import feed_compare as FC  # noqa: E402
import feed_inspector as FI  # noqa: E402
import tick_inventory as TI  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "synthetic"
AUDIT_FROM = "2026-11-01T17:00:00Z"
AUDIT_TO = "2026-11-27T17:00:00Z"


def _temp_path(prefix: str, suffix: str) -> Path:
    fd, name = tempfile.mkstemp(prefix=prefix, suffix=suffix)
    os.close(fd)
    return Path(name)


class TestTradingViewCsvCompatibility(unittest.TestCase):
    def test_vietnamese_and_english_csv_headers_handle_bom_quotes_commas_and_newlines(self):
        for name in ("pine_tv_csv_vi_SYNTHETIC.csv", "pine_tv_csv_en_SYNTHETIC.csv"):
            with self.subTest(name=name):
                pine = P.load_pine(str(FIXTURES / name))
                self.assertEqual(pine.invalid, [])
                self.assertEqual(pine.meta["CONFIG_ID"], H.CONFIG)
                self.assertEqual(pine.orders[0].key, H.ms(3, 10))
                self.assertNotEqual(pine.orders[0].key, int(dt.datetime(2099, 1, 1, tzinfo=dt.timezone.utc).timestamp() * 1000))
                self.assertGreater(pine.audit_lines, 10)
        legacy = P.load_pine(str(FIXTURES / "pine_audit_v31_legacy_SYNTHETIC.log"))
        self.assertEqual(legacy.version, "3.1")
        self.assertGreater(len(legacy.orders), 0)
        self.assertNotIn("CONFIG_ID", legacy.meta)

    def test_bad_tradingview_csv_schema_and_quoting_are_explicit_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            bad_schema = Path(directory) / "bad.csv"
            bad_schema.write_text("Date,Value\n2099-01-01,x\n", encoding="utf-8")
            parsed = P.load_pine(str(bad_schema))
            self.assertTrue(any("TradingView CSV schema" in item.reason for item in parsed.invalid))

            bad_quote = Path(directory) / "quote.csv"
            bad_quote.write_text('Date,Message\n2026-01-01,"AUDIT2,META\n', encoding="utf-8")
            parsed_quote = P.load_pine(str(bad_quote))
            self.assertTrue(any("malformed/quoting" in item.reason.lower() for item in parsed_quote.invalid))

    def test_config_id_is_not_inferred_from_filename(self):
        from parity_pine import load_pine

        name = Path(tempfile.gettempdir()) / "V31-A-20990101_CONFIG_ID_FROM_NAME_SYNTHETIC.csv"
        try:
            with name.open("w", encoding="utf-8-sig", newline="") as fh:
                writer = csv.writer(fh)
                writer.writerow(["Date", "Message"])
                for message in [H.pine_meta_line(config=None), H.pine_order_line(H.ms(3, 10)),
                                H.pine_research_line(), H.pine_summary_line(1, 0)]:
                    writer.writerow(["2099-01-01T00:00:00Z", message])
            parsed = load_pine(str(name))
            self.assertNotIn("CONFIG_ID", parsed.meta)
            self.assertEqual(parsed.meta.get("CONFIG_ID"), None)
        finally:
            name.unlink(missing_ok=True)

    def test_diag_and_unknown_audit2_kinds_are_preserved_as_unverified(self):
        from parity_pine import load_pine

        path = Path(tempfile.gettempdir()) / "synthetic_unknown_audit2_GD0_DATA_005.txt"
        try:
            path.write_text("\n".join([
                H.pine_meta_line(), "AUDIT2,DIAG,synthetic,comma,payload",
                "AUDIT2,FUTURE_KIND,synthetic,payload", H.pine_research_line(), H.pine_summary_line(0, 0), "",
            ]), encoding="utf-8")
            parsed = load_pine(str(path))
            self.assertEqual(len(parsed.diagnostic_records), 1)
            self.assertEqual(parsed.other_kinds["FUTURE_KIND"], 1)
            self.assertTrue(any("DIAG" in item and "contract" in item for item in parsed.unverified))
            self.assertTrue(any("FUTURE_KIND" in item for item in parsed.unverified))
        finally:
            path.unlink(missing_ok=True)


class TestSpreadVerification(unittest.TestCase):
    def _run(self, ea, *, spread_path=None, spread_source=None):
        pine_path = _temp_path("pine_synthetic_", ".log")
        ea_dir = Path(tempfile.mkdtemp(prefix="ea_synthetic_"))
        pine_path.write_text("\n".join(H.pine_complete([H.pine_order_line(H.ms(3, 10), sl=H.SL)]) + [""]), encoding="utf-8")
        try:
            H.write_ea(str(ea_dir), ea)
            return P.analyse(
                config_id=H.CONFIG, pine_path=str(pine_path), ea_paths=P.discover_ea_files(str(ea_dir), None),
                ea_run=None, start=str(H.WIN_START), end=str(H.WIN_END),
                spread_evidence_path=str(spread_path) if spread_path else None,
                spread_evidence_source=spread_source,
                spread_evidence_independent=bool(spread_path),
            )
        finally:
            pine_path.unlink(missing_ok=True)
            import shutil
            shutil.rmtree(ea_dir, ignore_errors=True)

    def test_zero_missing_invalid_and_unverified_spreads_cannot_verify_price_tolerance(self):
        key = H.ms(3, 10)
        zero_bars = H.default_bars(spread=0)
        zero = self._run(H.ea_kinds(sig=[H.ea_signal(key)], bars=zero_bars,
                                   summary=H.ea_summary(median="0", mn="0", mx="0")))
        self.assertIsNone(zero.median_spread)
        self.assertIsNone(zero.tolerance)
        self.assertFalse(zero.tolerance_verified)
        self.assertIn("median spread bang 0", zero.tolerance_status)
        self.assertNotEqual(zero.verdict_code, P.V_MET)

        missing = self._run(H.ea_kinds(sig=[H.ea_signal(key)], bars=[]))
        self.assertIsNone(missing.tolerance)
        self.assertFalse(missing.tolerance_verified)

        bad_bars = H.default_bars()
        bad_bars[0][15] = "-1"
        invalid = self._run(H.ea_kinds(sig=[H.ea_signal(key)], bars=bad_bars))
        self.assertTrue(any("spread_pts" in item.reason for item in invalid.invalid))
        self.assertNotEqual(invalid.verdict_code, P.V_MET)

        unverified = self._run(H.ea_kinds(sig=[H.ea_signal(key)]))
        self.assertAlmostEqual(unverified.tolerance, 0.125)
        self.assertFalse(unverified.tolerance_verified)
        self.assertIn("EA BAR", unverified.tolerance_source)
        self.assertIn("UNVERIFIED", unverified.tolerance_status)
        self.assertEqual(unverified.levels["sl_initial"]["exceed"], 0)
        self.assertNotEqual(unverified.verdict_code, P.V_MET)
        rows = P.cls_rows(unverified)
        signal_row = next(row for row in rows if row.get("classification") == P.MATCHED)
        self.assertEqual(signal_row["tolerance_verification"], "PROVISIONAL_UNVERIFIED")
        self.assertEqual(signal_row["sl_initial_status"], "WITHIN_TOL_PROVISIONAL")

    def test_operator_attestation_does_not_prove_provenance_or_coverage(self):
        key = H.ms(3, 10)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "independent_spread_SYNTHETIC.csv"
            with path.open("w", encoding="utf-8", newline="") as fh:
                writer = csv.writer(fh)
                writer.writerow(["timestamp_utc_ms", "bid", "ask"])
                writer.writerow([H.WIN_START, "4000.00", "4000.20"])
                writer.writerow([H.WIN_END - H.M5, "4000.00", "4000.40"])
            provisional = self._run(H.ea_kinds(sig=[H.ea_signal(key)]), spread_path=path,
                                    spread_source="SYNTHETIC independent quote export")
            self.assertFalse(provisional.tolerance_verified)
            self.assertEqual(provisional.tolerance_source, "SYNTHETIC independent quote export")
            self.assertAlmostEqual(provisional.median_spread, 0.30)
            self.assertAlmostEqual(provisional.tolerance, 0.15)
            self.assertIn("UNVERIFIED", provisional.tolerance_status)
            self.assertIn("PASS:", provisional.spread_structural_status)
            self.assertIn("OPERATOR_DECLARED", provisional.spread_provenance_status)
            self.assertIn("NOT_ESTABLISHED", provisional.spread_coverage_status)
            self.assertEqual(provisional.spread_sample_count, 2)
            provisional_row = next(row for row in P.cls_rows(provisional) if row.get("classification") == P.MATCHED)
            self.assertEqual(provisional_row["tolerance_verification"], "PROVISIONAL_UNVERIFIED")
            self.assertEqual(provisional_row["sl_initial_status"], "WITHIN_TOL_PROVISIONAL")
            self.assertNotEqual(provisional.verdict_code, P.V_MET)

            zero_path = Path(directory) / "zero_SYNTHETIC.csv"
            zero_path.write_text(f"timestamp_utc_ms,bid,ask\n{H.WIN_START},4000,4000\n", encoding="utf-8")
            zero = self._run(H.ea_kinds(sig=[H.ea_signal(key)]), spread_path=zero_path,
                             spread_source="SYNTHETIC independent quote export")
            self.assertFalse(zero.tolerance_verified)
            self.assertAlmostEqual(zero.median_spread, 0.25)  # EA BAR remains diagnostic only.
            self.assertIn("provisional diagnostic only", zero.tolerance_status)
            self.assertIn("diagnostic only", zero.tolerance_source)
            self.assertNotEqual(zero.verdict_code, P.V_MET)

            tiny_path = Path(directory) / "tiny_SYNTHETIC.csv"
            tiny_path.write_text(f"timestamp_utc_ms,bid,ask\n{H.WIN_START},5e-324,1e-323\n",
                                 encoding="utf-8")
            tiny = self._run(H.ea_kinds(sig=[H.ea_signal(key)]), spread_path=tiny_path,
                             spread_source="SYNTHETIC independent quote export")
            self.assertIsNone(tiny.tolerance)  # half of a subnormal median underflows to zero.
            self.assertFalse(tiny.tolerance_verified)
            self.assertIn("derived price tolerance is zero", tiny.tolerance_status)

    def test_spread_quote_median_uses_bounded_reservoir_and_reports_window_coverage_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "quotes_SYNTHETIC.csv"
            with path.open("w", encoding="utf-8", newline="") as fh:
                writer = csv.writer(fh)
                writer.writerow(["timestamp_utc_ms", "bid", "ask"])
                for index in range(25):
                    writer.writerow([H.WIN_START + index, 4000, 4000 + (index + 1) / 100])
                writer.writerow([H.WIN_END + 1, 4000, 4000.2])
            samples = P.load_spread_samples(str(path), "SYNTHETIC source", H.WIN_START, H.WIN_END,
                                            reservoir_size=4)
        self.assertEqual(samples.sample_count, 25)
        self.assertEqual(samples.first_utc_ms, H.WIN_START)
        self.assertEqual(samples.last_utc_ms, H.WIN_START + 24)
        self.assertIn("Algorithm-R reservoir", samples.structural_status)
        self.assertIn("25 in audit window; 1 outside", samples.structural_status)

    def test_invalid_independent_spread_samples_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid_SYNTHETIC.csv"
            path.write_text(f"timestamp_utc_ms,bid,ask\n{H.WIN_START},4000.20,4000.00\n", encoding="utf-8")
            analysis = self._run(H.ea_kinds(), spread_path=path, spread_source="SYNTHETIC independent source")
        self.assertFalse(analysis.tolerance_verified)
        self.assertIn("FAIL", analysis.spread_structural_status)
        self.assertIn("UNVERIFIED", analysis.tolerance_status)
        self.assertEqual(analysis.verdict_code, P.V_UNVERIFIED)


class TestStreamingTickInventory(unittest.TestCase):
    def test_streaming_counts_duplicates_reversals_spreads_invalids_and_declared_closures(self):
        source = FIXTURES / "tick_inventory_SYNTHETIC.csv"
        before = source.read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            closure_path = Path(directory) / "closures_SYNTHETIC.csv"
            closure_start = int(dt.datetime(2026, 11, 1, 17, 0, tzinfo=dt.timezone.utc).timestamp() * 1000)
            closure_end = int(dt.datetime(2026, 11, 1, 17, 10, tzinfo=dt.timezone.utc).timestamp() * 1000)
            closure_path.write_text(
                f"start_utc_ms,end_utc_ms,description\n{closure_start},{closure_end},SYNTHETIC closed session\n",
                encoding="utf-8",
            )
            report = TI.inventory(
                path=str(source), timestamp_column="time", bid_column="bid", ask_column="ask",
                timezone_name="UTC", audit_from="2026-11-01T17:00:00Z", audit_to="2026-11-01T17:11:00Z",
                gap_threshold_seconds=2, chunk_records=1, reservoir_size=3,
                temp_dir=directory, market_closures_csv=str(closure_path),
            )
        self.assertEqual(report["total_tick_count"], 8)
        self.assertEqual(report["timestamp_count"], 7)
        self.assertEqual(report["audit_tick_count"], 7)
        self.assertEqual(report["exact_duplicate_count"], 1)
        self.assertEqual(report["timestamp_reversal_count"], 1)
        self.assertEqual(report["bid_ask_valid_count"], 6)
        self.assertEqual(report["negative_spread_count"], 1)
        self.assertEqual(report["zero_spread_count"], 2)
        self.assertEqual(report["missing_or_invalid_sample_count"], 2)
        self.assertEqual(report["gap_stats"]["count_over_threshold"], 2)
        self.assertEqual(report["gap_stats"]["declared_market_closure_count"], 1)
        self.assertEqual(report["gap_stats"]["closure_overlap_and_unverified_count"], 1)
        self.assertIn("approximate deterministic Algorithm-R", report["spread_stats"]["percentile_method"])
        self.assertGreater(report["spread_stats"]["sample_size"], 0)
        self.assertTrue(report["real_data_qualification"].startswith("NOT_PERFORMED"))
        self.assertEqual(source.read_bytes(), before)  # utility does not modify raw input.

    def test_full_period_and_audit_window_spread_statistics_are_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "three_days_SYNTHETIC.csv"
            path.write_text(
                "time,bid,ask\n"
                "2026-11-01T12:00:00Z,100,101\n"
                "2026-11-02T12:00:00Z,100,100.1\n"
                "2026-11-03T12:00:00Z,100,102\n",
                encoding="utf-8",
            )
            report = TI.inventory(
                path=str(path), timestamp_column="time", bid_column="bid", ask_column="ask",
                timezone_name="UTC", audit_from="2026-11-02T00:00:00Z", audit_to="2026-11-03T00:00:00Z",
                gap_threshold_seconds=86_400, reservoir_size=10,
            )
        full_stats = report["full_period_spread_stats"]
        audit_stats = report["audit_window_spread_stats"]
        self.assertAlmostEqual(full_stats["median"], 1.0)
        self.assertAlmostEqual(audit_stats["median"], 0.1)
        self.assertEqual(audit_stats["total_samples"], 1)
        self.assertEqual(audit_stats["valid_quote_samples"], 1)
        self.assertEqual(audit_stats["sample_count"], 1)
        self.assertEqual(audit_stats["actual_sample_size"], 1)
        self.assertEqual(full_stats["valid_quote_samples"], 3)
        self.assertEqual(full_stats["positive_spread_count"], 3)
        self.assertEqual(full_stats["spread_evidence_eligible"]["sample_count"], 3)
        self.assertEqual(audit_stats["spread_evidence_eligible"]["sample_count"], 1)
        self.assertEqual(full_stats["reservoir_capacity"], 10)
        self.assertEqual(full_stats["actual_sample_size"], 3)
        self.assertIn("exact", full_stats["quantile_method"])
        self.assertEqual(full_stats["spread_evidence_eligible"]["formal_verification"],
                         "NOT_ESTABLISHED_BY_INVENTORY")
        self.assertIn("4 * reservoir_size", report["memory_complexity"]["spread_quantiles"])

    def _run_tick_cli(self, args: list[str]) -> int:
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            return TI.main(args)

    def test_json_output_collision_with_raw_input_fails_before_read_and_preserves_sha256(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory) / "raw_SYNTHETIC.csv"
            raw.write_text("time,bid,ask\n2026-01-01T00:00:00Z,100,100.1\n", encoding="utf-8")
            before = hashlib.sha256(raw.read_bytes()).hexdigest()
            code = self._run_tick_cli([
                "--input", str(raw), "--timestamp-column", "time", "--bid-column", "bid", "--ask-column", "ask",
                "--timezone", "UTC", "--gap-threshold-seconds", "10", "--out", str(raw),
            ])
            self.assertEqual(code, 2)
            self.assertEqual(hashlib.sha256(raw.read_bytes()).hexdigest(), before)

    def test_daily_output_collision_with_market_closure_input_preserves_both_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory) / "raw_SYNTHETIC.csv"
            closures = Path(directory) / "closures_SYNTHETIC.csv"
            raw.write_text("time,bid,ask\n2026-01-01T00:00:00Z,100,100.1\n", encoding="utf-8")
            closures.write_text("start_utc_ms,end_utc_ms,description\n0,1,SYNTHETIC\n", encoding="utf-8")
            raw_before = hashlib.sha256(raw.read_bytes()).hexdigest()
            closure_before = hashlib.sha256(closures.read_bytes()).hexdigest()
            code = self._run_tick_cli([
                "--input", str(raw), "--timestamp-column", "time", "--bid-column", "bid", "--ask-column", "ask",
                "--timezone", "UTC", "--gap-threshold-seconds", "10", "--market-closures-csv", str(closures),
                "--daily-output-csv", str(closures),
            ])
            self.assertEqual(code, 2)
            self.assertEqual(hashlib.sha256(raw.read_bytes()).hexdigest(), raw_before)
            self.assertEqual(hashlib.sha256(closures.read_bytes()).hexdigest(), closure_before)

    def test_json_and_daily_outputs_cannot_collide_or_overwrite_existing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory) / "raw_SYNTHETIC.csv"
            output = Path(directory) / "report_SYNTHETIC.json"
            raw.write_text("time,bid,ask\n2026-01-01T00:00:00Z,100,100.1\n", encoding="utf-8")
            raw_before = hashlib.sha256(raw.read_bytes()).hexdigest()
            base_args = [
                "--input", str(raw), "--timestamp-column", "time", "--bid-column", "bid", "--ask-column", "ask",
                "--timezone", "UTC", "--gap-threshold-seconds", "10",
            ]
            code = self._run_tick_cli(base_args + ["--out", str(output), "--daily-output-csv", str(output)])
            self.assertEqual(code, 2)
            self.assertFalse(output.exists())
            self.assertEqual(hashlib.sha256(raw.read_bytes()).hexdigest(), raw_before)

            output.write_text("pre-existing synthetic output\n", encoding="utf-8")
            output_before = hashlib.sha256(output.read_bytes()).hexdigest()
            code = self._run_tick_cli(base_args + ["--out", str(output)])
            self.assertEqual(code, 2)
            self.assertEqual(hashlib.sha256(output.read_bytes()).hexdigest(), output_before)
            self.assertEqual(hashlib.sha256(raw.read_bytes()).hexdigest(), raw_before)

    def test_output_path_aliases_cover_relative_absolute_symlink_hardlink_and_windows_case(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root / "raw_SYNTHETIC.csv"
            raw.write_text("time,bid,ask\n2026-01-01T00:00:00Z,100,100.1\n", encoding="utf-8")
            before = hashlib.sha256(raw.read_bytes()).hexdigest()
            relative = raw.relative_to(root)
            cwd = Path.cwd()
            try:
                os.chdir(root)
                with self.assertRaisesRegex(P.InvalidData, "collides with an input"):
                    TI.validate_output_paths([str(relative)], [str(raw)])
            finally:
                os.chdir(cwd)

            hardlink = root / "hardlink_SYNTHETIC.csv"
            os.link(raw, hardlink)
            with self.assertRaisesRegex(P.InvalidData, "collides with an input"):
                TI.validate_output_paths([str(raw)], [str(hardlink)])
            symlink = root / "symlink_SYNTHETIC.csv"
            try:
                os.symlink(raw, symlink)
            except (OSError, NotImplementedError):
                symlink = None
            if symlink is not None:
                with self.assertRaisesRegex(P.InvalidData, "collides with an input"):
                    TI.validate_output_paths([str(raw)], [str(symlink)])
            if os.name == "nt":
                with self.assertRaisesRegex(P.InvalidData, "collides with an input"):
                    TI.validate_output_paths([str(raw)], [str(raw).swapcase()])
            self.assertEqual(hashlib.sha256(raw.read_bytes()).hexdigest(), before)

    def test_timezone_is_explicit_and_ambiguous_naive_times_are_invalid_samples(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ambiguous_SYNTHETIC.csv"
            path.write_text("time,bid,ask\n2026-11-01T01:30:00,100,100.1\n", encoding="utf-8")
            report = TI.inventory(path=str(path), timestamp_column="time", bid_column="bid", ask_column="ask",
                                  timezone_name="America/New_York", gap_threshold_seconds=5)
        self.assertEqual(report["timestamp_count"], 0)
        self.assertEqual(report["invalid_timestamp_count"], 1)
        self.assertEqual(report["timezone"], "America/New_York")

    def test_wrong_tick_schema_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "wrong_SYNTHETIC.csv"
            path.write_text("time,last\n2026-01-01T00:00:00Z,100\n", encoding="utf-8")
            with self.assertRaisesRegex(P.InvalidData, "thieu cot"):
                TI.inventory(path=str(path), timestamp_column="time", bid_column="bid", ask_column="ask",
                             timezone_name="UTC", gap_threshold_seconds=5)

    def test_external_sort_merges_many_runs_and_counts_exact_duplicates_with_bounded_reservoir(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "many_runs_SYNTHETIC.csv"
            start = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
            with path.open("w", encoding="utf-8", newline="") as fh:
                writer = csv.writer(fh)
                writer.writerow(["time", "bid", "ask"])
                for index in range(130):
                    stamp = start + dt.timedelta(seconds=index % 65)
                    writer.writerow([stamp.isoformat(), "100", "100.1"])
            report = TI.inventory(path=str(path), timestamp_column="time", bid_column="bid", ask_column="ask",
                                  timezone_name="UTC", gap_threshold_seconds=3600, chunk_records=1,
                                  reservoir_size=7, temp_dir=directory)
        self.assertEqual(report["total_tick_count"], 130)
        self.assertEqual(report["exact_duplicate_count"], 65)
        self.assertEqual(report["spread_stats"]["reservoir_capacity"], 7)
        self.assertEqual(report["spread_stats"]["sample_size"], 7)
        self.assertIn("approximate deterministic Algorithm-R", report["spread_stats"]["percentile_method"])
        self.assertEqual(report["daily_aggregation"]["distinct_local_day_count"], 1)

    def test_daily_aggregation_spills_to_sqlite_and_streams_full_csv_when_json_limit_is_small(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "many_days_SYNTHETIC.csv"
            daily_path = Path(directory) / "daily_SYNTHETIC.csv"
            start = dt.datetime(2010, 1, 1, tzinfo=dt.timezone.utc)
            with path.open("w", encoding="utf-8", newline="") as fh:
                writer = csv.writer(fh)
                writer.writerow(["time", "bid", "ask"])
                for index in range(2_050):
                    writer.writerow([(start + dt.timedelta(days=index)).isoformat(), "100", "100.1"])
            old_limit = TI.DAILY_REPORT_MEMORY_LIMIT
            TI.DAILY_REPORT_MEMORY_LIMIT = 100
            try:
                report = TI.inventory(path=str(path), timestamp_column="time", bid_column="bid", ask_column="ask",
                                      timezone_name="UTC", gap_threshold_seconds=1,
                                      chunk_records=256, reservoir_size=8, temp_dir=directory,
                                      daily_output_csv=str(daily_path))
            finally:
                TI.DAILY_REPORT_MEMORY_LIMIT = old_limit
            with daily_path.open("r", encoding="utf-8", newline="") as fh:
                daily_rows = list(csv.DictReader(fh))
        self.assertIsNone(report["tick_count_by_day"])
        self.assertEqual(report["daily_aggregation"]["distinct_local_day_count"], 2_050)
        self.assertEqual(report["daily_aggregation"]["json_day_detail_status"], "OMITTED_MEMORY_LIMIT")
        self.assertEqual(len(daily_rows), 2_050)
        self.assertEqual(sum(int(row["tick_count"]) for row in daily_rows), 2_050)


class TestFeedInspectorAdapter(unittest.TestCase):
    def _run_feed_cli(self, m5_path: Path, reference_option: str, reference_path: Path,
                      output_path: Path) -> tuple[int, str]:
        args = [
            "--m5-csv", str(m5_path), reference_option, str(reference_path),
            "--audit-from", "2026-11-01T17:00:00Z", "--audit-to", "2026-11-01T17:15:00Z",
            "--out", str(output_path),
        ]
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
            code = FI.main(args)
        return code, stderr.getvalue()

    def test_exact_utc_join_separates_coverage_from_ohlc_and_retains_status_records(self):
        source = FIXTURES / "feed_inspector_m5_SYNTHETIC.csv"
        data = FI.load_feed_inspector_m5(str(source))
        self.assertEqual(len(data.bars), 3)
        self.assertEqual(len(data.duplicate_keys), 1)
        self.assertTrue(any(issue["category"] == "QUERY_ERROR" for issue in data.issues))
        self.assertTrue(any(issue["category"] == "DST_AMBIGUOUS" for issue in data.issues))
        self.assertEqual(data.bar_metadata[1793552700000]["note"], 'quoted note, says "synthetic"')
        self.assertEqual(data.record_types["BAR"], 4)
        self.assertEqual(data.record_types["RUN_STATUS"], 1)
        self.assertEqual(data.record_types["FUTURE_ROW"], 1)

        ref = [
            FC.Bar(1793552700000, 100, 102, 99, 101),
            FC.Bar(1793553000000, 101, 103, 100, 101.5),
            FC.Bar(1793552100000, 99, 101, 98, 100),
        ]
        report = FI.compare_feed_inspector(data, ref, audit_from=AUDIT_FROM,
                                           audit_to="2026-11-01T17:15:00Z",
                                           warmup_from="2026-11-01T16:55:00Z", warmup_to=AUDIT_FROM)
        self.assertEqual(report["audit"]["exact_timestamp_matches"], 1)
        self.assertEqual(report["audit"]["missing_in_feed_inspector_count"], 1)
        self.assertEqual(report["audit"]["common_timestamp_feed_difference_count"], 1)
        self.assertEqual(report["warmup"]["missing_in_feed_inspector_count"], 1)
        self.assertIn("COVERAGE_DIFFERENCE", report["audit"]["missing_classification"])
        self.assertIn("NOT_EVALUATED", report["audit"]["market_session_coverage"])
        self.assertIn("not labeled lost data or market closures", report["audit"]["coverage_note"])
        self.assertEqual(report["qualification"], "UNVERIFIED")
        self.assertIn("QUERY_ERROR", report["issue_counts"])
        self.assertIn("DST_AMBIGUOUS", report["issue_counts"])
        self.assertIn("UNKNOWN_RECORD_TYPE", report["issue_counts"])
        self.assertIn("RUN_STATUS", report["issue_counts"])
        self.assertEqual(report["bar_record_count"], 4)
        self.assertEqual(report["parsed_bar_record_count"], 3)
        self.assertIn("no conversion from server time", report["utc_time_interpretation"])

    def test_actual_bar_utc_dot_timestamp_is_used_and_server_time_is_never_a_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bar_SYNTHETIC.csv"
            source.write_text(
                ",".join(FI.M5_HEADERS) + "\n"
                "BAR,2026.01.02 01:05:00,2026.01.01 23:05:00Z,2026.01.02 01:10:00,"
                "2026.01.01 23:10:00Z,100,102,99,101,10,0,20,synthetic\n",
                encoding="utf-8",
            )
            data = FI.load_feed_inspector_m5(str(source))
            self.assertEqual(len(data.bars), 1)
            self.assertEqual(data.bars[0].close_ms, 1767309000000)

            source.write_text(
                ",".join(FI.M5_HEADERS) + "\n"
                "BAR,2026.01.02 01:05:00,DST_AMBIGUOUS,2026.01.02 01:10:00,DST_AMBIGUOUS,"
                ",,,,,,,ambiguous synthetic\n",
                encoding="utf-8",
            )
            ambiguous = FI.load_feed_inspector_m5(str(source))
            self.assertEqual(ambiguous.bars, [])
            self.assertEqual([item["category"] for item in ambiguous.issues], ["DST_AMBIGUOUS"])

    def test_bad_schema_ohlc_and_csv_quoting_are_not_silently_accepted(self):
        with tempfile.TemporaryDirectory() as directory:
            wrong = Path(directory) / "wrong_SYNTHETIC.csv"
            wrong.write_text("record_type,note\nM5,synthetic\n", encoding="utf-8")
            with self.assertRaisesRegex(P.InvalidData, "schema mismatch"):
                FI.load_feed_inspector_m5(str(wrong))

            malformed = Path(directory) / "malformed_SYNTHETIC.csv"
            malformed.write_text(
                ",".join(FI.M5_HEADERS) + "\nM5,a,2026-11-01T17:00:00Z,b,2026-11-01T17:05:00Z,"
                '100,102,99,101,1,0,1,"note\n', encoding="utf-8",
            )
            with self.assertRaisesRegex(P.InvalidData, "quoting"):
                FI.load_feed_inspector_m5(str(malformed))

            bad_ohlc = Path(directory) / "bad_ohlc_SYNTHETIC.csv"
            bad_ohlc.write_text(
                ",".join(FI.M5_HEADERS) + "\nM5,a,2026-11-01T17:00:00Z,b,2026-11-01T17:05:00Z,"
                "100,99,98,101,1,0,1,synthetic\n", encoding="utf-8",
            )
            invalid_ohlc = FI.load_feed_inspector_m5(str(bad_ohlc))
            self.assertEqual(invalid_ohlc.bars, [])
            self.assertTrue(any(issue["category"] == "INVALID_OHLC" for issue in invalid_ohlc.issues))

    def test_f04_cli_refuses_out_overwriting_m5_input_before_read_and_preserves_sha256(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "feed_SYNTHETIC.csv"
            source.write_text("invalid synthetic source; must not be read\n", encoding="utf-8")
            before = hashlib.sha256(source.read_bytes()).hexdigest()
            code, stderr = self._run_feed_cli(
                source, "--reference-tv-csv", FIXTURES / "pine_tv_csv_en_SYNTHETIC.csv", source)
            self.assertEqual(code, 2)
            self.assertIn("collides with an input", stderr)
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), before)

    def test_f04_cli_protects_both_reference_input_types(self):
        m5_source = FIXTURES / "feed_inspector_m5_SYNTHETIC.csv"
        for option, fixture in (
            ("--reference-tv-csv", FIXTURES / "pine_tv_csv_en_SYNTHETIC.csv"),
            ("--reference-ea-bar", FIXTURES / "ea_csv_SYNTHETIC/EMA920_v11_V31-A-20261127_1793600000_BAR.csv"),
        ):
            with self.subTest(reference=option), tempfile.TemporaryDirectory() as directory:
                reference = Path(directory) / "reference_SYNTHETIC.csv"
                reference.write_bytes(fixture.read_bytes())
                before = hashlib.sha256(reference.read_bytes()).hexdigest()
                code, stderr = self._run_feed_cli(m5_source, option, reference, reference)
                self.assertEqual(code, 2)
                self.assertIn("collides with an input", stderr)
                self.assertEqual(hashlib.sha256(reference.read_bytes()).hexdigest(), before)

    def test_f04_cli_refuses_existing_output_without_changing_inputs_or_output(self):
        with tempfile.TemporaryDirectory() as directory:
            m5_source = Path(directory) / "feed_SYNTHETIC.csv"
            reference = Path(directory) / "reference_SYNTHETIC.csv"
            output = Path(directory) / "report_SYNTHETIC.json"
            m5_source.write_bytes((FIXTURES / "feed_inspector_m5_SYNTHETIC.csv").read_bytes())
            reference.write_bytes((FIXTURES / "pine_tv_csv_en_SYNTHETIC.csv").read_bytes())
            output.write_text("existing synthetic output\n", encoding="utf-8")
            hashes_before = [hashlib.sha256(p.read_bytes()).hexdigest() for p in (m5_source, reference, output)]
            code, stderr = self._run_feed_cli(m5_source, "--reference-tv-csv", reference, output)
            self.assertEqual(code, 2)
            self.assertIn("refusing to overwrite", stderr)
            self.assertEqual([hashlib.sha256(p.read_bytes()).hexdigest() for p in (m5_source, reference, output)],
                             hashes_before)

    def test_f04_cli_rejects_relative_hardlink_symlink_and_windows_case_aliases(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            m5_source = root / "feed_SYNTHETIC.csv"
            reference = root / "reference_SYNTHETIC.csv"
            m5_source.write_bytes((FIXTURES / "feed_inspector_m5_SYNTHETIC.csv").read_bytes())
            reference.write_bytes((FIXTURES / "pine_tv_csv_en_SYNTHETIC.csv").read_bytes())
            before = hashlib.sha256(m5_source.read_bytes()).hexdigest()
            cwd = Path.cwd()
            try:
                os.chdir(root)
                code, stderr = self._run_feed_cli(Path(m5_source.name), "--reference-tv-csv", reference, m5_source)
            finally:
                os.chdir(cwd)
            self.assertEqual(code, 2)
            self.assertIn("collides with an input", stderr)

            hardlink = root / "feed_hardlink_SYNTHETIC.csv"
            os.link(m5_source, hardlink)
            code, stderr = self._run_feed_cli(m5_source, "--reference-tv-csv", reference, hardlink)
            self.assertEqual(code, 2)
            self.assertIn("collides with an input", stderr)

            symlink = root / "feed_symlink_SYNTHETIC.csv"
            try:
                os.symlink(m5_source, symlink)
            except (OSError, NotImplementedError):
                symlink = None
            if symlink is not None:
                code, stderr = self._run_feed_cli(m5_source, "--reference-tv-csv", reference, symlink)
                self.assertEqual(code, 2)
                self.assertIn("collides with an input", stderr)
            if os.name == "nt":
                code, stderr = self._run_feed_cli(
                    m5_source, "--reference-tv-csv", reference, Path(str(m5_source).swapcase()))
                self.assertEqual(code, 2)
                self.assertIn("collides with an input", stderr)
            self.assertEqual(hashlib.sha256(m5_source.read_bytes()).hexdigest(), before)


class TestGateEvidenceSummary(unittest.TestCase):
    def test_report_keeps_all_gate_evidence_and_never_claims_gate_zero_pass(self):
        key = H.ms(3, 10)
        pine_path = _temp_path("gate_synthetic_", ".log")
        ea_dir = Path(tempfile.mkdtemp(prefix="gate_ea_synthetic_"))
        tick_path = _temp_path("tick_summary_SYNTHETIC_", ".json")
        try:
            pine_path.write_text("\n".join(H.pine_complete([H.pine_order_line(key)]) + [""]), encoding="utf-8")
            H.write_ea(str(ea_dir), H.ea_kinds(sig=[H.ea_signal(key)]))
            tick_path.write_text(json.dumps({
                "schema_version": 1,
                "audit_window": {"from_utc_ms": H.WIN_START, "to_utc_ms": H.WIN_END},
                "audit_tick_count": 17,
            }), encoding="utf-8")
            ana = P.analyse(
                config_id=H.CONFIG, pine_path=str(pine_path), ea_paths=P.discover_ea_files(str(ea_dir), None),
                ea_run=None, start=str(H.WIN_START), end=str(H.WIN_END), tick_inventory_path=str(tick_path),
            )
            report = Path(ea_dir) / "gate_SYNTHETIC.md"
            P.write_markdown(ana, str(report))
            text = report.read_text(encoding="utf-8")
            for label in ("Precision", "Recall", "Jaccard", "Matched / TV-only / EA-only",
                          "Absolute price differences", "Spread verification", "Spread structural validation",
                          "Spread provenance", "Spread coverage", "Warmup",
                          "State synchronization", "Export completeness", "Tick coverage"):
                self.assertIn(label, text)
            self.assertIn("audit ticks=17", text)
            self.assertIn("Gate 0: NOT CLAIMED", text)
            self.assertNotIn("Gate 0 PASS", text)
            self.assertFalse(ana.tolerance_verified)
        finally:
            pine_path.unlink(missing_ok=True)
            tick_path.unlink(missing_ok=True)
            import shutil
            shutil.rmtree(ea_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
