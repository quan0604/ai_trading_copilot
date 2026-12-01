#!/usr/bin/env python3
"""Sinh fixture SYNTHETIC cho tools/parity.py va adapters (GD0-DATA-003/005). Du lieu gia.

Chay lai (xac dinh, lap lai duoc):  python tests/fixtures/synthetic/make_fixtures.py
Sinh:
  pine_audit_v311_SYNTHETIC.txt         Pine AUDIT2 v3.1.1 (META 18, POSITION 32, CONFIG_ID o cuoi)
  pine_audit_v311_PR1_SYNTHETIC.txt     Pine v3.1.1 fixture nguyen van tu PR #1, de test parser
  pine_audit_v31_legacy_SYNTHETIC.log   Pine v3.1 (META 17, POSITION 31): chi chan doan, ket qua UNVERIFIED
  ea_csv_SYNTHETIC/*.csv                EA 1.1: du 9 KIND, CRLF, ASCII
  evidence_SYNTHETIC.csv                1 dong bang chung gia (HYPOTHESIS)
  pine_tv_csv_{vi,en}_SYNTHETIC.csv     TradingView Date/Message CSV compatibility, BOM and quoted multiline fields
  feed_inspector_m5_SYNTHETIC.csv       Feed Inspector BAR contract, dot-date UTC Z, quoted notes and statuses
  tick_inventory_SYNTHETIC.csv          tick inventory parser and streaming duplicate/gap cases
Khop chuan: docs/contracts/pine_audit2_v311.md (PR #1) va docs/contracts/mt5_audit_v11.md (PR #2).
Ky vong khi chay parity voi cua so [SYN_START, SYN_END) va CONFIG V31-A-20261127:
  TV 5, EA 5, MATCHED 3 (A, B, F), TV_ONLY 1 (C), EA_ONLY 1 (D), WRONG_DIRECTION 1 (E), I ngoai cua so.
  F lech SL ban dau 0.50 (vuot dung sai 0.125).
"""
from __future__ import annotations

import csv
import datetime as dt
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = "V31-A-20261127"
RUN = "1793600000"
M5 = 300_000
STEP = 900_000
T0 = 1793700000000                      # khoa giao dich A (khop mau PR #1)
SYN_START = T0 - M5                     # cua so [SYN_START, SYN_END)
SYN_END = T0 + 6 * STEP
AUDIT_FROM = 1793552400000
AUDIT_TO = 1795798800000
UTC = dt.timezone.utc
HEADER = "# SYNTHETIC ONLY - fabricated values for schema/parser testing; not TradingView output or trading evidence."
PR1_PINE_FIXTURE = """# SYNTHETIC ONLY — fabricated values for schema/parser development; not TradingView output or trading evidence.
AUDIT2,META,3.1.1,OANDA:XAUUSD,5,UTC,USD,0.01,1,0.01,0.01,0.75,5,0,0,2500,1793552400000,1795798800000,V31-A-20261127
AUDIT2,ORDER,1793700000000,5979000,1,4000.00,4000.05,3990.00,2.0,1.0,1.0,100.00,4010.10,4020.15,5.00,10.00,NA,NA,20.20,1.000
AUDIT2,FILL,1793700000000,1793699400000,4000.05,0.00,2.0,10.05,20.10,20.20,100.00,NA,4010.10,4020.15
AUDIT2,LEG,1793700000000,0,1793699400000,1793700600000,Long,TP1,TP1,1.0,4000.05,4010.10,10.05,0.00,10.05,0.00,3990.00,4010.10,4020.15
AUDIT2,LEG,1793700000000,1,1793699400000,1793700900000,Long,RUN,TP2,1.0,4000.05,4020.15,20.10,0.00,20.10,0.00,4000.55,4010.10,4020.15
AUDIT2,POSITION,1793700000000,1793699400000,1793700900000,1,4000.00,4000.05,4000.05,3990.00,4000.55,4010.10,4020.15,2.0,2.0,2.0,20.10,20.20,100.00,30.15,1.50,30.15,0.00,2,NA,NA,2.00,2.01,true,false,false,0.00,V31-A-20261127
AUDIT2,RESEARCH_SUMMARY,1,1,0,0,NONE
AUDIT2,SUMMARY,1,2,30.15,30.15,0,false,0,0,0,0,0,0,0,0,0"""
PLAN_ENTRY, SL0, TP1, TP2 = 4000.05, 3990.00, 4010.10, 4020.15
FINAL_SL_TP = 4000.55

