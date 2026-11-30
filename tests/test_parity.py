"""Unit test cho tools/parity.py (GD0-DATA-001).

Dau vao duoc tao trong thu muc tam (du lieu gia, khong phai du lieu that). Chay:
    python -m unittest discover -s tests -v
PASS o day chi chung minh cong cu xu ly dung cac tinh huong da mo ta. Khong chung minh du lieu thuc khop.
"""
from __future__ import annotations

import contextlib
import datetime as dt
import io
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import parity as P  # noqa: E402

CONFIG = "V31-A-20261127"
RUN = "1793600000"
RUN2 = "1793700000"
UTC = dt.timezone.utc


def ms(day: int, hour: int = 0, minute: int = 0) -> int:
    """Thoi diem UTC thang 11/2026 (mili giay). Dung ca cho cac moc M5."""
    return int(dt.datetime(2026, 11, day, hour, minute, tzinfo=UTC).timestamp() * 1000)


# ----------------------------------------------------------------------------
# Bo tao dong Pine AUDIT2 (cung so truong voi f_emit trong baseline v3.1)
# ----------------------------------------------------------------------------

def pine_meta_line(config_token: str | None = None) -> str:
    body = ["META", "3.1", "OANDA:XAUUSD", "5", "UTC", "USD", "0.01", "1", "0.01", "0.01", "1.0", "0",
            "0.00", "0.00", "10000.00", str(ms(1, 17)), str(ms(27, 17))]
    if config_token:
        body[2] = config_token
    return "AUDIT2," + ",".join(body)


def pine_order_line(key: int, d: int = 1, entry: float = 4000.20, sl: float = 3990.00,
                    tp1: float = 4010.00, tp2: float = 4020.00) -> str:
    f = ["ORDER", str(key), "1", str(d), f"{entry:.2f}", f"{entry:.2f}", f"{sl:.2f}", "2.0", "1.0", "1.0",
         "100.00", f"{tp1:.2f}", f"{tp2:.2f}", "5.00", "10.00", "NA", "NA", "50.00", "1.000"]
    return "AUDIT2," + ",".join(f)


def pine_fill_line(key: int, entry: float = 4000.20, tp1: float = 4010.00, tp2: float = 4020.00) -> str:
    f = ["FILL", str(key), str(key - 600000), f"{entry:.2f}", "0.00", "2.0", "10.00", "50.00", "50.00",
         "100.00", "NA", f"{tp1:.2f}", f"{tp2:.2f}"]
    return "AUDIT2," + ",".join(f)


def pine_leg_line(key: int, eid: str, why: str, exit_price: float, sl: float = 3990.00,
                  tp1: float = 4010.00, tp2: float = 4020.00, idx: int = 1) -> str:
    f = ["LEG", str(key), str(idx), str(key - 600000), str(key), "ENTRY", eid, why, "1.0", "4000.20",
         f"{exit_price:.2f}", "50.00", "0.00", "0.00", "0.00", f"{sl:.2f}", f"{tp1:.2f}", f"{tp2:.2f}"]
    return "AUDIT2," + ",".join(f)


def pine_position_line(key: int, d: int, sl: float, sl_final: float, tp1_hit: str) -> str:
    f = ["POSITION", str(key), str(key - 600000), str(key), str(d), "ENTRY", "4000.20", "4000.20",
         f"{sl:.2f}", f"{sl_final:.2f}", "4010.00", "4020.00", "2.0", "2.0", "2.0", "50.00", "50.00",
         "100.00", "10.00", "0.20", "10.00", "0.00", "2", "NA", "NA", "2.00", "2.00", tp1_hit, "false",
         "false", "0.00"]
    return "AUDIT2," + ",".join(f)


# ----------------------------------------------------------------------------
# Bo tao file EA (hop dong docs/contracts/mt5_audit_v11.md)
# ----------------------------------------------------------------------------

def ea_signal(key: int, d: int = 1, entry: float = 4000.20, sl: float = 3990.00, tp1: float = 4010.00,
              tp2: float = 4020.00, spread: int = 25) -> list[str]:
    return [str(key), "2026.11.05 12:00", "2026.11.05 14:00", "2026.11.05 17:00", str(d), "PAPER",
            f"{entry:.2f}", f"{entry:.2f}", f"{entry:.2f}", f"{sl:.2f}", f"{tp1:.2f}", f"{tp2:.2f}",
            "10.00", "2.00", "1.00", "1.00", "50.00", "NA", "5.00", "4000.00", "3999.00", str(spread)]


