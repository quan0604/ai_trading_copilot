"""Tro giup dung chung cho unit test parity (GD0-DATA-003, R3). Du lieu gia, SYNTHETIC.

Dong Pine theo schema PR #1 (Pine v3.1.1: META 18 token, POSITION 32 token) va EA theo PR #2 (EA 1.1).
Moi gia tri la gia dinh cho test; khong phai du lieu that cua PO.
"""
from __future__ import annotations

import csv
import datetime as dt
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
CONFIG_B = "V31-B-20261130"
RUN = "1793600000"
RUN2 = "1793700000"
M5 = 300_000
UTC = dt.timezone.utc


def ms(day: int, hour: int = 0, minute: int = 0) -> int:
    """Thoi diem UTC thang 11/2026, mili giay."""
    return int(dt.datetime(2026, 11, day, hour, minute, tzinfo=UTC).timestamp() * 1000)


WIN_START = ms(1)
WIN_END = ms(27)
ENTRY, SL, TP1, TP2 = 4000.05, 3990.00, 4010.10, 4020.15


def _px(x) -> str:
    return "NA" if x is None else f"{x:.2f}"


def utc(ms_: int, hours: int) -> str:
    return (dt.datetime.fromtimestamp(ms_ / 1000, tz=UTC) + dt.timedelta(hours=hours)).strftime("%Y.%m.%d %H:%M")


# ----------------------------------------------------------------------------
# Pine AUDIT2 v3.1.1 (META 18 token, POSITION 32 token, CONFIG_ID o cuoi)
# ----------------------------------------------------------------------------

def pine_meta_line(config: str | None = CONFIG, version: str = "3.1.1", timeframe: str = "5",
                   audit_from: int = WIN_START - 86_400_000, audit_to: int = WIN_END + 86_400_000) -> str:
    body = ["META", version, "OANDA:XAUUSD", timeframe, "UTC", "USD", "0.01", "1", "0.01", "0.01", "0.75", "5",
            "0", "0", "2500", str(audit_from), str(audit_to)]
    if config is not None:
        body.append(config)
    return "AUDIT2," + ",".join(body)


def pine_order_line(key: int, d: int = 1, entry: float = ENTRY, sl: float = SL, tp1: float | None = TP1,
                    tp2: float | None = TP2, pbar: str = "1") -> str:
    f = ["ORDER", str(key), pbar, str(d), f"{entry:.2f}", f"{entry:.2f}", f"{sl:.2f}", "2.0", "1.0", "1.0",
         "100.00", _px(tp1), _px(tp2), "5.00", "10.00", "NA", "NA", "20.20", "1.000"]
    return "AUDIT2," + ",".join(f)


def pine_fill_line(key: int, entry: float = ENTRY, tp1_after: float | None = TP1,
                   tp2_after: float | None = TP2, fill_delta: float = 0.0) -> str:
    f = ["FILL", str(key), str(key - 600_000), f"{entry:.2f}", f"{fill_delta:.2f}", "2.0", "10.05", "20.10", "20.20",
         "100.00", "NA", _px(tp1_after), _px(tp2_after)]
    return "AUDIT2," + ",".join(f)


def pine_leg_line(key: int, exit_id: str, exit_reason: str, exit_price: float, idx: int = 0,
                  sl: float | None = SL, tp1: float | None = TP1, tp2: float | None = TP2) -> str:
    f = ["LEG", str(key), str(idx), str(key - 600_000), str(key), "Long", exit_id, exit_reason, "1.0",
         f"{ENTRY:.2f}", f"{exit_price:.2f}", "10.05", "0.00", "10.05", "0.00", _px(sl), _px(tp1), _px(tp2)]
    return "AUDIT2," + ",".join(f)


def pine_position_line(key: int, d: int = 1, sl: float = SL, sl_final: float = 4000.55, tp1_hit: bool = True,
                       config: str | None = CONFIG, tp1: float | None = TP1, tp2: float | None = TP2,
                       leg_count: int = 2) -> str:
    f = ["POSITION", str(key), str(key - 600_000), str(key + 600_000), str(d), "4000.00", f"{ENTRY:.2f}",
         f"{ENTRY:.2f}", f"{sl:.2f}", f"{sl_final:.2f}", _px(tp1), _px(tp2), "2.0", "2.0", "2.0", "20.10",
         "20.20", "100.00", "30.15", "1.50", "30.15", "0.00", str(leg_count), "NA", "NA", "2.00", "2.01",
         "true" if tp1_hit else "false", "false", "false", "0.00"]
    if config is not None:
        f.append(config)
    return "AUDIT2," + ",".join(f)


def pine_summary_line(n_pos: int, n_legs: int, rejected_orders: int = 0,
                      fill_mismatches: int = 0, qty_mismatches: int = 0) -> str:
    # Pine v3.1.1 SUMMARY: indices 6..9 are counters before rejectedOrders;
    # SIZE_REJECT is not a SUMMARY counter.
    f = (["SUMMARY", str(n_pos), str(n_legs), "30.15", "30.15", "0", "false"]
         + ["0"] * 4 + [str(rejected_orders), "0", "0", str(fill_mismatches), str(qty_mismatches)])
    return "AUDIT2," + ",".join(f)


