#!/usr/bin/env python3
"""Tao bo du lieu SYNTHETIC cho tools/parity.py. KHONG PHAI DU LIEU THAT.

Chay lai (tao lai dung cung noi dung):
    python tests/fixtures/synthetic/make_fixtures.py

Gia lap mot lan chay CONFIG V31-A-20261127 voi cac tinh huong co chu y:
  A  khop, TP1 va RUN deu cham TP          B  khop, hai leg cham SL
  C  chi co TV, khong co fill (NO_FILL)     D  chi co EA (EA_ONLY)
  E  cung khoa, nguoc huong (WRONG_DIRECTION)
  F  khop, SL ban dau lech 5.00 (vuot dung sai), TP1 lech 0.05 (trong dung sai)
  G  khop, EA co hai dong SIGNAL cung khoa (DUPLICATE_EA)
  H  khop, TV co hai ORDER cung khoa (DUPLICATE_TV)
  I  ngoai cua so (sau 27/11/2026 17:00 UTC)
  J  TV co, EA co dong SIGNAL hong (INVALID_DATA phia EA)
"""
from __future__ import annotations

import csv
import datetime as dt
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EA_DIR = os.path.join(HERE, "ea_csv_SYNTHETIC")
PINE_LOG = os.path.join(HERE, "pine_audit_SYNTHETIC.log")
TV_TRADES = os.path.join(HERE, "tv_list_of_trades_SYNTHETIC.csv")
EVIDENCE = os.path.join(HERE, "evidence_SYNTHETIC.csv")

CONFIG = "V31-A-20261127"
RUN = "1793600000"          # RUN_ID gia lap, khong phai thoi diem chay that
UTC = dt.timezone.utc


def ms(day: int, hour: int, minute: int) -> int:
    return int(dt.datetime(2026, 11, day, hour, minute, tzinfo=UTC).timestamp() * 1000)


def srv(t_ms: int) -> str:        # gio server GMT+2 (gia lap mua dong)
    return (dt.datetime.fromtimestamp(t_ms / 1000, tz=UTC) + dt.timedelta(hours=2)).strftime("%Y.%m.%d %H:%M")


def vn(t_ms: int) -> str:         # gio Viet Nam UTC+7
    return (dt.datetime.fromtimestamp(t_ms / 1000, tz=UTC) + dt.timedelta(hours=7)).strftime("%Y-%m-%d %H:%M")


