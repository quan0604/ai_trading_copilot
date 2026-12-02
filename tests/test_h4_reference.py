"""Kiem thu tools/h4_reference.py (GD0-R12). Chi dung du lieu SYNTHETIC sinh trong bo nho hoac tep tam."""
from __future__ import annotations

import csv
import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import h4_reference as h4  # noqa: E402

D = dt.datetime


def mt5_text(rows, delimiter="\t", split=True):
    """rows: list of (local_datetime, prices tuple)."""
    if split:
        lines = [delimiter.join(["<DATE>", "<TIME>", "<OPEN>", "<HIGH>", "<LOW>", "<CLOSE>", "<TICKVOL>"])]
        for local, p in rows:
            lines.append(delimiter.join([local.strftime("%Y.%m.%d"), local.strftime("%H:%M"), *p, "10"]))
    else:
        lines = [delimiter.join(["time", "open", "high", "low", "close"])]
        for local, p in rows:
            lines.append(delimiter.join([local.strftime("%Y.%m.%d %H:%M"), *p]))
    return "\n".join(lines) + "\n"


def px(seed):
    base = 3000 + seed
    return (f"{base:.2f}", f"{base + 2:.2f}", f"{base - 2:.2f}", f"{base + 1:.2f}")


class TmpMixin:
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, name, text, encoding="utf-8"):
        path = self.tmp / name
        path.write_bytes(text.encode(encoding) if isinstance(text, str) else text)
        return path


class RuleTests(unittest.TestCase):
    def test_nth_sunday_matches_ny_dst_dates_2026(self):
        self.assertEqual(h4.nth_sunday(2026, 3, 2), dt.date(2026, 3, 8))
        self.assertEqual(h4.nth_sunday(2026, 11, 1), dt.date(2026, 11, 1))

    def test_ny_close_winter_and_summer_offsets(self):
        rule = h4.parse_rule("ny-close")
        self.assertEqual(h4.server_to_utc(D(2026, 1, 15, 12), rule), D(2026, 1, 15, 10))
        self.assertEqual(h4.server_to_utc(D(2026, 7, 1, 12), rule), D(2026, 7, 1, 9))

    def test_fall_back_repeated_server_hour_is_ambiguous(self):
        rule = h4.parse_rule("ny-close")
        with self.assertRaises(h4.TimeMapError) as ctx:
            h4.server_to_utc(D(2026, 11, 1, 8, 30), rule)
        self.assertEqual(ctx.exception.reason, "MO_HO")
        self.assertEqual(h4.server_to_utc(D(2026, 11, 1, 5), rule), D(2026, 11, 1, 2))
        self.assertEqual(h4.server_to_utc(D(2026, 11, 1, 10, 30), rule), D(2026, 11, 1, 8, 30))

    def test_spring_forward_missing_hour_is_rejected(self):
        rule = h4.parse_rule("ny-close")
        with self.assertRaises(h4.TimeMapError) as ctx:
            h4.server_to_utc(D(2026, 3, 8, 9, 30), rule)
        self.assertEqual(ctx.exception.reason, "KHONG_TON_TAI")
        self.assertEqual(h4.server_to_utc(D(2026, 3, 8, 8), rule), D(2026, 3, 8, 6))

    def test_fixed_rule_and_invalid_rule(self):
        self.assertEqual(h4.server_to_utc(D(2026, 5, 1, 12), h4.parse_rule("fixed:2")), D(2026, 5, 1, 10))
        with self.assertRaises(h4.InputError):
            h4.parse_rule("ny")
        with self.assertRaises(h4.InputError):
            h4.parse_rule("fixed:99")
        with self.assertRaises(h4.InputError):
            h4.parse_rule(None)

    def test_gap_classification(self):
        self.assertEqual(h4.classify_gap(D(2026, 10, 30, 21), D(2026, 11, 1, 22)), "CUOI_TUAN_THEO_LICH_OANDA")
        self.assertEqual(h4.classify_gap(D(2026, 11, 2, 10), D(2026, 11, 2, 14)), "CAN_DOI_CHIEU_LICH_PHIEN")