def ea_bar(key: int, spread: int = 25) -> list[str]:
    return ["2026.11.05 11:55", str(key), "4000.00", "4001.00", "3999.00", "4000.50", "4000.10", "3999.90",
            "4000.20", "5.00", "45.00", "0", "0", "0", "1", str(spread)]


def ea_position(key: int, d: int, entry: float, sl: float, tp1: float, tp2: float, sl_final: float | None = None,
                tp1_fill: str = "NA", tp2_fill: str = "NA") -> list[str]:
    tp1_hit = "1" if tp1_fill != "NA" else "0"
    return [str(key), str(d), "PAPER", f"{entry:.2f}", f"{sl:.2f}",
            f"{(sl if sl_final is None else sl_final):.2f}", f"{tp1:.2f}", tp1_fill, f"{tp2:.2f}", tp2_fill,
            tp1_hit, "NA", "NA", str(key + 3600000), "0.00", "0.00", "10000.00"]


def ea_leg(key: int, leg: str, why: str, fill: str) -> list[str]:
    return [str(key), leg, str(key), why, fill, "1.00"]


def ea_meta(point: str | None = "0.01") -> list[list[str]]:
    rows = [["ea_version", "1.1.0-GD0"], ["config_id", CONFIG], ["run_id", RUN], ["mode", "PAPER"]]
    if point is not None:
        rows.append(["point", point])
    return rows


def ea_summary(unit: str = "points") -> list[str]:
    return ["4", "2", "1", "0", "66.67", "1.20", "120.00", "10120.00", "8", "25", "20", "30", unit]


def ea_kinds(sig=(), pos=(), legs=(), bars=None, point: str | None = "0.01", unit: str = "points",
             summary: bool = True, meta: bool = True) -> dict[str, list[list[str]]]:
    if bars is None:
        bars = [ea_bar(int(r[0])) for r in sig]
    return {
        "META": ea_meta(point) if meta else [],
        "BAR": list(bars),
        "SIGNAL": [list(r) for r in sig],
        "POSITION": [list(r) for r in pos],
        "LEG": [list(r) for r in legs],
        "SUMMARY": [ea_summary(unit)] if summary else [],
    }


def write_ea(dirpath: str, kinds: dict[str, list[list[str]]], run: str = RUN, config: str = CONFIG) -> None:
    os.makedirs(dirpath, exist_ok=True)
    for kind, rows in kinds.items():
        path = os.path.join(dirpath, f"EMA920_v11_{config}_{run}_{kind}.csv")
        with open(path, "w", newline="", encoding="ascii") as fh:
            import csv
            w = csv.writer(fh, lineterminator="\r\n")
            w.writerow(["config_id", "run_id"] + P.EA_HEADERS[kind])
            for r in rows:
                w.writerow([config, run] + r)


class ParityTestBase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="parity_test_")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_case(self, pine_lines: list[str], ea: dict | None = None, ea_run: str | None = None,
                 start: str = P.DEFAULT_FROM, end: str = P.DEFAULT_TO, evidence: str | None = None,
                 config: str = CONFIG):
        pine = os.path.join(self.tmp, "pine.log")
        with open(pine, "w", encoding="utf-8") as fh:
            fh.write("\n".join(pine_lines) + "\n")
        ea_paths: list[str] = []
        if ea is not None:
            d = os.path.join(self.tmp, "ea")
            write_ea(d, ea)
            ea_paths = P.discover_ea_files(d, None)
        return P.analyse(config_id=config, pine_path=pine, ea_paths=ea_paths, ea_run=ea_run, start=start,
                         end=end, evidence_path=evidence)


# ----------------------------------------------------------------------------
# 14 tinh huong bat buoc (task GD0-DATA-001) va cac kiem tra bo sung
# ----------------------------------------------------------------------------