def pine_research_line() -> str:
    return "AUDIT2,RESEARCH_SUMMARY,1,1,0,0,NONE"


def pine_no_fill_line(key: int) -> str:
    return f"AUDIT2,NO_FILL,{key},5979000"


def pine_complete(lines: list[str], config: str | None = CONFIG, version: str = "3.1.1") -> list[str]:
    """META + cac dong + RESEARCH_SUMMARY + SUMMARY. So dem SUMMARY lay tu chinh cac dong da cho."""
    n_pos = sum(1 for x in lines if x.startswith("AUDIT2,POSITION,"))
    n_legs = sum(1 for x in lines if x.startswith("AUDIT2,LEG,"))
    n_nf = sum(1 for x in lines if x.startswith("AUDIT2,NO_FILL,"))
    n_fill_mismatch = sum(1 for x in lines if x.startswith("AUDIT2,FILL,")
                          and abs(float(x.split(",")[5])) > 0.001)
    n_qty_mismatch = sum(1 for x in lines if x.startswith("QTY_MISMATCH,"))
    return [pine_meta_line(config=config, version=version)] + list(lines) + [
        pine_research_line(), pine_summary_line(n_pos, n_legs, rejected_orders=n_nf,
                                                fill_mismatches=n_fill_mismatch,
                                                qty_mismatches=n_qty_mismatch)]


# ----------------------------------------------------------------------------
# EA 1.1 (docs/contracts/mt5_audit_v11.md). Thu tu cot theo P.EA_HEADERS.
# ----------------------------------------------------------------------------

def ea_signal(key: int, d: int = 1, entry: float = ENTRY, sl: float = SL, tp1: float | None = TP1,
              tp2: float | None = TP2, spread: int = 25) -> list[str]:
    return [str(key), utc(key - M5, 2), utc(key, 2), utc(key, 7), str(d), "PAPER", f"{entry:.2f}",
            f"{entry:.2f}", f"{entry:.2f}", f"{sl:.2f}", _px(tp1), _px(tp2), "10.00", "2.00", "1.00",
            "1.00", "50.00", "50.00", "5.00", "NA", "5.00", "4000.00", "3999.00", str(spread), "OK"]


def ea_bar(key: int, spread: int | str = 25) -> list[str]:
    return [utc(key - M5, 2), str(key), "4000.00", "4001.00", "3999.00", "4000.50", "4000.10", "3999.90",
            "4000.20", "5.00", "45.00", "0", "0", "0", "1", str(spread)]


def ea_candidate(key: int, prev_x: int | str = 0) -> list[str]:
    return [str(key), utc(key - M5, 2), "Long", "REJECT", "WHIPSAW", "4000.50", "4000.10",
            "3999.90", "5.00", "45.00", "0.2", "1.0", "0.1", str(prev_x), "25"]


def ea_position(key: int, d: int = 1, sl_final: float = 4000.55, tp1_fill: str = "NA", tp2_fill: str = "NA",
                part_why: str = "NA", run_why: str = "NA", tp1_hit: str | None = None) -> list[str]:
    hit = tp1_hit if tp1_hit is not None else ("1" if part_why == "TP1" else "0")
    return [str(key), str(d), "PAPER", f"{ENTRY:.2f}", f"{SL:.2f}", f"{sl_final:.2f}", f"{TP1:.2f}",
            f"{TP1:.2f}", tp1_fill, f"{TP2:.2f}", f"{TP2:.2f}", tp2_fill, hit, part_why, run_why,
            str(key + 2 * M5), "1.50", "30.15", "10030.15"]


def ea_leg(key: int, leg: str, why: str, fill: str) -> list[str]:
    kind = "LIMIT_LEVEL" if why in ("TP1", "TP2") else "STOP_LEVEL_SLIP"
    expected = f"{TP1:.2f}" if leg == "TP1" else f"{TP2:.2f}"
    return [str(key), leg, str(key + M5), why, fill, "1.00", expected, kind]