class ReadTests(TmpMixin, unittest.TestCase):
    def test_tab_split_columns_read(self):
        path = self.write("mt5.csv", mt5_text([(D(2026, 4, 1, 0), px(0))]))
        bars, info = h4.read_mt5_raw(path)
        self.assertEqual(len(bars), 1)
        self.assertEqual(bars[0].local_open, D(2026, 4, 1, 0))
        self.assertEqual(info["delimiter"], "\t")

    def test_semicolon_single_datetime_column_read(self):
        path = self.write("mt5b.csv", mt5_text([(D(2026, 4, 1, 4), px(1))], delimiter=";", split=False))
        bars, _ = h4.read_mt5_raw(path)
        self.assertEqual(bars[0].local_open, D(2026, 4, 1, 4))

    def test_utf16_file_read(self):
        text = mt5_text([(D(2026, 4, 1, 8), px(2))], split=True)
        path = self.write("mt5_u16.csv", text.encode("utf-16"), encoding="utf-16")
        bars, _ = h4.read_mt5_raw(path)
        self.assertEqual(bars[0].local_open, D(2026, 4, 1, 8))

    def test_missing_price_column_raises(self):
        path = self.write("bad.csv", "<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\n2026.04.01\t00:00\t1\t2\t0\n")
        with self.assertRaises(h4.InputError) as ctx:
            h4.read_mt5_raw(path)
        self.assertIn("close", str(ctx.exception))

    def test_non_numeric_price_raises(self):
        path = self.write("bad2.csv", "<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\n2026.04.01\t00:00\tx\t2\t0\t1\n")
        with self.assertRaises(h4.InputError):
            h4.read_mt5_raw(path)


class EaRuleCrossCheckTests(unittest.TestCase):
    """Doi chieu voi quy tac ServerToUTC/IsUSDST cua EA ung vien (gd0-ea-htf, EMA920_Pro_v31_Bot_v1.1.mq5)."""

    @staticmethod
    def ea_is_usdst(utc):
        start = dt.datetime.combine(h4.nth_sunday(utc.year, 3, 2), dt.time(7))
        end = dt.datetime.combine(h4.nth_sunday(utc.year, 11, 1), dt.time(6))
        return start <= utc < end

    def test_agrees_with_ea_on_unambiguous_minutes_and_flags_same_ambiguous_ones(self):
        rule = h4.parse_rule("ny-close")
        checked = 0
        for start in (dt.datetime(2026, 10, 25), dt.datetime(2026, 3, 1)):
            moment = start
            while moment < start + dt.timedelta(days=16):
                s = moment
                ea_unambiguous = self.ea_is_usdst(s - dt.timedelta(hours=3)) == self.ea_is_usdst(
                    s - dt.timedelta(hours=2))
                ea_offset = 3 if self.ea_is_usdst(s - dt.timedelta(hours=3)) else 2
                try:
                    mine = h4.server_to_utc(s, rule)
                except h4.TimeMapError:
                    mine = None
                if ea_unambiguous:
                    self.assertEqual(mine, s - dt.timedelta(hours=ea_offset), f"lech tai {s}")
                else:
                    self.assertIsNone(mine, f"EA danh dau mo ho nhung ham cho UTC tai {s}")
                checked += 1
                moment += dt.timedelta(minutes=5)
        self.assertGreater(checked, 4000)