class TestMatching(ParityTestBase):
    def test_01_full_match(self):
        keys = [ms(3, 10), ms(4, 14)]
        pine = [pine_meta_line()] + [pine_order_line(k, d) for k, d in zip(keys, (1, -1))]
        ea = ea_kinds(sig=[ea_signal(k, d) for k, d in zip(keys, (1, -1))])
        ana = self.run_case(pine, ea)
        self.assertEqual(ana.counts[P.MATCHED], 2)
        self.assertEqual(P.jaccard(ana.counts), 1.0)
        self.assertEqual(ana.counts[P.TV_ONLY] + ana.counts[P.EA_ONLY], 0)

    def test_02_ea_extra_is_ea_only(self):
        pine = [pine_meta_line(), pine_order_line(ms(3, 10))]
        ea = ea_kinds(sig=[ea_signal(ms(3, 10)), ea_signal(ms(5, 10))])
        ana = self.run_case(pine, ea)
        self.assertEqual(ana.counts[P.EA_ONLY], 1)
        self.assertEqual(ana.counts[P.MATCHED], 1)
        self.assertEqual(P.ratio(ana.counts[P.MATCHED], ana.counts["EA"]), 0.5)   # precision
        self.assertEqual(P.ratio(ana.counts[P.MATCHED], ana.counts["TV"]), 1.0)    # recall

    def test_03_ea_missing_is_tv_only(self):
        pine = [pine_meta_line(), pine_order_line(ms(3, 10)), pine_order_line(ms(5, 10))]
        ea = ea_kinds(sig=[ea_signal(ms(3, 10))])
        ana = self.run_case(pine, ea)
        self.assertEqual(ana.counts[P.TV_ONLY], 1)
        self.assertEqual(P.ratio(ana.counts[P.MATCHED], ana.counts["TV"]), 0.5)   # recall

    def test_04_wrong_direction_counts_once_in_each_side(self):
        key = ms(3, 10)
        pine = [pine_meta_line(), pine_order_line(key, d=1)]
        ea = ea_kinds(sig=[ea_signal(key, d=-1)])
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
        # EA co hai dong cung khoa -> DUPLICATE_EA
        ana_ea = self.run_case([pine_meta_line(), pine_order_line(key)],
                               ea_kinds(sig=[ea_signal(key), ea_signal(key)]))
        self.assertEqual(ana_ea.counts[P.DUPLICATE_EA], 1)
        self.assertEqual(ana_ea.counts[P.MATCHED], 1)
        # TV co hai ORDER cung khoa -> DUPLICATE_TV
        ana_tv = self.run_case([pine_meta_line(), pine_order_line(key), pine_order_line(key)],
                               ea_kinds(sig=[ea_signal(key)]))
        self.assertEqual(ana_tv.counts[P.DUPLICATE_TV], 1)
        self.assertEqual(ana_tv.counts[P.MATCHED], 1)

    def test_06_config_mismatch_in_pine_meta_and_file_name(self):
        key = ms(3, 10)
        # Pine META ghi CONFIG_ID khac: phai thanh INVALID_DATA
        ana = self.run_case([pine_meta_line("V31-B-20261130"), pine_order_line(key)],
                            ea_kinds(sig=[ea_signal(key)]))
        self.assertTrue(any("khac" in inv.reason for inv in ana.invalid))
        # File EA mang CONFIG khac: khong co file hop le -> dung loi ro rang, khong tron du lieu
        d = os.path.join(self.tmp, "ea_b")
        write_ea(d, ea_kinds(sig=[ea_signal(key)]), config="V31-B-20261130")
        with self.assertRaises(P.UsageError):
            P.load_ea(P.discover_ea_files(d, None), CONFIG, None)

    def test_07_timestamps_utc_iso_and_epoch_ms(self):
        iso_ms = P.parse_time_ms("2026-11-01T17:00:00Z")
        self.assertEqual(iso_ms, ms(1, 17))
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
        start, end = P.parse_time_ms(P.DEFAULT_FROM), P.parse_time_ms(P.DEFAULT_TO)
        pine = [pine_meta_line(), pine_order_line(start), pine_order_line(end),
                pine_order_line(start - 300000)]
        ana = self.run_case(pine, ea_kinds(sig=[ea_signal(start)]))
        self.assertEqual(ana.out_of_window["TV"], 2)      # moc end (loai tru) va moc truoc start
        self.assertEqual(ana.counts["TV"], 1)
        self.assertEqual(ana.counts[P.MATCHED], 1)        # moc start (bao gom) khop

    def test_09_tp1_and_run_legs_not_double_counted(self):
        k1, k2 = ms(3, 10), ms(5, 10)
        pine = [pine_meta_line(), pine_order_line(k1), pine_fill_line(k1),
                pine_leg_line(k1, "TP1", "TP1", 4010.00, idx=1),
                pine_leg_line(k1, "RUN", "TP2", 4020.00, idx=2),
                # lenh thu hai: ca hai leg cham SL, TP khong duoc tinh
                pine_order_line(k2, d=1), pine_fill_line(k2),
                pine_leg_line(k2, "TP1", "SL", 3990.00, idx=3),
                pine_leg_line(k2, "RUN", "SL", 3990.00, idx=4)]
        ea = ea_kinds(sig=[ea_signal(k1), ea_signal(k2)])
        ana = self.run_case(pine, ea)
        self.assertEqual(ana.counts[P.MATCHED], 2)        # 2 lenh, khong phai 4 leg
        by_key = {o.key: o.vals for o in ana.pine.orders}
        self.assertEqual(by_key[k1]["tp1_fill"], 4010.00)
        self.assertEqual(by_key[k1]["tp2_fill"], 4020.00)
        self.assertIsNone(by_key[k2].get("tp1_fill"))     # leg TP1 ket thuc bang SL: khong phai TP
        self.assertIsNone(by_key[k2].get("tp2_fill"))

    def test_10_price_diff_inside_tolerance(self):
        key = ms(3, 10)
        pine = [pine_meta_line(), pine_order_line(key, sl=3990.00)]
        ea = ea_kinds(sig=[ea_signal(key, sl=3990.10)], bars=[ea_bar(key, spread=25)])   # spread 0.25 -> dung sai 0.125
        ana = self.run_case(pine, ea)
        self.assertAlmostEqual(ana.tolerance, 0.125)
        self.assertEqual(ana.levels["sl_initial"]["exceed"], 0)
        self.assertAlmostEqual(ana.levels["sl_initial"]["max"], 0.10)

    def test_11_price_diff_outside_tolerance(self):
        key = ms(3, 10)
        pine = [pine_meta_line(), pine_order_line(key, sl=3990.00)]
        ea = ea_kinds(sig=[ea_signal(key, sl=3990.50)], bars=[ea_bar(key, spread=25)])
        ana = self.run_case(pine, ea)
        self.assertEqual(ana.levels["sl_initial"]["exceed"], 1)
        self.assertAlmostEqual(ana.levels["sl_initial"]["max"], 0.50)

    def test_12_missing_or_wrong_unit_spread_is_unverified(self):
        key = ms(3, 10)
        pine = [pine_meta_line(), pine_order_line(key)]
        # (a) META thieu point
        ana_a = self.run_case(pine, ea_kinds(sig=[ea_signal(key)], point=None))
        self.assertIsNone(ana_a.tolerance)
        self.assertIn("UNVERIFIED", ana_a.tolerance_status)
        self.assertIsNone(ana_a.levels["sl_initial"]["exceed"])
        # (b) don vi spread khong phai points
        ana_b = self.run_case(pine, ea_kinds(sig=[ea_signal(key)], unit="price"))
        self.assertIsNone(ana_b.tolerance)
        self.assertIn("price", ana_b.tolerance_status)
        # (c) khong co BAR nao trong cua so
        ana_c = self.run_case(pine, ea_kinds(sig=[ea_signal(key)], bars=[]))
        self.assertIsNone(ana_c.tolerance)

    def test_13_no_signals_gives_na_not_100_percent(self):
        pine = [pine_meta_line()]
        ea = ea_kinds()                                   # co META, SUMMARY, khong co SIGNAL
        ana = self.run_case(pine, ea)
        self.assertEqual(ana.counts["TV"], 0)
        self.assertEqual(ana.counts["EA"], 0)
        self.assertIsNone(P.jaccard(ana.counts))
        self.assertIsNone(P.ratio(0, 0))
        self.assertTrue(ana.verdict.startswith("N/A"))
        md = os.path.join(self.tmp, "r.md")
        P.write_markdown(ana, md)
        with open(md, encoding="utf-8") as fh:
            self.assertIn("N/A", fh.read())

    def test_14_truncated_pine_line_and_missing_meta(self):
        key = ms(3, 10)
        # dong ORDER bi cat: thieu truong -> INVALID_DATA, khong bi bo qua
        ana = self.run_case([pine_meta_line(), "AUDIT2,ORDER," + str(key) + ",1,4000.20"], ea_kinds(sig=[]))
        self.assertEqual(ana.counts["TV"], 0)
        self.assertTrue(any("truong" in inv.reason for inv in ana.invalid))
        self.assertIn("KHONG KET LUAN", ana.verdict)
        # log khong co dong META
        ana2 = self.run_case([pine_order_line(key)], ea_kinds(sig=[ea_signal(key)]))
        self.assertTrue(any("META" in inv.reason for inv in ana2.invalid))

    def test_15_broken_ea_csv_reported_as_invalid(self):
        key = ms(3, 10)
        good = ea_signal(key)
        short_row = ea_signal(ms(5, 10))[:-1]               # thieu truong
        bad_key = ea_signal(ms(6, 10))
        bad_key[0] = "1793600000"                            # khoa giay, khong phai mili giay
        pine = [pine_meta_line(), pine_order_line(key)]
        # BAR chi cho cac khoa hop le, de loi khoa giay chi dem mot lan (o dong SIGNAL)
        kinds = ea_kinds(sig=[good, short_row, bad_key], bars=[ea_bar(key), ea_bar(ms(5, 10))])
        ana = self.run_case(pine, kinds)
        self.assertEqual(ana.counts["EA"], 1)              # chi dong tot duoc dua vao
        self.assertEqual(len([i for i in ana.invalid if i.source == "EA"]), 2)
        rows = P.cls_rows(ana)
        self.assertEqual(sum(1 for r in rows if r["classification"] == P.INVALID_DATA), 2)
        # header sai: ca file bi bo, duoc bao cao
        d = os.path.join(self.tmp, "ea")
        with open(os.path.join(d, f"EMA920_v11_{CONFIG}_{RUN}_POSITION.csv"), "w", encoding="ascii") as fh:
            fh.write("config_id,run_id,wrong\r\n")
        ana2 = P.analyse(
            config_id=CONFIG, pine_path=os.path.join(self.tmp, "pine.log"),
            ea_paths=P.discover_ea_files(d, None), ea_run=None, start=P.DEFAULT_FROM, end=P.DEFAULT_TO)
        self.assertTrue(any("header" in i.reason for i in ana2.invalid))