# Kich ban. outcome: tp (ca TP1 va RUN cham TP), sl (ca hai leg SL), None (khong co vi the dong).
SCENARIOS = [
    dict(name="A", i=0, outcome="tp", ea_dir=1, ea_sl_shift=0.0, tv=True, ea=True, fill=True),
    dict(name="B", i=1, outcome="sl", ea_dir=1, ea_sl_shift=0.0, tv=True, ea=True, fill=True),
    dict(name="C", i=2, outcome=None, ea_dir=None, ea_sl_shift=0.0, tv=True, ea=False, fill=False),
    dict(name="D", i=3, outcome=None, ea_dir=1, ea_sl_shift=0.0, tv=False, ea=True, fill=False),
    dict(name="E", i=4, outcome=None, ea_dir=-1, ea_sl_shift=0.0, tv=True, ea=True, fill=False),
    dict(name="F", i=5, outcome="sl", ea_dir=1, ea_sl_shift=0.50, tv=True, ea=True, fill=True),
    dict(name="I", i=6, outcome=None, ea_dir=None, ea_sl_shift=0.0, tv=True, ea=False, fill=False),
]

EA_HEADER = {
    "META": ["key", "value"],
    "BAR": ["bar_open_server", "bar_close_utc_ms", "open", "high", "low", "close", "ema_fast", "ema_slow",
            "ema_trend", "atr", "chop", "cross_up", "cross_dn", "prev_x", "session_ok", "spread_pts"],
    "CANDIDATE": ["signal_close_utc_ms", "bar_open_server", "dir", "result", "reasons", "close", "ema_fast",
                  "ema_slow", "atr", "chop", "sep_atr", "risk_atr", "ext_atr", "prev_x", "spread_pts"],
    "SIGNAL": ["signal_close_utc_ms", "bar_open_server", "signal_close_server", "signal_close_vn", "dir", "mode",
               "signal_close_price", "entry_expected", "entry_sim", "sl_initial", "tp1_expected", "tp2_expected",
               "risk_px", "qty_total_tv", "qty_tp1_tv", "qty_run_tv", "budget_tv", "risk_cash_tv", "unit_risk_tv",
               "zone_level", "atr", "ema_fast", "ema_slow", "spread_pts", "mt5_size_check"],
    "LEG": ["signal_close_utc_ms", "leg", "event_bar_close_utc_ms", "why", "fill", "leg_R", "expected_level",
            "fill_kind"],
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


def utc_text(ms: int, hours: int) -> str:
    return (dt.datetime.fromtimestamp(ms / 1000, tz=UTC) + dt.timedelta(hours=hours)).strftime("%Y.%m.%d %H:%M")


def pine_lines(official: bool) -> list[str]:
    lines = [HEADER]
    version = "3.1.1" if official else "3.1"
    cfg = [CONFIG] if official else []
    lines.append(",".join(["AUDIT2", "META", version, "OANDA:XAUUSD", "5", "UTC", "USD", "0.01", "1", "0.01",
                           "0.01", "0.75", "5", "0", "0", "2500", str(AUDIT_FROM), str(AUDIT_TO)] + cfg))
    n_pos = n_legs = n_nofill = 0
    for s in SCENARIOS:
        key = T0 + s["i"] * STEP
        if s["tv"]:
            lines.append(",".join(["AUDIT2", "ORDER", str(key), "5979000", "1", "4000.00", f"{PLAN_ENTRY:.2f}",
                                   f"{SL0:.2f}", "2.0", "1.0", "1.0", "100.00", f"{TP1:.2f}", f"{TP2:.2f}",
                                   "5.00", "10.00", "NA", "NA", "20.20", "1.000"]))
        if s["tv"] and s["fill"]:
            lines.append(",".join(["AUDIT2", "FILL", str(key), str(key - 600000), f"{PLAN_ENTRY:.2f}", "0.00",
                                   "2.0", "10.05", "20.10", "20.20", "100.00", "NA", f"{TP1:.2f}", f"{TP2:.2f}"]))
            tp = s["outcome"] == "tp"
            legs = [("TP1", "TP1" if tp else "SL", TP1 if tp else SL0),
                    ("RUN", "TP2" if tp else "SL", TP2 if tp else SL0)]
            for idx, (exit_id, why, px) in enumerate(legs):
                n_legs += 1
                lines.append(",".join(["AUDIT2", "LEG", str(key), str(idx), str(key - 600000), str(key), "Long",
                                       exit_id if tp else "SL", why, "1.0", f"{PLAN_ENTRY:.2f}", f"{px:.2f}",
                                       "10.05", "0.00", "10.05", "0.00", f"{SL0:.2f}", f"{TP1:.2f}",
                                       f"{TP2:.2f}"]))
            n_pos += 1
            final_sl = FINAL_SL_TP if tp else SL0
            lines.append(",".join(["AUDIT2", "POSITION", str(key), str(key - 600000), str(key), "1",
                                   "4000.00", f"{PLAN_ENTRY:.2f}", f"{PLAN_ENTRY:.2f}", f"{SL0:.2f}",
                                   f"{final_sl:.2f}", f"{TP1:.2f}", f"{TP2:.2f}", "2.0", "2.0", "2.0", "20.10",
                                   "20.20", "100.00", "30.15" if tp else "-20.10", "1.50" if tp else "-1.00",
                                   "30.15" if tp else "-20.10", "0.00", "2", "NA", "NA", "2.00", "2.01",
                                   "true" if tp else "false", "false", "false", "0.00"] + cfg))
        elif s["tv"]:
            lines.append(",".join(["AUDIT2", "NO_FILL", str(key), "5979000"]))
            n_nofill += 1
    lines.append("AUDIT2,RESEARCH_SUMMARY,6,6,0,0,NONE")
    # SUMMARY fields 6..9 precede rejectedOrders; NO_FILL contributes to rejectedOrders.
    summary = [str(n_pos), str(n_legs), "30.15", "30.15", "0", "false"] + ["0"] * 4 + [str(n_nofill)] + ["0"] * 4
    lines.append("AUDIT2,SUMMARY," + ",".join(summary))
    return lines


def ea_kinds() -> dict[str, list[list[str]]]:
    kinds: dict[str, list[list[str]]] = {k: [] for k in EA_HEADER}
    kinds["META"] = [[k, v] for k, v in [
        ("ea_version", "1.1.1-GD0"), ("run_id_source", "PO_INPUT"), ("preset", "A"), ("config_id", CONFIG),
        ("run_id", RUN), ("symbol", "XAUUSD"), ("period", "M5"), ("mode", "PAPER"), ("tester", "1"),
        ("start_server", utc_text(SYN_START, 2)), ("real_trading_compiled", "0"),
        ("external_notify_compiled", "0"), ("server_tz", "GMT+2"), ("server_gmt_fixed", "0"),
        ("mt5_point", "0.01"), ("mt5_tick_size", "0.01"), ("mt5_digits", "2"), ("tv_tick_size", "0.01"),
        ("tv_qty_step", "0.01"), ("tv_qty_step_source", "INPUT_QTYSTEP"), ("tv_point_value", "1"),
        ("tv_fx_rate", "1.0"), ("tv_slip_px", "0.05"), ("tv_initial_capital", "2500"),
        ("parity_claim", "UNVERIFIED")]]
    bars = []
    k = SYN_START
    while k < SYN_END:
        bars.append([utc_text(k - M5, 2), str(k), "4000.00", "4001.00", "3999.00", "4000.50", "4000.10",
                     "3999.90", "4000.20", "5.00", "45.00", "0", "0", "0", "1", "25"])
        k += M5
    kinds["BAR"] = bars
    n_pos = 0
    for s in SCENARIOS:
        if not s["ea"]:
            continue
        key = T0 + s["i"] * STEP
        direction = s["ea_dir"]
        sig_sl = SL0 + s["ea_sl_shift"]
        kinds["SIGNAL"].append([str(key), utc_text(key - M5, 2), utc_text(key, 2), utc_text(key, 7),
                                str(direction), "PAPER", f"{PLAN_ENTRY:.2f}", f"{PLAN_ENTRY:.2f}",
                                f"{PLAN_ENTRY:.2f}", f"{sig_sl:.2f}", f"{TP1:.2f}", f"{TP2:.2f}", "10.00",
                                "2.00", "1.00", "1.00", "50.00", "50.00", "5.00", "NA", "5.00", "4000.00",
                                "3999.00", "25", "OK"])
        if s["outcome"] and direction == 1 and s["fill"]:
            n_pos += 1
            tp = s["outcome"] == "tp"
            kinds["LEG"].append([str(key), "TP1", str(key + M5), "TP1" if tp else "SL",
                                 f"{TP1 if tp else SL0:.2f}", "1.00", f"{TP1:.2f}",
                                 "LIMIT_LEVEL" if tp else "STOP_LEVEL_SLIP"])
            kinds["LEG"].append([str(key), "RUN", str(key + 2 * M5), "TP2" if tp else "SL",
                                 f"{TP2 if tp else SL0:.2f}", "1.00", f"{TP2:.2f}",
                                 "LIMIT_LEVEL" if tp else "STOP_LEVEL_SLIP"])
            kinds["POSITION"].append([
                str(key), str(direction), "PAPER", f"{PLAN_ENTRY:.2f}", f"{SL0:.2f}",
                f"{FINAL_SL_TP if tp else SL0:.2f}", f"{TP1:.2f}", f"{TP1:.2f}",
                f"{TP1:.2f}" if tp else "NA", f"{TP2:.2f}", f"{TP2:.2f}",
                f"{TP2:.2f}" if tp else "NA", "1" if tp else "0", "TP1" if tp else "SL",
                "TP2" if tp else "SL", str(key + 2 * M5), "1.50" if tp else "-1.00",
                "30.15" if tp else "-20.10", "10030.15"])
    kinds["SUMMARY"] = [[
        str(n_pos), "1", "2", "0", "33.33", "0.50", "10.05", "10010.05", str(len(bars)), "25", "25", "25",
        "points", "FLAT", "PROGRAM", str(SYN_START), str(SYN_END - M5), str(len(bars)), "0", "0", "0", "0",
        "0", "0", "1", "NONE"]]
    return kinds


def write_ea(dirpath: str) -> None:
    os.makedirs(dirpath, exist_ok=True)
    for kind, rows in ea_kinds().items():
        path = os.path.join(dirpath, f"EMA920_v11_{CONFIG}_{RUN}_{kind}.csv")
        with open(path, "w", encoding="ascii", newline="") as fh:
            fh.write(",".join(["config_id", "run_id"] + EA_HEADER[kind]) + "\r\n")
            for r in rows:
                fh.write(",".join([CONFIG, RUN] + r) + "\r\n")


def main() -> None:
    with open(os.path.join(HERE, "pine_audit_v311_SYNTHETIC.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(pine_lines(official=True)) + "\n")
    with open(os.path.join(HERE, "pine_audit_v311_PR1_SYNTHETIC.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(PR1_PINE_FIXTURE)
    with open(os.path.join(HERE, "pine_audit_v31_legacy_SYNTHETIC.log"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(pine_lines(official=False)) + "\n")
    write_ea(os.path.join(HERE, "ea_csv_SYNTHETIC"))
    key_c = T0 + 2 * STEP
    with open(os.path.join(HERE, "evidence_SYNTHETIC.csv"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("signal_close_utc_ms,dir,cause,status,evidence\n")
        fh.write(f"{key_c},1,FILL,HYPOTHESIS,SYNTHETIC NO_FILL can kiem tra mo phong khop\n")

    # GD0-DATA-005: TradingView CSV export compatibility. Date values intentionally
    # do not encode AUDIT2 signal times; the Message payload is authoritative.
    for suffix, header in (("vi", ["Ngày", "Tin nhắn"]), ("en", ["Date", "Message"])):
        path = os.path.join(HERE, f"pine_tv_csv_{suffix}_SYNTHETIC.csv")
        with open(path, "w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.writer(fh, lineterminator="\r\n")
            writer.writerow(header)
            for index, line in enumerate(pine_lines(official=True), 1):
                message = f'export note, with "quotes"\r\n{line}' if index == 1 else line
                writer.writerow([f"2099-01-01 00:{index:02d}", message])

    m5_path = os.path.join(HERE, "feed_inspector_m5_SYNTHETIC.csv")
    m5_header = ["record_type", "bar_open_server", "bar_open_utc", "bar_close_server", "bar_close_utc",
                 "open", "high", "low", "close", "tick_volume", "real_volume", "spread_points", "note"]
    m5_rows = [
        ["BAR", "2026.11.01 19:00:00", "2026.11.01 17:00:00Z", "2026.11.01 19:05:00", "2026.11.01 17:05:00Z",
         "100", "102", "99", "101", "10", "0", "20", 'quoted note, says "synthetic"'],
        ["BAR", "2026.11.01 19:05:00", "2026.11.01 17:05:00Z", "2026.11.01 19:10:00", "2026.11.01 17:10:00Z",
         "101", "103", "100", "102", "11", "0", "21", "synthetic OHLC difference"],
        ["QUERY_ERROR", "", "", "", "", "", "", "", "", "", "", "", 'Error 4403, "query failed"'],
        ["BAR", "2026.11.01 01:00:00", "DST_AMBIGUOUS", "2026.11.01 01:05:00", "DST_AMBIGUOUS",
         "", "", "", "", "0", "0", "0", "ambiguous server time"],
        ["BAR", "2026.11.01 19:00:00", "2026.11.01 17:00:00Z", "2026.11.01 19:05:00", "2026.11.01 17:05:00Z",
         "100", "102", "99", "101", "10", "0", "20", "duplicate close; synthetic only"],
        ["RUN_STATUS", "NA", "NA", "NA", "NA", "NA", "NA", "NA", "NA", "0", "0", "0", "SYNTHETIC COMPLETE"],
        ["FUTURE_ROW", "", "", "", "", "", "", "", "", "", "", "", "synthetic unknown type"],
    ]
    with open(m5_path, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\r\n")
        writer.writerow(m5_header)
        writer.writerows(m5_rows)

    tick_path = os.path.join(HERE, "tick_inventory_SYNTHETIC.csv")
    with open(tick_path, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\r\n")
        writer.writerow(["time", "bid", "ask"])
        writer.writerows([
            ["2026-11-01T17:00:00Z", "100", "100"],
            ["2026-11-01T17:00:00Z", "100", "100"],
            ["2026-11-01T17:00:01Z", "101", "100"],
            ["2026-11-01T17:00:01.500000Z", "100", "100.25"],
            ["2026-11-01T17:10:00Z", "100", "100.50"],
            ["2026-11-01T17:09:00Z", "99", "99.25"],
            ["not-a-timestamp", "100", "100.1"],
            ["2026-11-01T17:10:01Z", "bad", "100.1"],
        ])


if __name__ == "__main__":
    main()