class ConvertTests(TmpMixin, unittest.TestCase):
    def convert_rows(self, rows, rule="fixed:2"):
        path = self.write("c.csv", mt5_text(rows))
        raw, _ = h4.read_mt5_raw(path)
        return h4.convert(raw, h4.parse_rule(rule))

    def test_normal_bars_and_day_boundary(self):
        conv = self.convert_rows([
            (D(2026, 4, 2, 20), px(0)),  # qua ranh gioi ngay: 20:00 -> 00:00 -> 04:00
            (D(2026, 4, 3, 0), px(1)),
            (D(2026, 4, 3, 4), px(2)),
        ])
        self.assertEqual(conv.blocked, [])
        self.assertEqual([r.open_utc for r in conv.resolved],
                         [D(2026, 4, 2, 18), D(2026, 4, 2, 22), D(2026, 4, 3, 2)])
        self.assertEqual(h4.check_reference_rows(conv.resolved), [])
        self.assertTrue(all(r.close_utc - r.open_utc == h4.H4 for r in conv.resolved))

    def test_session_gap_is_kept_not_filled(self):
        # Thu 6 16:00 server (UTC+2) roi Chu nhat 22:00 server - khong co nen nao o giua
        conv = self.convert_rows([(D(2026, 4, 3, 16), px(0)), (D(2026, 4, 5, 0), px(1))])
        self.assertEqual(len(conv.resolved), 2)
        gaps = h4._gaps(conv.resolved, D(2026, 4, 3, 14), D(2026, 4, 5, 2))
        self.assertTrue(gaps)
        self.assertEqual(h4.check_reference_rows(conv.resolved), [])

    def test_fall_back_blocks_only_ambiguous_bars(self):
        conv = self.convert_rows([
            (D(2026, 11, 1, 0), px(0)),
            (D(2026, 11, 1, 4), px(1)),
            (D(2026, 11, 1, 8), px(2)),
            (D(2026, 11, 1, 12), px(3)),
            (D(2026, 11, 1, 16), px(4)),
        ], rule="ny-close")
        reasons = {b.local_open.hour: b.reason for b in conv.blocked}
        self.assertEqual(reasons, {4: "DONG_MO_HO", 8: "MO_MO_HO"})
        self.assertEqual([r.local_open.hour for r in conv.resolved], [0, 12, 16])
        self.assertEqual(conv.resolved[0].close_utc, D(2026, 11, 1, 1))
        self.assertEqual(h4.check_reference_rows(conv.resolved), [])

    def test_spring_forward_shortened_bar_kept_with_three_hours(self):
        conv = self.convert_rows([
            (D(2026, 3, 8, 4), px(0)),
            (D(2026, 3, 8, 8), px(1)),
            (D(2026, 3, 8, 12), px(2)),
        ], rule="ny-close")
        durations = [(r.close_utc - r.open_utc) / h4.H4 for r in conv.resolved]
        self.assertEqual(durations, [1.0, 0.75, 1.0])
        self.assertEqual(conv.blocked, [])
        self.assertEqual(h4.check_reference_rows(conv.resolved), [])

    def test_duplicate_and_off_grid_rows_blocked(self):
        conv = self.convert_rows([
            (D(2026, 4, 1, 4), px(0)),
            (D(2026, 4, 1, 4), px(1)),
            (D(2026, 4, 1, 5), px(2)),
            (D(2026, 4, 1, 8), px(3)),
        ])
        reasons = sorted(b.reason for b in conv.blocked)
        self.assertEqual(reasons, ["NGOAI_LUOI_H4_SERVER", "TRUNG_GIO_SERVER", "TRUNG_GIO_SERVER"])
        self.assertEqual(len(conv.resolved), 1)

    def test_unsorted_input_is_counted_and_sorted(self):
        conv = self.convert_rows([(D(2026, 4, 2, 8), px(0)), (D(2026, 4, 2, 4), px(1))])
        self.assertEqual(conv.unsorted_input, 1)
        self.assertEqual([r.local_open.hour for r in conv.resolved], [4, 8])

    def test_reference_csv_roundtrip_passes_analyzer_shape(self):
        conv = self.convert_rows([(D(2026, 4, 2, 8), px(0)), (D(2026, 4, 2, 12), px(1))])
        out = self.tmp / "ref.csv"
        h4.write_reference_csv(out, conv.resolved, "fixed:2")
        with open(out, encoding="utf-8", newline="") as source:
            rows = list(csv.DictReader(source))
        self.assertEqual(set(["bar_open_utc_ms", "bar_close_utc_ms"]).issubset(rows[0].keys()), True)
        loaded = h4._load_reference_csv(out)
        self.assertEqual([r.open_utc for r in loaded], [r.open_utc for r in conv.resolved])
        self.assertEqual(h4.check_reference_rows(loaded), [])