def ea_meta(overrides: dict[str, str] | None = None, drop: tuple[str, ...] = ()) -> list[list[str]]:
    base = {
        "ea_version": "1.1.1-GD0", "run_id_source": "PO_INPUT", "preset": "A", "config_id": CONFIG,
        "run_id": RUN, "symbol": "XAUUSD", "period": "M5", "mode": "PAPER", "tester": "1",
        "start_server": utc(WIN_START, 2), "real_trading_compiled": "0", "external_notify_compiled": "0",
        "server_tz": "GMT+2", "server_gmt_fixed": "0", "mt5_point": "0.01", "mt5_tick_size": "0.01",
        "mt5_digits": "2", "tv_tick_size": "0.01", "tv_qty_step": "0.01", "tv_qty_step_source": "INPUT_QTYSTEP",
        "tv_point_value": "1", "tv_fx_rate": "1.0", "tv_slip_px": "0.05", "tv_initial_capital": "2500",
        "risk_pct": "0.75", "slip_ticks": "5",
        "warmup_requested_bars": "1500", "warmup_received_bars": "1500", "warmup_status": "READY",
        "warmup_first_bar_server": utc(WIN_START - 1500 * M5, 2),
        "warmup_first_bar_close_utc_ms": str(WIN_START - 1500 * M5),
        "warmup_last_bar_server": utc(WIN_START - M5, 2),
        "warmup_last_bar_close_utc_ms": str(WIN_START - M5), "indicator_min_idx": "100",
        "ema_fast_seed_fraction_left": "0.000001", "ema_slow_seed_fraction_left": "0.000001",
        "ema_trend_seed_fraction_left": "0.000001",
        "warmup_replay_mode": "REPLAY_NO_ENTRY", "start_state_position": "FLAT",
        "start_state_equity_tv": "2500", "start_state_note": "EA start is not Pine window state",
        "parity_claim": "UNVERIFIED",
    }
    base.update(overrides or {})
    return [[k, v] for k, v in base.items() if k not in drop]


def ea_summary(n_bars: int = 2, median: str = "25", mn: str = "25", mx: str = "25", unit: str = "points",
               run_complete: str = "1", incomplete: str = "NONE", n_pos: int = 0,
               end_state: str = "FLAT", data_gap_bars: int = 0,
               processed_bars: int | None = None) -> list[str]:
    return [str(n_pos), "0", "0", "0", "0.00", "0.00", "0.00", "10000.00", str(n_bars), median, mn, mx, unit,
            end_state, "PROGRAM", str(WIN_START), str(WIN_END - M5), str(processed_bars if processed_bars is not None else n_bars),
            "0", "0", str(data_gap_bars), "0", "0", "0",
            run_complete, incomplete]


def default_bars(spread: int | str = 25) -> list[list[str]]:
    """BAR o hai moc cua so: du de phu cua so va tinh trung vi spread."""
    return [ea_bar(WIN_START, spread), ea_bar(WIN_END - M5, spread)]


def ea_kinds(sig=(), pos=(), legs=(), bars=None, meta=None, summary=None) -> dict[str, list[list[str]]]:
    """Bo day du 9 KIND. KIND khong co du lieu la file chi co header (hop le)."""
    kinds: dict[str, list[list[str]]] = {k: [] for k in P.EA_HEADERS}
    kinds["META"] = meta if meta is not None else ea_meta()
    kinds["BAR"] = [list(r) for r in bars] if bars is not None else default_bars()
    kinds["SIGNAL"] = [list(r) for r in sig]
    kinds["POSITION"] = [list(r) for r in pos]
    kinds["LEG"] = [list(r) for r in legs]
    kinds["CANDIDATE"] = []
    kinds["SUMMARY"] = [summary if summary is not None else ea_summary(n_bars=len(kinds["BAR"]))]
    return kinds


def write_ea(dirpath: str, kinds: dict[str, list[list[str]]], run: str = RUN, config: str = CONFIG,
             skip: tuple[str, ...] = (), headers: dict[str, list[str]] | None = None) -> None:
    os.makedirs(dirpath, exist_ok=True)
    hdr = dict(P.EA_HEADERS, **(headers or {}))
    for kind in P.EA_HEADERS:
        if kind in skip:
            continue
        path = os.path.join(dirpath, f"EMA920_v11_{config}_{run}_{kind}.csv")
        with open(path, "w", newline="", encoding="ascii") as fh:
            w = csv.writer(fh, lineterminator="\r\n")
            w.writerow(["config_id", "run_id"] + hdr[kind])
            for r in kinds.get(kind, []):
                w.writerow([config, run] + r)


def pine_invalid(ana) -> list:
    return [i for i in ana.invalid if i.source == "PINE"]


def ea_invalid(ana) -> list:
    return [i for i in ana.invalid if i.source == "EA"]


class ParityTestBase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp(prefix="parity_test_")

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_pine(self, lines: list[str]) -> str:
        pine = os.path.join(self.tmp, "pine.log")
        with open(pine, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
        return pine

    def run_case(self, pine_lines: list[str], ea: dict | None = None, ea_run: str | None = None,
                 start: int = WIN_START, end: int = WIN_END, evidence: str | None = None,
                 config: str = CONFIG, skip: tuple[str, ...] = ()):
        pine = self.write_pine(pine_lines)
        ea_paths: list[str] = []
        if ea is not None:
            d = os.path.join(self.tmp, "ea")
            write_ea(d, ea, skip=skip)
            ea_paths = P.discover_ea_files(d, None)
        return P.analyse(config_id=config, pine_path=pine, ea_paths=ea_paths, ea_run=ea_run, start=str(start),
                         end=str(end), evidence_path=evidence)