def iso(t_ms: int) -> str:
    return dt.datetime.fromtimestamp(t_ms / 1000, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def f2(x: float) -> str:
    return f"{x:.2f}"


# Cac tinh huong. Gia tri la gia gia lap; ea_* la gia EA khi khac TV.
CASES = [
    dict(id="A", t=(3, 10, 0), d=1, tv=True, ea=True, entry=4000.20, sl=3990.00, tp1=4010.00, tp2=4020.00,
         outcome="TP"),
    dict(id="B", t=(4, 14, 0), d=-1, tv=True, ea=True, entry=3990.20, sl=4000.00, tp1=3980.00, tp2=3970.00,
         outcome="SL"),
    dict(id="C", t=(9, 8, 0), d=1, tv=True, ea=False, entry=4005.00, sl=3995.00, tp1=4015.00, tp2=4025.00,
         outcome=None, no_fill=True),
    dict(id="D", t=(12, 16, 0), d=-1, tv=False, ea=True, entry=3985.00, sl=3995.00, tp1=3975.00, tp2=3965.00,
         outcome=None),
    dict(id="E", t=(15, 9, 0), d=1, tv=True, ea=True, entry=4001.00, sl=3991.00, tp1=4011.00, tp2=4021.00,
         outcome=None, no_fill=True, ea_d=-1, ea_entry=4001.00, ea_sl=4011.00, ea_tp1=3991.00, ea_tp2=3981.00),
    dict(id="F", t=(18, 11, 0), d=1, tv=True, ea=True, entry=4002.00, sl=3992.00, tp1=4012.00, tp2=4022.00,
         outcome="TP", ea_sl=3997.00, ea_tp1=4012.05, ea_tp1_fill=4012.05),
    dict(id="G", t=(20, 13, 0), d=1, tv=True, ea=True, entry=4003.00, sl=3993.00, tp1=4013.00, tp2=4023.00,
         outcome="SL", ea_dup=True),
    dict(id="H", t=(24, 10, 0), d=-1, tv=True, ea=True, entry=3988.00, sl=3998.00, tp1=3978.00, tp2=3968.00,
         outcome="SL", tv_dup=True),
    dict(id="I", t=(28, 10, 0), d=-1, tv=True, ea=True, entry=3987.00, sl=3997.00, tp1=3977.00, tp2=3967.00,
         outcome="SL"),
    dict(id="J", t=(26, 15, 0), d=1, tv=True, ea=True, entry=4006.00, sl=3996.00, tp1=4016.00, tp2=4026.00,
         outcome=None, ea_broken=True),
]


def pine_lines() -> list[str]:
    lines = [
        "# SYNTHETIC - khong phai du lieu that. Sinh boi make_fixtures.py.",
        ",".join(["AUDIT2", "META", "3.1", "OANDA:XAUUSD", "5", "UTC", "USD", "0.01", "1", "0.01", "0.01",
                  "1.0", "0", "0.00", "0.00", "10000.00", str(ms(1, 17, 0)), str(ms(27, 17, 0))]),
        "AUDIT2,GAP,1000,1003",
    ]
    for c in CASES:
        key = ms(*c["t"])
        bar = key // 300000
        if c["tv"]:
            order = ["ORDER", str(key), str(bar), str(c["d"]), f2(c["entry"]), f2(c["entry"]), f2(c["sl"]),
                     "2.0", "1.0", "1.0", "100.00", f2(c["tp1"]), f2(c["tp2"]), "5.00", "10.00", "NA", "NA",
                     "50.00", "1.000"]
            lines.append("AUDIT2," + ",".join(order))
            if c.get("tv_dup"):
                lines.append("AUDIT2," + ",".join(order))
            if c.get("no_fill"):
                lines.append(f"AUDIT2,NO_FILL,{key},{bar}")
                continue
            fill = ["FILL", str(key), str(key - 600000), f2(c["entry"]), "0.00", "2.0", "10.00", "50.00",
                    "50.00", "100.00", "NA", f2(c["tp1"]), f2(c["tp2"])]
            lines.append("AUDIT2," + ",".join(fill))
            if c["outcome"] == "TP":
                tp1_exit, tp2_exit, why1, why2 = c["tp1"], c["tp2"], "TP1", "TP2"
                tp1_hit = "true"
            else:
                tp1_exit, tp2_exit, why1, why2 = c["sl"], c["sl"], "SL", "SL"
                tp1_hit = "false"
            leg1 = ["LEG", str(key), "1", str(key - 600000), str(key), "ENTRY", "TP1", why1, "1.0",
                    f2(c["entry"]), f2(tp1_exit), "50.00", "0.00", "0.00", "0.00", f2(c["sl"]), f2(c["tp1"]),
                    f2(c["tp2"])]
            leg2 = ["LEG", str(key), "2", str(key - 600000), str(key), "ENTRY", "RUN", why2, "1.0",
                    f2(c["entry"]), f2(tp2_exit), "50.00", "0.00", "0.00", "0.00", f2(c["sl"]), f2(c["tp1"]),
                    f2(c["tp2"])]
            if c["outcome"]:
                lines.append("AUDIT2," + ",".join(leg1))
                lines.append("AUDIT2," + ",".join(leg2))
            pos = ["POSITION", str(key), str(key - 600000), str(key), str(c["d"]), "ENTRY", f2(c["entry"]),
                   f2(c["entry"]), f2(c["sl"]), f2(c["sl"]), f2(c["tp1"]), f2(c["tp2"]), "2.0", "2.0", "2.0",
                   "50.00", "50.00", "100.00", "10.00", "0.20", "10.00", "0.00", "2", "NA", "NA", "2.00",
                   "2.00", tp1_hit, "false", "false", "0.00"]
            lines.append("AUDIT2," + ",".join(pos))
    lines.append("QTY_MISMATCH,1234,2.0,1.5")
    return lines


def ea_rows() -> dict[str, list[list[str]]]:
    rows: dict[str, list[list[str]]] = {k: [] for k in ("META", "BAR", "SIGNAL", "POSITION", "LEG", "SUMMARY")}
    meta = [("ea_version", "1.1.0-GD0"), ("preset", "A"), ("config_id", CONFIG), ("run_id", RUN),
            ("symbol", "XAUUSD"), ("period", "PERIOD_M5"), ("tick_size", "0.01"), ("point", "0.01"),
            ("digits", "2"), ("mode", "PAPER"), ("tester", "1"), ("real_trading_compiled", "0"),
            ("external_notify_compiled", "0"), ("start_server", "2026.11.02 00:00")]
    rows["META"] = [[k, v] for k, v in meta]
    spreads: list[float] = []
    for i, c in enumerate(CASES):
        if not c["ea"]:
            continue
        key = ms(*c["t"])
        d = c.get("ea_d", c["d"])
        entry = c.get("ea_entry", c["entry"])
        sl = c.get("ea_sl", c["sl"])
        tp1 = c.get("ea_tp1", c["tp1"])
        tp2 = c.get("ea_tp2", c["tp2"])
        sp = float(20 + 2 * i)
        spreads.append(sp)
        rows["BAR"].append([srv(key - 300000), str(key), "4000.00", "4001.00", "3999.00", "4000.50",
                            "4000.10", "3999.90", "4000.20", "5.00", "45.00", "0", "0", "0", "1", f"{sp:.0f}"])
        sig_row = [str(key), srv(key - 300000), srv(key), vn(key), str(d), "PAPER", f2(entry), f2(entry),
                   f2(entry), f2(sl), f2(tp1), f2(tp2), "10.00", "2.00", "1.00", "1.00", "50.00", "NA",
                   "5.00", "4000.00", "3999.00", f"{sp:.0f}"]
        if c.get("ea_broken"):
            sig_row = sig_row[:-1]          # thieu mot truong: dong hong, phai bi bao cao INVALID_DATA
        rows["SIGNAL"].append(sig_row)
        if c.get("ea_dup"):
            rows["SIGNAL"].append(list(sig_row))
        if c.get("ea_broken"):
            continue
        outcome = c["outcome"]
        if outcome == "TP":
            tp1_fill = c.get("ea_tp1_fill", tp1)
            tp2_fill = tp2
            tp1_hit, r_val, pnl = "1", "1.20", "120.00"
            leg_rows = [[str(key), "TP1", str(key), "TP1", f2(tp1_fill), "1.00"],
                        [str(key), "RUN", str(key), "TP2", f2(tp2_fill), "1.00"]]
            sl_final = sl
        elif outcome == "SL":
            tp1_fill, tp2_fill = "NA", "NA"
            tp1_hit, r_val, pnl = "0", "-1.00", "-50.00"
            leg_rows = [[str(key), "TP1", str(key), "SL", f2(sl), "-1.00"],
                        [str(key), "RUN", str(key), "SL", f2(sl), "-1.00"]]
            sl_final = sl
        else:
            tp1_fill, tp2_fill = "NA", "NA"
            tp1_hit, r_val, pnl = "0", "NA", "NA"
            leg_rows = []
            sl_final = sl
        if isinstance(tp1_fill, float):
            tp1_fill_txt = f2(tp1_fill)
        else:
            tp1_fill_txt = tp1_fill
        if isinstance(tp2_fill, float):
            tp2_fill_txt = f2(tp2_fill)
        else:
            tp2_fill_txt = tp2_fill
        rows["POSITION"].append([str(key), str(d), "PAPER", f2(entry), f2(sl), f2(sl_final), f2(tp1),
                                 tp1_fill_txt if tp1_fill_txt != "NA" else "NA", f2(tp2),
                                 tp2_fill_txt if tp2_fill_txt != "NA" else "NA", tp1_hit,
                                 "TP1" if outcome == "TP" else "NA", "TP2" if outcome == "TP" else "NA",
                                 str(key + 3600000), r_val, pnl, "10000.00"])
        for lr in leg_rows:
            rows["LEG"].append(lr)
    n = len(spreads)
    rows["SUMMARY"] = [["4", "2", "1", "0", "66.67", "1.20", "120.00", "10120.00", str(n),
                        f"{sorted(spreads)[n // 2]:.0f}", f"{min(spreads):.0f}", f"{max(spreads):.0f}", "points"]]
    return rows


def write_csv_crlf(path: str, header: list[str], rows: list[list[str]]) -> None:
    with open(path, "w", newline="", encoding="ascii") as fh:
        w = csv.writer(fh, lineterminator="\r\n")
        w.writerow(header)
        for r in rows:
            w.writerow(r)


def main() -> None:
    os.makedirs(EA_DIR, exist_ok=True)
    with open(PINE_LOG, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(pine_lines()) + "\n")

    from_ea = ea_rows()
    headers = {
        "META": ["key", "value"],
        "BAR": ["bar_open_server", "bar_close_utc_ms", "open", "high", "low", "close", "ema_fast", "ema_slow",
                "ema_trend", "atr", "chop", "cross_up", "cross_dn", "prev_x", "session_ok", "spread_pts"],
        "SIGNAL": ["signal_close_utc_ms", "bar_open_server", "signal_close_server", "signal_close_vn", "dir",
                   "mode", "signal_close_price", "entry_expected", "entry_sim", "sl_initial", "tp1_expected",
                   "tp2_expected", "risk_px", "lots_total", "lots_tp1", "lots_run", "risk_cash", "zone_level",
                   "atr", "ema_fast", "ema_slow", "spread_pts"],
        "POSITION": ["signal_close_utc_ms", "dir", "mode", "entry_sim", "sl_initial", "sl_final", "tp1_expected",
                     "tp1_fill", "tp2_expected", "tp2_fill", "tp1_hit", "part_why", "run_why",
                     "exit_bar_close_utc_ms", "R", "pnl_usd", "equity_paper"],
        "LEG": ["signal_close_utc_ms", "leg", "event_bar_close_utc_ms", "why", "fill", "leg_R"],
        "SUMMARY": ["positions", "win", "loss", "be", "winrate_pct", "sumR", "net_usd", "paper_equity",
                    "spread_n", "spread_median_pts", "spread_min_pts", "spread_max_pts", "spread_unit"],
    }
    headers["BAR"] = headers["BAR"]
    for kind, rows in from_ea.items():
        if kind == "META":
            hdr = headers["META"]
        else:
            hdr = headers[kind]
        full_rows = [[CONFIG, RUN] + r for r in rows]
        write_csv_crlf(os.path.join(EA_DIR, f"EMA920_v11_{CONFIG}_{RUN}_{kind}.csv"),
                       ["config_id", "run_id"] + hdr, full_rows)

    with open(TV_TRADES, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Trade #", "Type", "Signal", "Date and time", "Price USD"])
        n = 0
        for c in CASES:
            if not c["tv"]:
                continue
            key = ms(*c["t"])
            n += 1
            w.writerow([str(n), "Entry long" if c["d"] == 1 else "Entry short", "SYNTHETIC",
                        vn(key), f2(c["entry"])])

    with open(EVIDENCE, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["signal_close_utc_ms", "dir", "cause", "status", "evidence"])
        w.writerow([str(ms(9, 8, 0)), "1", "FILL", "HYPOTHESIS",
                    "SYNTHETIC: NO_FILL logged on this bar; hypothesis not verified"])


if __name__ == "__main__":
    main()