class WindowTests(TmpMixin, unittest.TestCase):
    def build(self, rows, rule="ny-close"):
        path = self.write("w.csv", mt5_text(rows))
        raw, _ = h4.read_mt5_raw(path)
        return h4.convert(raw, h4.parse_rule(rule))

    def test_window_ok_with_prior_bar_and_cut_before_blocked_rows(self):
        # Cua so VN 02/11 00:00 = UTC 01/11 17:00. Cac dong chan 04:00/08:00 nam truoc nen lien truoc.
        conv = self.build([
            (D(2026, 11, 1, 4), px(0)),
            (D(2026, 11, 1, 8), px(1)),
            (D(2026, 11, 1, 12), px(2)),
            (D(2026, 11, 1, 16), px(3)),
            (D(2026, 11, 2, 0), px(4)),
        ])
        sel = h4.select_window(conv, D(2026, 11, 1, 17), D(2026, 11, 2, 2))
        self.assertEqual(sel.status, "OK", sel.reasons)
        self.assertEqual(sel.prior.open_utc, D(2026, 11, 1, 14))
        self.assertEqual(sel.emitted[0].local_open.hour, 12)
        self.assertEqual(h4.check_reference_rows(sel.emitted), [])

    def test_window_blocked_when_block_lies_between_prior_and_window(self):
        conv = self.build([
            (D(2026, 11, 1, 16), px(0)),
            (D(2026, 11, 1, 20), px(1)),
            (D(2026, 11, 1, 20), px(2)),  # trung gio server: chan trong cua so
            (D(2026, 11, 2, 0), px(3)),
        ])
        sel = h4.select_window(conv, D(2026, 11, 1, 17), D(2026, 11, 27, 17))
        self.assertEqual(sel.status, "BLOCKED")
        self.assertIn("CO_NEN_BI_CHAN_TRONG_CUA_SO", sel.reasons)

    def test_empty_or_truncated_window_is_blocked(self):
        start, end = D(2026, 11, 1, 17), D(2026, 11, 27, 17)
        prior = (D(2026, 11, 1, 16), px(0))
        for rows, reason in (
            ([], "KHONG_CO_NEN_H4_TRONG_CUA_SO"),
            ([prior], "KHONG_CO_NEN_H4_TRONG_CUA_SO"),
            ([prior, (D(2026, 11, 2, 0), px(1))], "CHUA_CHUNG_MINH_PHU_MOC_CUOI_CUA_SO"),
        ):
            with self.subTest(reason=reason, rows=len(rows)):
                conv = self.build(rows, rule="fixed:2")
                sel = h4.select_window(conv, start, end)
                self.assertEqual(sel.status, "BLOCKED")
                self.assertIn(reason, sel.reasons)

    def test_missing_prior_bar_is_blocked(self):
        conv = self.build([(D(2026, 11, 2, 0), px(0))], rule="fixed:2")
        sel = h4.select_window(conv, D(2026, 11, 1, 17), D(2026, 11, 27, 17))
        self.assertEqual(sel.status, "BLOCKED")
        self.assertIn("THIEU_NEN_LIEN_TRUOC_CUA_SO", sel.reasons)


