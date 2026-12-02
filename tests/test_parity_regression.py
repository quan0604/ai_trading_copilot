"""Regression test cho GD0-DATA-002 R2: D01 (Pine v3.1.1), D02 (trung lap), D03 (day du),
D04 (ngu nghia gia), D05 (kiem tra so/CSV EA). Du lieu SYNTHETIC, tao trong thu muc tam.

Chay: python -m unittest discover -s tests -v
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parity_helpers as H  # noqa: E402
from parity_helpers import P, ParityTestBase, ea_invalid, pine_invalid, ms  # noqa: E402

K = ms(3, 10)
SIG_KEYS = (K,)


def _ea_dir(tmp: str) -> str:
    return os.path.join(tmp, "ea")


# ----------------------------------------------------------------------------
# D01: Pine v3.1.1 (META 18, POSITION 32, CONFIG_ID, mot META, khong tron A/B, cua so audit, legacy)
# ----------------------------------------------------------------------------

class TestPineContract(ParityTestBase):
    def _trade(self, key: int = K, config: str | None = H.CONFIG):
        return [H.pine_order_line(key), H.pine_fill_line(key),
                H.pine_leg_line(key, "TP1", "TP1", H.TP1, idx=1),
                H.pine_leg_line(key, "RUN", "TP2", H.TP2, idx=2),
                H.pine_position_line(key, tp1_hit=True, config=config)]

    def test_r01_valid_v311_meta_and_position_accepted(self):
        ana = self.run_case(H.pine_complete(self._trade()), H.ea_kinds(sig=[H.ea_signal(K)]))
        self.assertEqual(pine_invalid(ana), [])
        self.assertEqual(ana.counts[P.MATCHED], 1)

    def test_preset_c_cli_matches_only_when_id_agrees(self):
        config_c = "V31-C-20261202"
        ea_dir = _ea_dir(self.tmp)
        out_dir = os.path.join(self.tmp, "out")
        meta = H.ea_meta({"config_id": config_c, "preset": "C"})
        H.write_ea(ea_dir, H.ea_kinds(), config=H.CONFIG)  # Neighboring run of A in the same directory.
        cases = ((config_c, False, False), (H.CONFIG_B, False, True), (config_c, True, True))
        h4_columns = ["htf_c", "htf_e", "htf_bar_open_utc_ms", "htf_status"]
        h4 = 4 * 3600 * 1000
        reference = Path(self.tmp) / "SYNTHETIC_h4.csv"
        reference.write_text("bar_open_utc_ms,bar_close_utc_ms\n" +
                             "".join(f"{start},{start+h4}\n"
                                     for start in range(H.WIN_START - 2*h4, H.WIN_END, h4)),
                             encoding="utf-8")
        for pine_meta, lookahead, expected_invalid in cases:
            with self.subTest(pine_meta=pine_meta, lookahead=lookahead):
                kinds = H.ea_kinds(sig=[H.ea_signal(K)], meta=meta)
                for bar in kinds["BAR"]:
                    m5_open = int(bar[1]) - H.M5
                    active_open = m5_open - m5_open % h4
                    source_open = active_open if lookahead else active_open - h4
                    bar.extend(["4000.00", "3990.00", str(source_open), "READY"])
                headers = {kind: P.EA_HEADERS[kind] + h4_columns for kind in ("BAR", "CANDIDATE")}
                H.write_ea(ea_dir, kinds, config=config_c, headers=headers)
                pine = self.write_pine(H.pine_complete(self._trade(config=config_c), config=pine_meta))
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    result = P.main([
                        "--config-id", config_c, "--pine-log", pine, "--ea-dir", ea_dir,
                        "--from", str(H.WIN_START), "--to", str(H.WIN_END),
                        "--out-dir", out_dir, "--synthetic", "--ea-h4-reference", str(reference),
                    ])
                self.assertEqual(result, 0)
                self.assertTrue(os.path.isfile(os.path.join(out_dir, f"SYNTHETIC_parity_report_{config_c}.md")))
                if expected_invalid:
                    self.assertIn("INVALID_DATA", stdout.getvalue())
                else:
                    self.assertIn("TV=1 EA=1 MATCHED=1", stdout.getvalue())
                    self.assertIn("INVALID=0", stdout.getvalue())
                    report = Path(out_dir) / f"SYNTHETIC_parity_report_{config_c}.md"
                    self.assertIn("H4 reference | OK | 2 dong doi chieu", report.read_text(encoding="utf-8"))

    def test_h4_reference_rejects_active_and_stale_bars(self):
        # SYNTHETIC broker grid with a session gap and two adjacent H4 bars.
        h4 = 4 * 3600 * 1000
        noon = H.ms(3, 12)
        grid = [(noon - 3*h4, noon - 2*h4), (noon - h4, noon), (noon, noon + h4),
                (noon + h4, noon + 2*h4)]
        path = Path(self.tmp) / "SYNTHETIC_h4.csv"
        path.write_text("bar_open_utc_ms,bar_close_utc_ms\n" +
                        "".join(f"{start},{end}\n" for start, end in grid), encoding="utf-8")
        spans = P.load_h4_reference(str(path))
        ea = P.EAData("V31-C-20261202", H.RUN)
        cases = [
            ("gap-open-ok", noon - h4, noon - 3*h4),
            ("15:55-ok", noon + h4 - H.M5, noon - h4),
            ("15:55-active", noon + h4 - H.M5, noon),
            ("15:55-stale", noon + h4 - H.M5, noon - 3*h4),
            ("16:00-ok", noon + h4, noon),
            ("16:00-stale", noon + h4, noon - h4),
        ]
        for ref, m5_open, htf_source in cases:
            kind = "CANDIDATE" if ref == "16:00-stale" else "BAR"
            key = "signal_close_utc_ms" if kind == "CANDIDATE" else "bar_close_utc_ms"
            ea.rows[kind].append((ref, {key: m5_open + H.M5, "htf_status": "READY",
                                        "htf_bar_open_utc_ms": htf_source}))
        count, invalid, pending = P.check_h4_reference(ea, spans, H.WIN_START, H.WIN_END)
        self.assertEqual(count, len(cases))
        self.assertEqual([item.ref for item in invalid],
                         ["15:55-active", "15:55-stale", "16:00-stale"])
        self.assertEqual(pending, [])

    def test_h4_missing_needs_incomplete_summary(self):
        config_c = "V31-C-20261202"
        ea_dir = _ea_dir(self.tmp)
        columns = ["htf_c", "htf_e", "htf_bar_open_utc_ms", "htf_status"]
        headers = {kind: P.EA_HEADERS[kind] + columns for kind in ("BAR", "CANDIDATE")}
        meta = H.ea_meta({"config_id": config_c, "preset": "C"})
        bars = [H.ea_bar(H.WIN_START - H.M5) + ["NA", "NA", "NA", "MISSING"]]
        for valid in (False, True):
            with self.subTest(valid=valid):
                summary = H.ea_summary(n_bars=1, run_complete="0" if valid else "1",
                                       incomplete="HTF_DATA_MISSING|" if valid else "NONE")
                kinds = H.ea_kinds(meta=meta, bars=bars, summary=summary)
                H.write_ea(ea_dir, kinds, config=config_c, headers=headers)
                ea, _ = P.load_ea(P.discover_ea_files(ea_dir, None, config_c), config_c, None)
                self.assertEqual(len(ea.invalid), 0 if valid else 1)
                if valid:
                    self.assertFalse(ea.summary["run_complete"])
                else:
                    self.assertIn("HTF_DATA_MISSING", ea.invalid[0].reason)

    def test_r02_wrong_config_id_in_meta_is_invalid(self):
        ana = self.run_case(H.pine_complete([H.pine_order_line(K)], config=H.CONFIG_B),
                            H.ea_kinds(sig=[H.ea_signal(K)]))
        self.assertTrue(pine_invalid(ana))
        self.assertEqual(ana.verdict_code, P.V_INVALID)

    def test_r03_missing_config_id_in_meta_is_invalid(self):
        ana = self.run_case(H.pine_complete([H.pine_order_line(K)], config=None),
                            H.ea_kinds(sig=[H.ea_signal(K)]))
        self.assertTrue(pine_invalid(ana))
        self.assertEqual(ana.verdict_code, P.V_INVALID)

    def test_r04_missing_config_id_on_position_is_invalid(self):
        lines = [H.pine_order_line(K), H.pine_fill_line(K), H.pine_position_line(K, config=None)]
        ana = self.run_case(H.pine_complete(lines), H.ea_kinds(sig=[H.ea_signal(K)]))
        self.assertTrue(any("truong" in i.reason for i in pine_invalid(ana)))
        self.assertEqual(ana.verdict_code, P.V_INVALID)

    def test_r05_multiple_meta_is_invalid(self):
        lines = H.pine_complete([H.pine_order_line(K)])
        lines.insert(1, H.pine_meta_line())
        ana = self.run_case(lines, H.ea_kinds(sig=[H.ea_signal(K)]))
        self.assertTrue(any("META" in i.reason for i in pine_invalid(ana)))
        self.assertEqual(ana.verdict_code, P.V_INVALID)

    def test_r06_mixed_ab_config_is_invalid(self):
        lines = [H.pine_order_line(K), H.pine_fill_line(K), H.pine_position_line(K, config=H.CONFIG_B)]
        ana = self.run_case(H.pine_complete(lines), H.ea_kinds(sig=[H.ea_signal(K)]))
        self.assertTrue(pine_invalid(ana))
        self.assertEqual(ana.verdict_code, P.V_INVALID)

    def test_r07_missing_summary_is_invalid_or_unverified_and_report_still_written(self):
        lines = [H.pine_meta_line(), H.pine_order_line(K)]          # khong co RESEARCH_SUMMARY, SUMMARY
        ana = self.run_case(lines, H.ea_kinds(sig=[H.ea_signal(K)]))
        self.assertIn(ana.verdict_code, (P.V_INVALID, P.V_UNVERIFIED))
        self.assertNotEqual(ana.verdict_code, P.V_MET)
        md = os.path.join(self.tmp, "r.md")
        P.write_markdown(ana, md)                                    # D03: van tao bao cao chan doan
        self.assertTrue(os.path.isfile(md))

    def test_r08_truncated_log_is_invalid(self):
        lines = H.pine_complete([H.pine_order_line(K), "AUDIT2,POSITION," + str(K) + ",1,2"])
        ana = self.run_case(lines, H.ea_kinds(sig=[H.ea_signal(K)]))
        self.assertTrue(pine_invalid(ana))
        self.assertEqual(ana.verdict_code, P.V_INVALID)

    def test_r09_legacy_v31_is_unverified(self):
        lines = [H.pine_order_line(K), H.pine_fill_line(K),
                 H.pine_leg_line(K, "TP1", "TP1", H.TP1, idx=1),
                 H.pine_leg_line(K, "RUN", "TP2", H.TP2, idx=2),
                 H.pine_position_line(K, tp1_hit=True, config=None)]
        ana = self.run_case(H.pine_complete(lines, config=None, version="3.1"),
                            H.ea_kinds(sig=[H.ea_signal(K)]))
        self.assertEqual(pine_invalid(ana), [])
        self.assertEqual(ana.counts[P.MATCHED], 1)                   # so khop van tinh duoc
        self.assertEqual(ana.verdict_code, P.V_UNVERIFIED)           # nhung khong duoc ket luan

    def test_r11_sl_exit_not_read_as_tp(self):
        lines = [H.pine_order_line(K), H.pine_fill_line(K),
                 H.pine_leg_line(K, "SL", "SL", H.SL, idx=1),
                 H.pine_leg_line(K, "SL", "SL", H.SL, idx=2),
                 H.pine_position_line(K, sl_final=H.SL, tp1_hit=False)]
        ana = self.run_case(H.pine_complete(lines), H.ea_kinds(sig=[H.ea_signal(K)]))
        tv = next(p.tv.vals for p in ana.pairs if p.tv)
        self.assertIsNone(tv.get("tp1_fill"))
        self.assertIsNone(tv.get("tp2_fill"))

    def test_r12_na_na_required_level_blocks_pass(self):
        lines = [H.pine_order_line(K, tp1=None), H.pine_fill_line(K, tp1_after=None),
                 H.pine_leg_line(K, "TP1", "TP1", H.TP1, idx=1, tp1=None)]
        ana = self.run_case(H.pine_complete(lines), H.ea_kinds(sig=[H.ea_signal(K, tp1=None)]))
        self.assertEqual(ana.counts[P.MATCHED], 1)
        self.assertGreaterEqual(ana.levels["tp1_expected"]["na_both"], 1)
        self.assertNotIn(ana.verdict_code, (P.V_MET, P.V_MET_PRICE))

    def test_r13_audit_window_not_covering_blocks_conclusion(self):
        lines = H.pine_complete([H.pine_order_line(K), H.pine_fill_line(K),
                                 H.pine_leg_line(K, "TP1", "TP1", H.TP1, idx=1),
                                 H.pine_leg_line(K, "RUN", "TP2", H.TP2, idx=2),
                                 H.pine_position_line(K, tp1_hit=True)])
        lines[0] = H.pine_meta_line(audit_from=H.WIN_START + 86_400_000)   # audit bat dau sau cua so phan tich
        ana = self.run_case(lines, H.ea_kinds(sig=[H.ea_signal(K)]))
        self.assertIn(ana.verdict_code, (P.V_INVALID, P.V_UNVERIFIED))

    def test_r14_cli_usage_error_returns_2(self):
        argv = ["--config-id", H.CONFIG, "--pine-log", os.path.join(self.tmp, "khong_ton_tai.log")]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = P.main(argv)
        self.assertEqual(rc, 2)


# ----------------------------------------------------------------------------
# D05 va D04: CSV/so EA 1.1 (header, CRLF, so, spread, META, SUMMARY, file bat buoc)
# ----------------------------------------------------------------------------

class TestEaContract(ParityTestBase):
    def _pine(self):
        return H.pine_complete([H.pine_order_line(K)])

    def test_r10_bad_spread_values_rejected(self):
        for bad in ("-1", "25.5", "NaN", "inf"):
            with self.subTest(spread=bad):
                bars = H.default_bars()
                bars[0][15] = bad
                ana = self.run_case(self._pine(), H.ea_kinds(sig=[H.ea_signal(K)], bars=bars))
                self.assertTrue(any("spread_pts" in i.reason for i in ea_invalid(ana)))
                self.assertEqual(ana.verdict_code, P.V_INVALID)

    def test_r15_ea_v10_header_rejected(self):
        d = _ea_dir(self.tmp)
        H.write_ea(d, H.ea_kinds(sig=[H.ea_signal(K)]), headers={"SIGNAL": ["signal_close_utc_ms"]})
        pine = self.write_pine(self._pine())
        ana = P.analyse(config_id=H.CONFIG, pine_path=pine, ea_paths=P.discover_ea_files(d, None), ea_run=None,
                        start=str(H.WIN_START), end=str(H.WIN_END))
        self.assertTrue(any("header SIGNAL" in i.reason for i in ea_invalid(ana)))
        self.assertEqual(ana.verdict_code, P.V_INVALID)

    def test_r16_lf_line_endings_rejected(self):
        d = _ea_dir(self.tmp)
        H.write_ea(d, H.ea_kinds(sig=[H.ea_signal(K)]))
        path = os.path.join(d, f"EMA920_v11_{H.CONFIG}_{H.RUN}_SIGNAL.csv")
        with open(path, "rb") as fh:
            raw = fh.read()
        with open(path, "wb") as fh:
            fh.write(raw.replace(b"\r\n", b"\n"))
        pine = self.write_pine(self._pine())
        ana = P.analyse(config_id=H.CONFIG, pine_path=pine, ea_paths=P.discover_ea_files(d, None), ea_run=None,
                        start=str(H.WIN_START), end=str(H.WIN_END))
        self.assertTrue(any("CRLF" in i.reason for i in ea_invalid(ana)))
        self.assertEqual(ana.verdict_code, P.V_INVALID)

    def test_r17_duplicate_meta_key_rejected(self):
        meta = H.ea_meta() + [["mt5_point", "0.01"]]
        ana = self.run_case(self._pine(), H.ea_kinds(sig=[H.ea_signal(K)], meta=meta))
        self.assertTrue(any("META trung khoa" in i.reason for i in ea_invalid(ana)))
        self.assertEqual(ana.verdict_code, P.V_INVALID)

    def test_r18_summary_median_mismatch_rejected(self):
        ana = self.run_case(self._pine(), H.ea_kinds(sig=[H.ea_signal(K)], summary=H.ea_summary(median="30")))
        self.assertTrue(any("spread_median_pts" in i.reason for i in ea_invalid(ana)))
        self.assertEqual(ana.verdict_code, P.V_INVALID)

    def test_r19_incomplete_run_is_unverified(self):
        summary = H.ea_summary(run_complete="0", incomplete="LOG_OFF")
        ana = self.run_case(self._pine(), H.ea_kinds(sig=[H.ea_signal(K)], summary=summary))
        self.assertFalse(any("run chua hoan chinh" in i.reason for i in ea_invalid(ana)))
        self.assertTrue(any("run chua hoan chinh" in u for u in ana.unverified))
        self.assertEqual(ana.verdict_code, P.V_UNVERIFIED)

    def test_r20_full_r2_contract_run_is_valid(self):
        pos = [H.ea_position(K, part_why="TP1", tp1_fill=f"{H.TP1:.2f}",
                             run_why="TP2", tp2_fill=f"{H.TP2:.2f}")]
        legs = [H.ea_leg(K, "TP1", "TP1", f"{H.TP1:.2f}"), H.ea_leg(K, "RUN", "TP2", f"{H.TP2:.2f}")]
        pine = H.pine_complete([H.pine_order_line(K), H.pine_fill_line(K),
                                H.pine_leg_line(K, "TP1", "TP1", H.TP1, idx=1),
                                H.pine_leg_line(K, "RUN", "TP2", H.TP2, idx=2),
                                H.pine_position_line(K, tp1_hit=True)])
        ana = self.run_case(pine, H.ea_kinds(sig=[H.ea_signal(K)], pos=pos, legs=legs))
        self.assertEqual(ea_invalid(ana), [])
        self.assertEqual(pine_invalid(ana), [])
        self.assertEqual(ana.counts[P.MATCHED], 1)
        self.assertIn(K, ana.ea.positions)
        self.assertNotEqual(ana.verdict_code, P.V_INVALID)

    def test_r21_missing_signal_file_is_unverified(self):
        ana = self.run_case(self._pine(), H.ea_kinds(sig=[H.ea_signal(K)]), skip=("SIGNAL",))
        self.assertFalse(any("SIGNAL" in i.reason for i in ea_invalid(ana)))
        self.assertTrue(any("SIGNAL" in item for item in ana.unverified))
        self.assertEqual(ana.verdict_code, P.V_UNVERIFIED)


# ----------------------------------------------------------------------------
# D02: trung lap khong lam tang MATCHED/Jaccard va khong duoc dat nguong khi con chua giai quyet
# ----------------------------------------------------------------------------

class TestDuplicates(ParityTestBase):
    def test_r22_duplicate_both_sides_not_matched(self):
        ana = self.run_case(H.pine_complete([H.pine_order_line(K), H.pine_order_line(K)]),
                            H.ea_kinds(sig=[H.ea_signal(K), H.ea_signal(K)]))
        self.assertEqual(ana.counts[P.MATCHED], 0)
        self.assertEqual(ana.counts[P.DUPLICATE_TV], 2)
        self.assertEqual(ana.counts[P.DUPLICATE_EA], 2)
        self.assertEqual(P.jaccard(ana.counts), 0.0)
        self.assertEqual(ana.verdict_code, P.V_UNVERIFIED)

    def test_r23_duplicate_without_counterpart(self):
        ana_tv = self.run_case(H.pine_complete([H.pine_order_line(K), H.pine_order_line(K)]),
                               H.ea_kinds(sig=[]))
        self.assertEqual(ana_tv.counts[P.DUPLICATE_TV], 2)
        self.assertEqual(ana_tv.counts[P.MATCHED], 0)
        self.assertEqual(ana_tv.verdict_code, P.V_UNVERIFIED)
        ana_ea = self.run_case(H.pine_complete([]),
                               H.ea_kinds(sig=[H.ea_signal(K), H.ea_signal(K)]))
        self.assertEqual(ana_ea.counts[P.DUPLICATE_EA], 2)
        self.assertEqual(ana_ea.counts[P.MATCHED], 0)
        self.assertEqual(ana_ea.verdict_code, P.V_UNVERIFIED)


if __name__ == "__main__":
    unittest.main()