class TestEvidenceAndCli(ParityTestBase):
    def test_16_cause_defaults_to_unknown_and_confirmed_needs_text(self):
        key = ms(3, 10)
        ana = self.run_case([pine_meta_line(), pine_order_line(key)], ea_kinds(sig=[]))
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
        write_ea(d, ea_kinds(sig=[ea_signal(key)]), run=RUN)
        write_ea(d, ea_kinds(sig=[ea_signal(key, sl=3991.00)]), run=RUN2)
        pine = os.path.join(self.tmp, "pine.log")
        with open(pine, "w", encoding="utf-8") as fh:
            fh.write(pine_meta_line() + "\n" + pine_order_line(key) + "\n")
        paths = P.discover_ea_files(d, None)
        with self.assertRaises(P.UsageError):
            P.analyse(config_id=CONFIG, pine_path=pine, ea_paths=paths, ea_run=None,
                      start=P.DEFAULT_FROM, end=P.DEFAULT_TO)
        ana = P.analyse(config_id=CONFIG, pine_path=pine, ea_paths=paths, ea_run=RUN,
                        start=P.DEFAULT_FROM, end=P.DEFAULT_TO)
        self.assertEqual(ana.ea.run_id, RUN)
        self.assertTrue(ana.ignored_files)                  # file cua lan chay khac duoc ghi nhan

    def test_18_cli_end_to_end_on_synthetic_fixtures(self):
        fx = ROOT / "tests" / "fixtures" / "synthetic"
        out = os.path.join(self.tmp, "out")
        argv = ["--config-id", CONFIG,
                "--pine-log", str(fx / "pine_audit_SYNTHETIC.log"),
                "--ea-dir", str(fx / "ea_csv_SYNTHETIC"),
                "--tv-trades", str(fx / "tv_list_of_trades_SYNTHETIC.csv"),
                "--tv-trades-utc-offset", "7",
                "--evidence", str(fx / "evidence_SYNTHETIC.csv"),
                "--out-dir", out, "--synthetic"]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = P.main(argv)
        self.assertEqual(rc, 0)
        md_path = os.path.join(out, f"SYNTHETIC_parity_report_{CONFIG}.md")
        csv_path = os.path.join(out, f"SYNTHETIC_parity_report_{CONFIG}.csv")
        self.assertTrue(os.path.isfile(md_path))
        self.assertTrue(os.path.isfile(csv_path))
        with open(md_path, encoding="utf-8") as fh:
            md = fh.read()
        self.assertIn("SYNTHETIC", md)
        self.assertIn("| MATCHED | 5 |", md)
        self.assertIn("| TV_ONLY (EA thieu) | 2 |", md)
        self.assertIn("| EA_ONLY (EA thua) | 1 |", md)
        self.assertIn("| WRONG_DIRECTION (cung khoa, nguoc huong; dem trong ca hai tong) | 1 |", md)
        self.assertIn("'QTY_MISMATCH': 1", md)             # canh bao Pine khong bi bo qua
        self.assertNotIn(str(ROOT), md)                     # khong dua duong dan day du vao bao cao
        self.assertNotIn(str(ROOT).replace("\\", "/"), md)


if __name__ == "__main__":
    unittest.main()