class CompareTests(TmpMixin, unittest.TestCase):
    def mt5_fixed2(self):
        rows = [(D(2026, 4, 2, 8), px(0)), (D(2026, 4, 2, 12), px(1)), (D(2026, 4, 2, 16), px(2))]
        path = self.write("m.csv", mt5_text(rows))
        raw, _ = h4.read_mt5_raw(path)
        return h4.convert(raw, h4.parse_rule("fixed:2")).resolved

    def test_compare_categories_separate_boundary_and_price(self):
        mt5 = self.mt5_fixed2()  # mo UTC: 06:00, 10:00, 14:00
        tv = [
            h4.TvBar(1, D(2026, 4, 2, 6), px(0), None),                       # khop OHLC
            h4.TvBar(2, D(2026, 4, 2, 10), px(9), None),                      # cung bien, khac gia
            h4.TvBar(3, D(2026, 4, 2, 11), px(2), None),                      # TV mo 11:00, MT5 khong co
        ]
        results = {c.open_utc: c for c in h4.compare(mt5, tv)}
        self.assertEqual(results[D(2026, 4, 2, 6)].category, "OHLC_KHOP")
        self.assertEqual(results[D(2026, 4, 2, 10)].category, "CUNG_BIEN_KHAC_GIA")
        self.assertIn("close", results[D(2026, 4, 2, 10)].detail)
        self.assertEqual(results[D(2026, 4, 2, 14)].category, "KHAC_BIEN_MT5")
        self.assertEqual(results[D(2026, 4, 2, 11)].category, "KHAC_BIEN_TV")

    def test_m5_source_before_and_at_boundary(self):
        mt5 = self.mt5_fixed2()
        self.assertEqual(h4.h4_source_for_m5(mt5, D(2026, 4, 2, 10)).open_utc, D(2026, 4, 2, 6))
        self.assertIsNone(h4.h4_source_for_m5(mt5, D(2026, 4, 2, 9, 55)))  # nen dau khong co nguon
        self.assertEqual(h4.h4_source_for_m5(mt5, D(2026, 4, 2, 13, 55)).open_utc, D(2026, 4, 2, 6))

    def test_probe_identifies_matching_rule(self):
        rows = [(D(2026, 4, 2, 8), px(0)), (D(2026, 4, 2, 12), px(1))]
        raw_path = self.write("p.csv", mt5_text(rows))
        raw, _ = h4.read_mt5_raw(raw_path)
        tv_lines = ["time,open,high,low,close,Volume"]
        for stamp, seed in ((D(2026, 4, 2, 6), 0), (D(2026, 4, 2, 10), 1)):
            epoch = int((stamp - h4.EPOCH).total_seconds())
            tv_lines.append(",".join([str(epoch), *px(seed), "1"]))
        tv_text = "\n".join(tv_lines) + "\n"
        tv_path = self.write("tv.csv", tv_text)
        tv, _ = h4.read_tv_raw(tv_path)
        results = {r["rule"]: r for r in h4.probe(raw, tv, [h4.FixedRule(2), h4.FixedRule(3)])}
        self.assertEqual(results["fixed:2"]["ohlc_match"], 2)
        self.assertEqual(results["fixed:3"]["boundary_match"], 0)


class EmaTests(unittest.TestCase):
    @staticmethod
    def closes(n):
        return [round(3000 + 10 * __import__("math").sin(i / 7) + 0.01 * i, 2) for i in range(n)]

    @staticmethod
    def tv_bars(n, ema_values):
        base = dt.datetime(2026, 4, 1)
        closes = EmaTests.closes(n)
        bars = []
        for i in range(n):
            ema = None if ema_values[i] is None else repr(ema_values[i])
            bars.append(h4.TvBar(i, base + i * h4.H4, (str(closes[i]),) * 4, ema))
        return bars

    @staticmethod
    def seed_sma(n, length=200):
        closes = EmaTests.closes(n)
        alpha = 2 / (length + 1)
        out = [None] * n
        value = sum(closes[:length]) / length
        out[length - 1] = value
        for i in range(length, n):
            value = alpha * closes[i] + (1 - alpha) * value
            out[i] = value
        return out

    def test_history_long_enough_converges_for_both_seeds(self):
        ema = self.seed_sma(1200)
        result = h4.ema_check(self.tv_bars(1200, ema))
        self.assertEqual(result["verdict"], "HOI_TU_TREN_DUOI_CHUOI_DU_LICH_SU")

    def test_short_history_matches_sma_seed_only(self):
        ema = self.seed_sma(300)
        result = h4.ema_check(self.tv_bars(300, ema), min_history=100, tail=50)
        self.assertEqual(result["verdict"], "KHOP_SEED_SMA")

    def test_wrong_ema_is_rejected(self):
        ema = [None if v is None else v + 1.0 for v in self.seed_sma(300)]
        result = h4.ema_check(self.tv_bars(300, ema), min_history=100, tail=50)
        self.assertEqual(result["verdict"], "KHONG_KHOP_CAN_KIEM_CHUOI")

    def test_fewer_bars_than_length_reports_not_enough_bars(self):
        result = h4.ema_check(self.tv_bars(50, [None] * 50))
        self.assertEqual(result["verdict"], "CHUA_DU_NEN")

    def test_insufficient_history_does_not_conclude(self):
        ema = self.seed_sma(300)
        result = h4.ema_check(self.tv_bars(300, ema))
        self.assertEqual(result["verdict"], "CHUA_DU_LICH_SU_DE_KET_LUAN")


if __name__ == "__main__":
    unittest.main()
