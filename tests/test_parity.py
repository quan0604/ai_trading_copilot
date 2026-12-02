"""Unit test cho tools/parity.py, 18 tinh huong goc da cap nhat sang schema R2 (GD0-DATA-002).

Du lieu o day la SYNTHETIC, tao trong thu muc tam hoac tests/fixtures/synthetic.
Chay: python -m unittest discover -s tests -v
PASS chi chung minh cong cu xu ly dung cac tinh huong da mo ta. Khong chung minh du lieu that khop.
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
from parity_helpers import P, ParityTestBase, ms  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SYN_START = 1793699700000   # moc dau cua so SYNTHETIC (epoch ms)
SYN_END = 1793705400000     # moc cuoi, loai tru


class TestMatching(ParityTestBase):
    def test_01_full_match(self):
        keys = [ms(3, 10), ms(4, 14)]
        pine = H.pine_complete([H.pine_order_line(keys[0], 1), H.pine_order_line(keys[1], -1)])
        ea = H.ea_kinds(sig=[H.ea_signal(keys[0], 1), H.ea_signal(keys[1], -1)])
        ana = self.run_case(pine, ea)
        self.assertEqual(ana.counts[P.MATCHED], 2)
        self.assertEqual(P.jaccard(ana.counts), 1.0)
        self.assertEqual(ana.counts[P.TV_ONLY] + ana.counts[P.EA_ONLY], 0)

    def test_02_ea_extra_is_ea_only(self):
        pine = H.pine_complete([H.pine_order_line(ms(3, 10))])
        ea = H.ea_kinds(sig=[H.ea_signal(ms(3, 10)), H.ea_signal(ms(5, 10))])
        ana = self.run_case(pine, ea)
        self.assertEqual(ana.counts[P.EA_ONLY], 1)
        self.assertEqual(ana.counts[P.MATCHED], 1)
        self.assertEqual(P.ratio(ana.counts[P.MATCHED], ana.counts["EA"]), 0.5)   # precision
        self.assertEqual(P.ratio(ana.counts[P.MATCHED], ana.counts["TV"]), 1.0)    # recall

    def test_03_ea_missing_is_tv_only(self):
        pine = H.pine_complete([H.pine_order_line(ms(3, 10)), H.pine_order_line(ms(5, 10))])
        ea = H.ea_kinds(sig=[H.ea_signal(ms(3, 10))])
        ana = self.run_case(pine, ea)
        self.assertEqual(ana.counts[P.TV_ONLY], 1)
        self.assertEqual(P.ratio(ana.counts[P.MATCHED], ana.counts["TV"]), 0.5)   # recall

    def test_04_wrong_direction_counts_once_in_each_side(self):
        key = ms(3, 10)
        pine = H.pine_complete([H.pine_order_line(key, d=1)])
        ea = H.ea_kinds(sig=[H.ea_signal(key, d=-1)])
        ana = self.run_case(pine, ea)
        self.assertEqual(ana.counts[P.WRONG_DIRECTION], 1)
        self.assertEqual(ana.counts[P.MATCHED], 0)
        self.assertEqual(ana.counts[P.TV_ONLY], 0)
        self.assertEqual(ana.counts[P.EA_ONLY], 0)
        self.assertEqual(ana.counts["TV"], 1)
        self.assertEqual(ana.counts["EA"], 1)
        self.assertEqual(P.jaccard(ana.counts), 0.0)

    def test_05_duplicates_are_reported_not_dropped(self):
        key = ms(3, 10)
        # EA hai dong cung khoa, TV mot: EA la DUPLICATE_EA, TV la AMBIGUOUS, khong ghep 1-1
        ana_ea = self.run_case(H.pine_complete([H.pine_order_line(key)]),
                               H.ea_kinds(sig=[H.ea_signal(key), H.ea_signal(key)]))
        self.assertEqual(ana_ea.counts[P.MATCHED], 0)
        self.assertEqual(ana_ea.counts[P.DUPLICATE_EA], 2)
        self.assertEqual(ana_ea.counts[P.AMBIGUOUS], 1)
        self.assertEqual(P.jaccard(ana_ea.counts), 0.0)
        self.assertEqual(ana_ea.verdict_code, P.V_UNVERIFIED)
        # TV hai ORDER cung khoa, EA mot: doi xung
        ana_tv = self.run_case(H.pine_complete([H.pine_order_line(key), H.pine_order_line(key)]),
                               H.ea_kinds(sig=[H.ea_signal(key)]))
        self.assertEqual(ana_tv.counts[P.MATCHED], 0)
        self.assertEqual(ana_tv.counts[P.DUPLICATE_TV], 2)
        self.assertEqual(ana_tv.counts[P.AMBIGUOUS], 1)

    def test_06_config_mismatch_in_pine_meta_and_file_name(self):
        key = ms(3, 10)
        # Pine META ghi CONFIG_ID khac: INVALID_DATA, khong lay CONFIG tu dong lenh
        ana = self.run_case(H.pine_complete([H.pine_order_line(key)], config=H.CONFIG_B),
                            H.ea_kinds(sig=[H.ea_signal(key)]))
        self.assertEqual(ana.verdict_code, P.V_INVALID)
        self.assertTrue(H.pine_invalid(ana))
        # File EA mang CONFIG khac: khong co file hop le -> loi ro rang, khong tron du lieu
        d = os.path.join(self.tmp, "ea_b")
        H.write_ea(d, H.ea_kinds(sig=[H.ea_signal(key)]), config=H.CONFIG_B)
        with self.assertRaises(P.UsageError):
            P.load_ea(P.discover_ea_files(d, None), H.CONFIG, None)

    def test_07_timestamps_utc_iso_and_epoch_ms(self):
        self.assertEqual(P.parse_time_ms("2026-11-01T17:00:00Z"), ms(1, 17))
        self.assertEqual(P.parse_time_ms("2026-11-02T00:00:00+07:00"), ms(1, 17))   # cung thoi diem UTC
        self.assertEqual(P.parse_time_ms(str(ms(1, 17))), ms(1, 17))                # epoch ms (chuoi)
        self.assertEqual(P.parse_key(str(ms(3, 10))), ms(3, 10))
        with self.assertRaises(ValueError):
            P.parse_time_ms(1793552400)                  # giay, khong phai mili giay
        with self.assertRaises(P.InvalidData):
            P.parse_key("1793552400")                    # khoa giay trong log: bi tu choi
        with self.assertRaises(ValueError):
            P.parse_time_ms("2026-11-01T17:00:00")       # thieu mui gio: bi tu choi
        with self.assertRaises(P.InvalidData):
            P.parse_key(str(ms(3, 10) + 60000 * 2 + 7))  # khong can chinh phut

    def test_08_window_from_inclusive_to_exclusive(self):
        start, end = H.WIN_START, H.WIN_END
        pine = H.pine_complete([H.pine_order_line(start), H.pine_order_line(end),
                                H.pine_order_line(start - 300000)])
        ana = self.run_case(pine, H.ea_kinds(sig=[H.ea_signal(start)]))
        self.assertEqual(ana.out_of_window["TV"], 2)      # moc end (loai tru) va moc truoc start
        self.assertEqual(ana.counts["TV"], 1)
        self.assertEqual(ana.counts[P.MATCHED], 1)        # moc start (bao gom) khop

    def test_09_tp1_and_run_legs_not_double_counted(self):
        k1, k2 = ms(3, 10), ms(5, 10)
        pine = H.pine_complete([
            H.pine_order_line(k1), H.pine_fill_line(k1),
            H.pine_leg_line(k1, "TP1", "TP1", H.TP1, idx=1),
            H.pine_leg_line(k1, "RUN", "TP2", H.TP2, idx=2),
            H.pine_position_line(k1, tp1_hit=True),
            # lenh thu hai: ca hai leg cham SL, khong duoc tinh la TP
            H.pine_order_line(k2), H.pine_fill_line(k2),
            H.pine_leg_line(k2, "TP1", "SL", H.SL, idx=3),
            H.pine_leg_line(k2, "RUN", "SL", H.SL, idx=4),
            H.pine_position_line(k2, sl_final=H.SL, tp1_hit=False)])
        ana = self.run_case(pine, H.ea_kinds(sig=[H.ea_signal(k1), H.ea_signal(k2)]))
        self.assertEqual(ana.counts[P.MATCHED], 2)        # 2 lenh, khong phai 4 leg
        by_key = {p.tv.key: p.tv.vals for p in ana.pairs if p.tv}
        self.assertEqual(by_key[k1]["tp1_fill"], H.TP1)
        self.assertEqual(by_key[k1]["tp2_fill"], H.TP2)
        self.assertIsNone(by_key[k2].get("tp1_fill"))     # leg TP1 ket thuc bang SL: khong phai TP
        self.assertIsNone(by_key[k2].get("tp2_fill"))

    def test_10_price_diff_inside_tolerance(self):
        key = ms(3, 10)
        pine = H.pine_complete([H.pine_order_line(key, sl=H.SL)])
        ea = H.ea_kinds(sig=[H.ea_signal(key, sl=H.SL + 0.10)])   # spread 25 -> median 0.25 -> dung sai 0.125
        ana = self.run_case(pine, ea)
        self.assertAlmostEqual(ana.tolerance, 0.125)
        self.assertEqual(ana.levels["sl_initial"]["exceed"], 0)
        self.assertAlmostEqual(ana.levels["sl_initial"]["max"], 0.10)

    def test_11_price_diff_outside_tolerance(self):
        key = ms(3, 10)
        pine = H.pine_complete([H.pine_order_line(key, sl=H.SL)])
        ea = H.ea_kinds(sig=[H.ea_signal(key, sl=H.SL + 0.50)])
        ana = self.run_case(pine, ea)
        self.assertEqual(ana.levels["sl_initial"]["exceed"], 1)
        self.assertAlmostEqual(ana.levels["sl_initial"]["max"], 0.50)

    def test_12_missing_or_wrong_unit_spread_is_unverified(self):
        key = ms(3, 10)
        pine = H.pine_complete([H.pine_order_line(key)])
        # (a) META thieu mt5_point
        ana_a = self.run_case(pine, H.ea_kinds(sig=[H.ea_signal(key)],
                                               meta=H.ea_meta(drop=("mt5_point",))))
        self.assertIsNone(ana_a.tolerance)
        self.assertIn("UNVERIFIED", ana_a.tolerance_status)
        self.assertIsNone(ana_a.levels["sl_initial"]["exceed"])
        # (b) don vi spread khong phai points
        ana_b = self.run_case(pine, H.ea_kinds(sig=[H.ea_signal(key)], summary=H.ea_summary(unit="price")))
        self.assertIsNone(ana_b.tolerance)
        self.assertIn("price", ana_b.tolerance_status)
        # (c) khong co BAR nao trong cua so
        ana_c = self.run_case(pine, H.ea_kinds(sig=[H.ea_signal(key)], bars=[]))
        self.assertIsNone(ana_c.tolerance)

    def test_13_no_signals_stays_unverified_not_false_pass(self):
        ana = self.run_case(H.pine_complete([]), H.ea_kinds())      # co META, SUMMARY, khong co SIGNAL
        self.assertEqual(ana.counts["TV"], 0)
        self.assertEqual(ana.counts["EA"], 0)
        self.assertIsNone(P.jaccard(ana.counts))
        self.assertIsNone(P.ratio(0, 0))
        self.assertEqual(ana.verdict_code, P.V_UNVERIFIED)
        self.assertTrue(any("Pine export completeness" in item for item in ana.unverified))
        md = os.path.join(self.tmp, "r.md")
        P.write_markdown(ana, md)
        with open(md, encoding="utf-8") as fh:
            self.assertIn("N/A", fh.read())

    def test_14_truncated_pine_line_and_missing_meta(self):
        key = ms(3, 10)
        # dong ORDER bi cat: thieu truong -> INVALID_DATA, khong bi bo qua
        ana = self.run_case(H.pine_complete(["AUDIT2,ORDER," + str(key) + ",1,4000.20"]), H.ea_kinds(sig=[]))
        self.assertEqual(ana.counts["TV"], 0)
        self.assertTrue(any("truong" in inv.reason for inv in H.pine_invalid(ana)))
        self.assertTrue(ana.verdict.startswith("INVALID_DATA"))
        # Khong du META thi khong the xac dinh schema/pham vi; khong tao INVALID gia.
        ana2 = self.run_case([H.pine_order_line(key)], H.ea_kinds(sig=[H.ea_signal(key)]))
        self.assertFalse(H.pine_invalid(ana2))
        self.assertEqual(ana2.verdict_code, P.V_UNVERIFIED)

    def test_15_broken_ea_csv_reported_as_invalid(self):
        key = ms(3, 10)
        good = H.ea_signal(key)
        short_row = H.ea_signal(ms(5, 10))[:-1]               # thieu truong
        bad_key = H.ea_signal(ms(6, 10))
        bad_key[0] = "1793600000"                              # khoa giay, khong phai mili giay
        pine = H.pine_complete([H.pine_order_line(key)])
        kinds = H.ea_kinds(sig=[good, short_row, bad_key], bars=[H.ea_bar(key), H.ea_bar(ms(5, 10))])
        ana = self.run_case(pine, kinds)
        self.assertEqual(ana.counts["EA"], 1)              # chi dong tot duoc dua vao
        self.assertEqual(len(H.ea_invalid(ana)), 2)
        # header sai: file bi bo va duoc bao cao
        d = os.path.join(self.tmp, "ea")
        with open(os.path.join(d, f"EMA920_v11_{H.CONFIG}_{H.RUN}_POSITION.csv"), "w", encoding="ascii") as fh:
            fh.write("config_id,run_id,wrong\r\n")
        ana2 = P.analyse(config_id=H.CONFIG, pine_path=os.path.join(self.tmp, "pine.log"),
                         ea_paths=P.discover_ea_files(d, None), ea_run=None,
                         start=str(H.WIN_START), end=str(H.WIN_END))
        self.assertTrue(any("header" in i.reason for i in H.ea_invalid(ana2)))


class TestEvidenceAndCli(ParityTestBase):
    def test_16_cause_defaults_to_unknown_and_confirmed_needs_text(self):
        key = ms(3, 10)
        ana = self.run_case(H.pine_complete([H.pine_order_line(key)]), H.ea_kinds(sig=[]))
        pair = ana.pairs[0]
        self.assertEqual(P.attach_cause(pair, []), ("UNKNOWN", "OPEN", ""))
        ev = os.path.join(self.tmp, "ev.csv")
        with open(ev, "w", encoding="utf-8", newline="") as fh:
            fh.write("signal_close_utc_ms,dir,cause,status,evidence\n")
            fh.write(f"{key},1,FILL,CONFIRMED,\n")
        with self.assertRaises(P.UsageError):
            P.load_evidence(ev)
        with open(ev, "w", encoding="utf-8", newline="") as fh:
            fh.write("signal_close_utc_ms,dir,cause,status,evidence\n")
            fh.write(f"{key},1,XYZ,OPEN,\n")
        with self.assertRaises(P.UsageError):
            P.load_evidence(ev)

    def test_17_mixed_ea_runs_are_refused_unless_run_chosen(self):
        key = ms(3, 10)
        d = os.path.join(self.tmp, "ea")
        H.write_ea(d, H.ea_kinds(sig=[H.ea_signal(key)]), run=H.RUN)
        H.write_ea(d, H.ea_kinds(sig=[H.ea_signal(key, sl=H.SL + 1.0)]), run=H.RUN2)
        pine = self.write_pine(H.pine_complete([H.pine_order_line(key)]))
        paths = P.discover_ea_files(d, None)
        with self.assertRaises(P.UsageError):
            P.analyse(config_id=H.CONFIG, pine_path=pine, ea_paths=paths, ea_run=None,
                      start=str(H.WIN_START), end=str(H.WIN_END))
        ana = P.analyse(config_id=H.CONFIG, pine_path=pine, ea_paths=paths, ea_run=H.RUN,
                        start=str(H.WIN_START), end=str(H.WIN_END))
        self.assertEqual(ana.ea.run_id, H.RUN)
        self.assertTrue(ana.ignored_files)                  # file cua lan chay khac duoc ghi nhan

    def test_18_cli_end_to_end_on_synthetic_fixtures(self):
        fx = ROOT / "tests" / "fixtures" / "synthetic"
        out = os.path.join(self.tmp, "out")
        argv = ["--config-id", H.CONFIG,
                "--pine-log", str(fx / "pine_audit_v311_SYNTHETIC.txt"),
                "--ea-dir", str(fx / "ea_csv_SYNTHETIC"),
                "--evidence", str(fx / "evidence_SYNTHETIC.csv"),
                "--from", str(SYN_START), "--to", str(SYN_END),
                "--out-dir", out, "--synthetic"]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = P.main(argv)
        self.assertEqual(rc, 0)
        md_path = os.path.join(out, f"SYNTHETIC_parity_report_{H.CONFIG}.md")
        csv_path = os.path.join(out, f"SYNTHETIC_parity_report_{H.CONFIG}.csv")
        self.assertTrue(os.path.isfile(md_path))
        self.assertTrue(os.path.isfile(csv_path))
        with open(md_path, encoding="utf-8") as fh:
            md = fh.read()
        self.assertIn("SYNTHETIC", md)
        self.assertIn("| MATCHED | 3 |", md)
        self.assertIn("| TV_ONLY (EA thieu) | 1 |", md)
        self.assertIn("| EA_ONLY (EA thua) | 1 |", md)
        self.assertIn("| WRONG_DIRECTION (cung khoa, nguoc huong; dem trong ca hai tong) | 1 |", md)
        self.assertIn("UNVERIFIED", md)  # Pine export completeness has no provable end-of-log sentinel.
        self.assertNotIn(str(ROOT), md)                     # khong dua duong dan day du vao bao cao
        self.assertNotIn(str(ROOT).replace("\\", "/"), md)


if __name__ == "__main__":
    unittest.main()
