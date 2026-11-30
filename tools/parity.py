#!/usr/bin/env python3
"""GD0 strategy parity analyzer (GD0-DATA-001).

Doi chieu 3 nguon cho mot CONFIG_ID va mot khoang thoi gian:

* Pine AUDIT2 (log Pine Logs xuat tu TradingView, baseline v3.1). ORDER la nguon tin hieu.
  FILL, LEG, POSITION la du lieu bo tro. pKey = time_close (ms UTC).
  Pine v3.1 META KHONG co CONFIG_ID: CONFIG_ID lay tu --config-id va se duoc ghi la UNVERIFIED.
* MT5 EA v1.1 CSV (hop dong docs/contracts/mt5_audit_v11.md). SIGNAL la nguon tin hieu.
  signal_close_utc_ms la khoa lien ket, dung truc tiep (khong dich thoi gian).
* (Tuy chon) TradingView "List of trades": chi dem so entry de tham khao. Dinh dang cot la gia dinh.

Khoa khop: CONFIG_ID + signal_close_utc_ms + huong. Khop 1-1, khong dung sai thoi gian.
Chi dung thu vien chuan. XLSX can openpyxl (tuy chon, khong cai toan he thong).

Script khong sua EA, Pine hay baseline. Khong tuyen bo Gate PASS/FAIL.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import os
import re
import statistics
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

TOOL_VERSION = "0.1.0-GD0"
DEFAULT_FROM = "2026-11-01T17:00:00Z"  # 02/11/2026 00:00 Asia/Ho_Chi_Minh, bao gom
DEFAULT_TO = "2026-11-27T17:00:00Z"    # 28/11/2026 00:00 Asia/Ho_Chi_Minh, loai tru
JACCARD_TECH_THRESHOLD = 0.90          # nguong ky thuat do Leader de xuat, KHONG phai Gate
M5_MS = 300_000
MINUTE_MS = 60_000
MIN_VALID_MS = 10**11                  # duoi gia tri nay gan nhu chac chan la giay, khong phai ms
CONFIG_RE = re.compile(r"^(V31-[AB]-\d{8}|CUSTOM)$")
EA_FILE_RE = re.compile(r"^EMA920_v11_(?P<cfg>[A-Za-z0-9-]+)_(?P<run>\d+)_(?P<kind>[A-Z_]+)\.csv$")
PLAIN_WARN_RE = re.compile(r"\b(QTY_MISMATCH|RECOVERY),")

# Phan loai
MATCHED = "MATCHED"
TV_ONLY = "TV_ONLY"
EA_ONLY = "EA_ONLY"
WRONG_DIRECTION = "WRONG_DIRECTION"
DUPLICATE_TV = "DUPLICATE_TV"
DUPLICATE_EA = "DUPLICATE_EA"
INVALID_DATA = "INVALID_DATA"
CLASSES = [MATCHED, TV_ONLY, EA_ONLY, WRONG_DIRECTION, DUPLICATE_TV, DUPLICATE_EA]

# Nguyen nhan: chi gan khi co bang chung trong file --evidence
CAUSES = ["FEED", "TIMEZONE", "ATR", "EMA", "PIVOT", "PDHL", "FILL", "SIZE",
          "POSITION_STATE", "CODE", "UNKNOWN"]
CAUSE_STATUS = ["CONFIRMED", "HYPOTHESIS", "OPEN"]

# So truong (ke ca tien to kind) cua tung loai dong Pine AUDIT2, lay tu cac mang f_emit trong baseline.
PINE_LEN = {"META": 17, "ORDER": 19, "FILL": 13, "LEG": 18, "POSITION": 31}

# Header EA theo hop dong (sau hai cot config_id, run_id). Phai khop mt5_audit_v11.md muc 5.
EA_HEADERS: dict[str, list[str]] = {
    "META": ["key", "value"],
    "BAR": ["bar_open_server", "bar_close_utc_ms", "open", "high", "low", "close", "ema_fast", "ema_slow",
            "ema_trend", "atr", "chop", "cross_up", "cross_dn", "prev_x", "session_ok", "spread_pts"],
    "CANDIDATE": ["signal_close_utc_ms", "bar_open_server", "dir", "result", "reasons", "close", "ema_fast",
                  "ema_slow", "atr", "chop", "sep_atr", "risk_atr", "ext_atr", "prev_x", "spread_pts"],
    "SIGNAL": ["signal_close_utc_ms", "bar_open_server", "signal_close_server", "signal_close_vn", "dir", "mode",
               "signal_close_price", "entry_expected", "entry_sim", "sl_initial", "tp1_expected", "tp2_expected",
               "risk_px", "lots_total", "lots_tp1", "lots_run", "risk_cash", "zone_level", "atr", "ema_fast",
               "ema_slow", "spread_pts"],
    "LEG": ["signal_close_utc_ms", "leg", "event_bar_close_utc_ms", "why", "fill", "leg_R"],
    "SLMOVE": ["signal_close_utc_ms", "event_bar_close_utc_ms", "old_sl", "new_sl", "ext_extreme"],
    "POSITION": ["signal_close_utc_ms", "dir", "mode", "entry_sim", "sl_initial", "sl_final", "tp1_expected",
                 "tp1_fill", "tp2_expected", "tp2_fill", "tp1_hit", "part_why", "run_why",
                 "exit_bar_close_utc_ms", "R", "pnl_usd", "equity_paper"],
    "SIZE_REJECT": ["event_bar_close_utc_ms", "dir", "lots", "dist_px", "budget_usd"],
    "SUMMARY": ["positions", "win", "loss", "be", "winrate_pct", "sumR", "net_usd", "paper_equity", "spread_n",
                "spread_median_pts", "spread_min_pts", "spread_max_pts", "spread_unit"],
}

# Cac muc so sanh gia: (ten, truong TV, truong EA, giai doan)
LEVEL_CHECKS = [
    ("entry_expected", "planned_entry", "entry_expected", "du kien"),
    ("sl_initial", "sl", "sl_initial", "du kien"),
    ("tp1_expected", "tp1", "tp1_expected", "du kien"),
    ("tp2_expected", "runTP", "tp2_expected", "du kien"),
    ("entry_fill", "entry_fill", "entry_sim", "sau fill"),
    ("tp1_fill", "tp1_fill", "tp1_fill", "sau fill"),
    ("tp2_fill", "tp2_fill", "tp2_fill", "sau fill"),
    ("sl_final", "sl_final", "sl_final", "sau fill"),
]


class InvalidData(Exception):
    """Ban ghi khong dung duoc. Duoc bao cao la INVALID_DATA, khong bi bo qua im lang."""


class UsageError(Exception):
    """Khong the phan tich: thieu file, lan chay bi tron, tham so sai."""


@dataclass
class Rec:
    source: str            # "TV" hoac "EA"
    config_id: str
    key: int               # signal_close_utc_ms (Pine pKey hoac EA signal key)
    direction: int         # 1 long, -1 short
    ref: str               # file:dong de truy vet
    run_id: str = ""
    vals: dict[str, Any] = field(default_factory=dict)


@dataclass
class Invalid:
    source: str
    ref: str
    reason: str
    raw: str = ""


@dataclass
class Pair:
    tv: Rec | None
    ea: Rec | None
    cls: str


# ----------------------------------------------------------------------------
# Tien ich phan tich
# ----------------------------------------------------------------------------

def read_text(path: str) -> str:
    """Doc van ban. Xu ly BOM UTF-8, BOM UTF-16 (Pine Logs xuat tren Windows) va UTF-8."""
    with open(path, "rb") as fh:
        raw = fh.read()
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16")
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InvalidData(f"{path}: khong phai UTF-8 hoac UTF-16 ({exc})") from exc


def parse_time_ms(value: str | int) -> int:
    """Chap nhan epoch mili giay (so nguyen) hoac ISO 8601 co Z/offset. Tra ve ms UTC."""
    if isinstance(value, bool):
        raise ValueError("kieu boolean khong phai thoi gian")
    if isinstance(value, int):
        ms = value
    else:
        text = str(value).strip()
        if re.fullmatch(r"-?\d+", text):
            ms = int(text)
        else:
            try:
                parsed = dt.datetime.fromisoformat(text)
            except ValueError as exc:
                raise ValueError(f"thoi gian khong hop le '{text}'") from exc
            if parsed.tzinfo is None:
                raise ValueError(f"thoi gian '{text}' thieu múi giờ (dung Z hoac offset)")
            ms = int(round(parsed.timestamp() * 1000))
    if ms < MIN_VALID_MS:
        raise ValueError(f"gia tri {ms} giong giay, can mili giay")
    return ms


def ms_to_iso(ms: int) -> str:
    return dt.datetime.fromtimestamp(ms / 1000, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_key(raw: Any, *, m5: bool = True) -> int:
    """signal_close_utc_ms / pKey: so nguyen mili giay, can chinh theo phut (M5: theo 5 phut)."""
    text = str(raw).strip()
    if not re.fullmatch(r"-?\d+", text):
        raise InvalidData(f"khoa '{text}' khong phai so nguyen mili giay")
    ms = int(text)
    if ms < MIN_VALID_MS:
        raise InvalidData(f"khoa {ms} giong giay, can mili giay")
    if ms % MINUTE_MS != 0:
        raise InvalidData(f"khoa {ms} khong can chinh theo phut")
    if m5 and ms % M5_MS != 0:
        raise InvalidData(f"khoa {ms} khong phai thoi diem dong nen M5")
    return ms


def parse_dir(raw: Any) -> int:
    text = str(raw).strip()
    if text in ("1", "1.0"):
        return 1
    if text in ("-1", "-1.0"):
        return -1
    raise InvalidData(f"huong '{text}' khong phai 1 hoac -1")


def num(raw: Any) -> float | None:
    """So hoac None. Pine va EA ghi NA cho gia tri thieu."""
    if raw is None:
        return None
    text = str(raw).strip()
    if text in ("", "NA", "na", "nan", "-"):
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _price(v: float | None) -> float | None:
    """Gia phai duong. 0 hoac am duoc coi la khong co muc (NA)."""
    return v if (v is not None and v > 0) else None


def in_window(ms: int, start_ms: int, end_ms: int) -> bool:
    return start_ms <= ms < end_ms


def _check_len(body: list[str], expected: int, ref: str) -> None:
    if len(body) != expected:
        raise InvalidData(f"{body[0]} co {len(body)} truong, can {expected} (dong bi cat?)")


# ----------------------------------------------------------------------------
# Pine AUDIT2
# ----------------------------------------------------------------------------

@dataclass
class PineData:
    path: str
    meta: dict[str, str] | None = None
    config_in_meta: str | None = None
    orders: list[Rec] = field(default_factory=list)
    fills: dict[int, list[dict[str, Any]]] = field(default_factory=lambda: defaultdict(list))
    legs: dict[int, list[dict[str, Any]]] = field(default_factory=lambda: defaultdict(list))
    positions: dict[int, list[dict[str, Any]]] = field(default_factory=lambda: defaultdict(list))
    gaps: list[str] = field(default_factory=list)
    no_fill: list[str] = field(default_factory=list)
    warnings: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    other_kinds: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    invalid: list[Invalid] = field(default_factory=list)
    audit_lines: int = 0


def load_pine(path: str, config_id: str) -> PineData:
    data = PineData(path=path)
    for n, line in enumerate(read_text(path).splitlines(), 1):
        ref = f"{path}:{n}"
        if "AUDIT2," not in line:
            warn = PLAIN_WARN_RE.search(line)
            if warn:
                data.warnings[warn.group(1)] += 1
            continue
        data.audit_lines += 1
        body = line[line.index("AUDIT2,") + len("AUDIT2,"):].strip().split(",")
        kind = body[0]
        try:
            if kind == "META":
                _pine_meta(data, body, ref)
            elif kind == "ORDER":
                _pine_order(data, body, ref, config_id)
            elif kind == "FILL":
                _check_len(body, PINE_LEN["FILL"], ref)
                data.fills[parse_key(body[1])].append({"ref": ref, "entry": num(body[3]), "qty": num(body[5])})
            elif kind == "LEG":
                _check_len(body, PINE_LEN["LEG"], ref)
                if body[1] == "NA":          # own = false: leg cua lenh khong do chien luoc nay mo
                    data.other_kinds["LEG_NOT_OWN"] += 1
                    continue
                data.legs[parse_key(body[1])].append({
                    "ref": ref, "eid": body[6].strip(), "why": body[7].strip(), "exit_price": num(body[10])})
            elif kind == "POSITION":
                _check_len(body, PINE_LEN["POSITION"], ref)
                data.positions[parse_key(body[1])].append({
                    "ref": ref, "dir": body[4].strip(), "sl0": num(body[8]), "sl": num(body[9]),
                    "tp1": num(body[10]), "runTP": num(body[11]), "tp1_hit": body[27].strip()})
            elif kind == "GAP":
                data.gaps.append(ref)
            elif kind == "NO_FILL":
                data.no_fill.append(ref)
            else:
                data.other_kinds[kind] += 1
        except (InvalidData, ValueError, IndexError) as exc:
            data.invalid.append(Invalid("PINE", ref, str(exc), line.strip()[:200]))
    if data.meta is None:
        data.invalid.append(Invalid("PINE", path, "Thieu dong AUDIT2 META (log bi cat hoac sai file)"))
    return data


def _pine_meta(data: PineData, body: list[str], ref: str) -> None:
    _check_len(body, PINE_LEN["META"], ref)
    data.meta = {
        "version": body[1], "ticker": body[2], "timeframe": body[3], "timezone": body[4],
        "currency": body[5], "mintick": body[6], "pointvalue": body[7], "mincontract": body[8],
        "qty_step": body[9], "risk_pct": body[10], "slip_ticks": body[11], "extra_stop_px": body[12],
        "fee_reserve": body[13], "initial_capital": body[14], "audit_from": body[15], "audit_to": body[16],
    }
    # Baseline v3.1 khong co CONFIG_ID trong META. Chi nhan dien neu co mot token dung dinh dang.
    for token in body[1:]:
        if CONFIG_RE.match(token.strip()):
            data.config_in_meta = token.strip()


def _pine_order(data: PineData, body: list[str], ref: str, config_id: str) -> None:
    _check_len(body, PINE_LEN["ORDER"], ref)
    data.orders.append(Rec(
        source="TV", config_id=config_id, key=parse_key(body[1]), direction=parse_dir(body[3]), ref=ref,
        vals={"close": num(body[4]), "planned_entry": num(body[5]), "sl": num(body[6]), "qty": num(body[7]),
              "tp1": num(body[11]), "runTP": num(body[12]), "atr": num(body[13])},
    ))


def attach_pine(data: PineData) -> list[Invalid]:
    """Gan FILL, LEG (chi leg TP) va POSITION vao tung ORDER. Ban ghi mo coi va trung lap duoc bao cao."""
    invalid: list[Invalid] = []
    order_keys = {o.key for o in data.orders}
    for table in (data.fills, data.legs, data.positions):
        for key, items in table.items():
            if key not in order_keys:
                invalid += [Invalid("PINE", it["ref"], f"ban ghi mo coi: khong co ORDER cho khoa {key}")
                            for it in items]
    for table, kind in ((data.fills, "FILL"), (data.positions, "POSITION")):
        for key, items in table.items():
            if len(items) > 1:
                invalid.append(Invalid("PINE", items[1]["ref"], f"{kind} trung lap cho khoa {key}"))
    for o in data.orders:
        fills = data.fills.get(o.key, [])
        if fills:
            o.vals["entry_fill"] = fills[0]["entry"]
        # TP1 = leg TP1 khi thoat tai TP1. TP2 = leg RUN khi thoat tai TP2. Leg SL khong phai TP.
        for leg in data.legs.get(o.key, []):
            if leg["eid"] == "TP1" and leg["why"] == "TP1":
                o.vals["tp1_fill"] = leg["exit_price"]
            elif leg["eid"] == "RUN" and leg["why"] == "TP2":
                o.vals["tp2_fill"] = leg["exit_price"]
        pos = data.positions.get(o.key, [])
        if pos:
            o.vals["sl_final"] = pos[0]["sl"]
    return invalid


# ----------------------------------------------------------------------------
# MT5 EA CSV
# ----------------------------------------------------------------------------

@dataclass
class EAData:
    config_id: str
    run_id: str
    files: list[str] = field(default_factory=list)
    meta: dict[str, str] = field(default_factory=dict)
    summary: dict[str, str] = field(default_factory=dict)
    signals: list[Rec] = field(default_factory=list)
    positions: dict[int, dict[str, Any]] = field(default_factory=dict)
    legs: dict[tuple[int, str], dict[str, Any]] = field(default_factory=dict)
    bar_spreads: list[tuple[int, float]] = field(default_factory=list)   # (bar_close_utc_ms, spread_pts)
    invalid: list[Invalid] = field(default_factory=list)


def discover_ea_files(ea_dir: str | None, ea_files: list[str] | None) -> list[str]:
    files: list[str] = []
    if ea_dir:
        if not os.path.isdir(ea_dir):
            raise UsageError(f"khong tim thay --ea-dir: {ea_dir}")
        files += [os.path.join(ea_dir, name) for name in sorted(os.listdir(ea_dir)) if EA_FILE_RE.match(name)]
    files += list(ea_files or [])
    return files


def load_ea(paths: list[str], config_id: str, run_id: str | None) -> tuple[EAData, list[str]]:
    """Nhom file theo RUN_ID (lay tu ten file). Khong tron nhieu lan chay neu khong chi dinh --ea-run-id."""
    by_run: dict[str, list[str]] = defaultdict(list)
    bad_names: list[Invalid] = []
    for p in paths:
        m = EA_FILE_RE.match(os.path.basename(p))
        if not m:
            bad_names.append(Invalid("EA", p, "ten file khong dung mau EMA920_v11_<CONFIG_ID>_<RUN_ID>_<KIND>.csv"))
            continue
        if m.group("cfg") != config_id:
            bad_names.append(Invalid("EA", p, f"CONFIG_ID trong ten file ({m.group('cfg')}) khac --config-id ({config_id})"))
            continue
        by_run[m.group("run")].append(p)
    if run_id is None:
        if not by_run:
            raise UsageError(f"khong co file EA nao cho CONFIG_ID {config_id}")
        if len(by_run) > 1:
            raise UsageError(
                f"file EA co {len(by_run)} lan chay cho {config_id} ({', '.join(sorted(by_run))}). "
                "Dung --ea-run-id de chon mot lan chay. Khong tron cac lan chay.")
        run_id = next(iter(by_run))
    elif run_id not in by_run:
        raise UsageError(f"khong co file EA cho CONFIG_ID {config_id} va RUN_ID {run_id}")
    ea = EAData(config_id=config_id, run_id=run_id, files=sorted(by_run[run_id]))
    ea.invalid.extend(bad_names)
    ignored = [p for rid, ps in by_run.items() if rid != run_id for p in ps]
    for p in ea.files:
        _load_ea_file(ea, p, config_id, run_id)
    _check_ea_orphans(ea)
    return ea, ignored


def _read_csv_rows(path: str) -> tuple[list[str], list[list[str]]]:
    rows = list(csv.reader(io.StringIO(read_text(path))))
    if not rows:
        raise InvalidData("file rong")
    return [h.strip() for h in rows[0]], rows[1:]


def _load_ea_file(ea: EAData, path: str, config_id: str, run_id: str) -> None:
    kind = EA_FILE_RE.match(os.path.basename(path)).group("kind")
    if kind not in EA_HEADERS:
        ea.invalid.append(Invalid("EA", path, f"KIND khong biet: {kind}"))
        return
    try:
        header, rows = _read_csv_rows(path)
    except (InvalidData, csv.Error, OSError) as exc:
        ea.invalid.append(Invalid("EA", path, f"khong doc duoc CSV: {exc}"))
        return
    expected = ["config_id", "run_id"] + EA_HEADERS[kind]
    if header != expected:
        ea.invalid.append(Invalid("EA", path, f"header {kind} khong dung hop dong (co {len(header)} cot, can {len(expected)})"))
        return
    idx = {name: i for i, name in enumerate(expected)}
    for n, row in enumerate(rows, 2):
        ref = f"{path}:{n}"
        if len(row) != len(expected):
            ea.invalid.append(Invalid("EA", ref, f"dong {kind} co {len(row)} truong, can {len(expected)}", ",".join(row)[:200]))
            continue
        if row[idx["config_id"]] != config_id:
            ea.invalid.append(Invalid("EA", ref, f"config_id dong ({row[idx['config_id']]}) khac {config_id}"))
            continue
        if row[idx["run_id"]] != run_id:
            ea.invalid.append(Invalid("EA", ref, f"run_id dong ({row[idx['run_id']]}) khac run cua file ({run_id})"))
            continue
        try:
            _ea_row(ea, kind, row, idx, ref, config_id, run_id)
        except (InvalidData, ValueError) as exc:
            ea.invalid.append(Invalid("EA", ref, str(exc), ",".join(row)[:200]))


def _ea_row(ea: EAData, kind: str, row: list[str], idx: dict[str, int], ref: str, config_id: str, run_id: str) -> None:
    def get(name: str) -> str:
        return row[idx[name]].strip()

    if kind == "META":
        ea.meta[get("key")] = get("value")
    elif kind == "SUMMARY":
        ea.summary = {name: get(name) for name in EA_HEADERS["SUMMARY"]}
    elif kind == "BAR":
        bar_close = parse_key(get("bar_close_utc_ms"), m5=False)
        sp = num(get("spread_pts"))
        if sp is None:
            raise InvalidData("BAR thieu spread_pts")
        ea.bar_spreads.append((bar_close, sp))
    elif kind == "SIGNAL":
        ea.signals.append(Rec(
            source="EA", config_id=config_id, key=parse_key(get("signal_close_utc_ms")),
            direction=parse_dir(get("dir")), ref=ref, run_id=run_id,
            vals={"entry_expected": num(get("entry_expected")), "entry_sim": num(get("entry_sim")),
                  "sl_initial": num(get("sl_initial")), "tp1_expected": num(get("tp1_expected")),
                  "tp2_expected": num(get("tp2_expected")), "spread_pts": num(get("spread_pts")),
                  "mode": get("mode")},
        ))
    elif kind == "POSITION":
        key = parse_key(get("signal_close_utc_ms"))
        if key in ea.positions:
            raise InvalidData(f"POSITION trung khoa {key}")
        ea.positions[key] = {"ref": ref, "tp1_fill": num(get("tp1_fill")), "tp2_fill": num(get("tp2_fill")),
                             "sl_final": num(get("sl_final")), "tp1_hit": get("tp1_hit")}
    elif kind == "LEG":
        key = parse_key(get("signal_close_utc_ms"))
        ea.legs[(key, get("leg"))] = {"ref": ref, "why": get("why"), "fill": num(get("fill"))}


def _check_ea_orphans(ea: EAData) -> None:
    keys = {s.key for s in ea.signals}
    for key, p in ea.positions.items():
        if key not in keys:
            ea.invalid.append(Invalid("EA", p["ref"], f"POSITION khong co SIGNAL (khoa {key})"))
    for (key, leg), p in ea.legs.items():
        if key not in keys:
            ea.invalid.append(Invalid("EA", p["ref"], f"LEG {leg} khong co SIGNAL (khoa {key})"))


def attach_ea(ea: EAData) -> None:
    """Dua gia khop tu POSITION vao SIGNAL cung khoa."""
    for s in ea.signals:
        pos = ea.positions.get(s.key)
        if pos:
            s.vals.update({"tp1_fill": pos["tp1_fill"], "tp2_fill": pos["tp2_fill"], "sl_final": pos["sl_final"]})


# ----------------------------------------------------------------------------
# TradingView List of trades (bo sung, chi dem)
# ----------------------------------------------------------------------------

def load_tv_trades(path: str, offset_hours: float) -> list[tuple[int, int]]:
    """Tra ve (ms UTC, huong) cho cac dong entry. offset_hours la mui gio khi xuat (UTC+h)."""
    rows = _tv_rows(path)
    if not rows:
        return []
    keys = {k.strip().lower(): k for k in rows[0].keys()}
    type_col = keys.get("type")
    time_col = keys.get("date and time")
    if not type_col or not time_col:
        raise InvalidData("List of trades: can cot 'Type' va 'Date and time' (dinh dang gia dinh)")
    out: list[tuple[int, int]] = []
    for r in rows:
        t = str(r[type_col]).strip().lower()
        if not t.startswith("entry"):
            continue
        direction = 1 if "long" in t else (-1 if "short" in t else 0)
        if direction == 0:
            raise InvalidData(f"List of trades: khong doc duoc huong tu '{t}'")
        naive = dt.datetime.strptime(str(r[time_col]).strip()[:16], "%Y-%m-%d %H:%M")
        utc = naive - dt.timedelta(hours=offset_hours)
        out.append((int(utc.replace(tzinfo=dt.timezone.utc).timestamp() * 1000), direction))
    return out


def _tv_rows(path: str) -> list[dict[str, Any]]:
    if path.lower().endswith(".xlsx"):
        try:
            import openpyxl  # type: ignore
        except ImportError as exc:
            raise UsageError("XLSX can openpyxl: python -m pip install openpyxl (nen dung venv)") from exc
        ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
        values = list(ws.iter_rows(values_only=True))
        if not values:
            return []
        head = [str(h) if h is not None else "" for h in values[0]]
        return [dict(zip(head, ["" if v is None else str(v) for v in row])) for row in values[1:]]
    return list(csv.DictReader(io.StringIO(read_text(path))))


# ----------------------------------------------------------------------------
# Khop
# ----------------------------------------------------------------------------

def match(tv: list[Rec], ea: list[Rec]) -> list[Pair]:
    """Khop 1-1 theo (khoa, huong). Khong dung sai so thoi gian."""
    groups: dict[int, dict[str, dict[int, list[Rec]]]] = defaultdict(
        lambda: {"TV": defaultdict(list), "EA": defaultdict(list)})
    for r in tv:
        groups[r.key]["TV"][r.direction].append(r)
    for r in ea:
        groups[r.key]["EA"][r.direction].append(r)
    pairs: list[Pair] = []
    for key in sorted(groups):
        tvd, ead = groups[key]["TV"], groups[key]["EA"]
        left_tv: dict[int, list[Rec]] = {}
        left_ea: dict[int, list[Rec]] = {}
        for d in (1, -1):
            t, e = tvd.get(d, []), ead.get(d, [])
            n = min(len(t), len(e))
            if n >= 1:
                pairs += [Pair(t[i], e[i], MATCHED) for i in range(n)]
                pairs += [Pair(x, None, DUPLICATE_TV) for x in t[n:]]
                pairs += [Pair(None, x, DUPLICATE_EA) for x in e[n:]]
            else:
                if t:
                    left_tv[d] = t
                if e:
                    left_ea[d] = e
        # Cung khoa nhung nguoc huong: ghep thanh mot cap WRONG_DIRECTION
        for d in (1, -1):
            while left_tv.get(d) and left_ea.get(-d):
                pairs.append(Pair(left_tv[d].pop(0), left_ea[-d].pop(0), WRONG_DIRECTION))
        for lst in left_tv.values():
            pairs += [Pair(x, None, TV_ONLY) for x in lst]
        for lst in left_ea.values():
            pairs += [Pair(None, x, EA_ONLY) for x in lst]
    return pairs


def counts(pairs: list[Pair]) -> dict[str, int]:
    c = {k: 0 for k in CLASSES}
    for p in pairs:
        c[p.cls] += 1
    c["TV"] = sum(1 for p in pairs if p.tv is not None)
    c["EA"] = sum(1 for p in pairs if p.ea is not None)
    return c


def ratio(num_: int, den: int) -> float | None:
    return None if den == 0 else num_ / den


def fmt_ratio(v: float | None) -> str:
    return "N/A" if v is None else f"{v * 100:.2f}%"


def jaccard(c: dict[str, int]) -> float | None:
    return ratio(c[MATCHED], c["TV"] + c["EA"] - c[MATCHED])


# ----------------------------------------------------------------------------
# Gia SL/TP, dung sai
# ----------------------------------------------------------------------------

def median_spread_price(ea: EAData | None, start_ms: int, end_ms: int) -> tuple[float | None, str]:
    """Trung vi spread (don vi gia) trong cua so. Tra ve (gia tri, trang thai)."""
    if ea is None:
        return None, "UNVERIFIED: khong co du lieu EA"
    point = num(ea.meta.get("point"))
    if point is None or point <= 0:
        return None, "UNVERIFIED: META point thieu hoac khong hop le"
    unit = ea.summary.get("spread_unit") or ""
    if not unit:
        return None, "UNVERIFIED: thieu spread_unit trong SUMMARY"
    if unit != "points":
        return None, f"UNVERIFIED: spread_unit = {unit}, khong phai points"
    vals = [sp for (ms, sp) in ea.bar_spreads if in_window(ms, start_ms, end_ms)]
    if not vals:
        return None, "UNVERIFIED: khong co BAR spread_pts trong cua so"
    return statistics.median(vals) * point, "OK"


def pair_values(p: Pair) -> dict[str, tuple[float | None, float | None]]:
    out: dict[str, tuple[float | None, float | None]] = {}
    for name, tv_f, ea_f, _phase in LEVEL_CHECKS:
        a = _price(p.tv.vals.get(tv_f)) if p.tv else None
        b = _price(p.ea.vals.get(ea_f)) if p.ea else None
        out[name] = (a, b)
    return out


def level_stats(pairs: list[Pair], tol: float | None) -> dict[str, dict[str, Any]]:
    """Thong ke cho cap MATCHED. NA ca hai ben khong tinh la thieu du lieu."""
    stats: dict[str, dict[str, Any]] = {}
    for name, _tv, _ea, phase in LEVEL_CHECKS:
        diffs: list[float] = []
        missing = both_na = exceed = 0
        for p in pairs:
            if p.cls != MATCHED:
                continue
            a, b = pair_values(p)[name]
            if a is None and b is None:
                both_na += 1
            elif a is None or b is None:
                missing += 1
            else:
                d = abs(a - b)
                diffs.append(d)
                if tol is not None and d > tol:
                    exceed += 1
        stats[name] = {
            "phase": phase, "n": len(diffs),
            "median": statistics.median(diffs) if diffs else None,
            "max": max(diffs) if diffs else None,
            "exceed": exceed if tol is not None else None,
            "missing": missing, "both_na": both_na,
        }
    return stats


# ----------------------------------------------------------------------------
# Bang chung nguyen nhan
# ----------------------------------------------------------------------------

@dataclass
class Evidence:
    key: int
    direction: int | None
    cause: str
    status: str
    text: str


def load_evidence(path: str | None) -> list[Evidence]:
    if not path:
        return []
    out: list[Evidence] = []
    for n, row in enumerate(csv.DictReader(io.StringIO(read_text(path))), 2):
        try:
            key = parse_key(row["signal_close_utc_ms"])
            d_raw = (row.get("dir") or "").strip()
            direction = parse_dir(d_raw) if d_raw else None
            cause = row["cause"].strip().upper()
            status = row["status"].strip().upper()
            text_ = (row.get("evidence") or "").strip()
        except (KeyError, InvalidData) as exc:
            raise UsageError(f"{path}:{n}: dong bang chung khong hop le ({exc})") from exc
        if cause not in CAUSES:
            raise UsageError(f"{path}:{n}: nguyen nhan '{cause}' khong thuoc {CAUSES}")
        if status not in CAUSE_STATUS:
            raise UsageError(f"{path}:{n}: trang thai '{status}' khong thuoc {CAUSE_STATUS}")
        if status == "CONFIRMED" and not text_:
            raise UsageError(f"{path}:{n}: nguyen nhan CONFIRMED can noi dung bang chung")
        out.append(Evidence(key, direction, cause, status, text_))
    return out


def attach_cause(pair: Pair, evidence: list[Evidence]) -> tuple[str, str, str]:
    """(nguyen nhan, trang thai, bang chung). Mac dinh UNKNOWN/OPEN. Khong suy ra tu phan loai."""
    if pair.cls in (MATCHED, DUPLICATE_TV, DUPLICATE_EA):
        return "", "", ""
    rec = pair.tv or pair.ea
    for ev in evidence:
        if ev.key == rec.key and (ev.direction is None or ev.direction == rec.direction):
            return ev.cause, ev.status, ev.text
    return "UNKNOWN", "OPEN", ""


# ----------------------------------------------------------------------------
# Phan tich
# ----------------------------------------------------------------------------

@dataclass
class Analysis:
    config_id: str
    start_ms: int
    end_ms: int
    synthetic: bool
    pine: PineData
    ea: EAData | None
    ignored_files: list[str]
    pairs: list[Pair]
    counts: dict[str, int]
    out_of_window: dict[str, int]
    invalid: list[Invalid]
    checks: list[str]
    tv_trades: dict[str, int] | None
    median_spread: float | None
    tolerance: float | None
    tolerance_status: str
    levels: dict[str, dict[str, Any]]
    evidence: list[Evidence]
    verdict: str


def verdict_text(ana_counts: dict[str, int], ea_present: bool, invalid_n: int) -> str:
    """Ket luan ky thuat, khong phai Gate."""
    if not ea_present:
        return "KHONG KET LUAN: chua co du lieu EA"
    if invalid_n:
        return f"KHONG KET LUAN: co {invalid_n} ban ghi INVALID_DATA (xem muc 5)"
    j = jaccard(ana_counts)
    if j is None:
        return "N/A: khong co tin hieu trong cua so (mau so bang 0)"
    if j >= JACCARD_TECH_THRESHOLD:
        return "Dat nguong ky thuat Jaccard >= 90% (day khong phai Gate PASS)"
    return "Chua dat nguong ky thuat Jaccard >= 90% (day khong phai Gate FAIL)"


def analyse(*, config_id: str, pine_path: str | None, ea_paths: list[str], ea_run: str | None,
            start: str, end: str, evidence_path: str | None = None, tv_trades_path: str | None = None,
            tv_offset: float | None = None, synthetic: bool = False) -> Analysis:
    if not CONFIG_RE.match(config_id):
        raise UsageError(f"CONFIG_ID '{config_id}' phai la V31-A-YYYYMMDD, V31-B-YYYYMMDD hoac CUSTOM")
    start_ms, end_ms = parse_time_ms(start), parse_time_ms(end)
    if start_ms >= end_ms:
        raise UsageError("--from phai truoc --to")
    if not pine_path or not os.path.isfile(pine_path):
        raise UsageError(f"khong tim thay --pine-log: {pine_path}")

    pine = load_pine(pine_path, config_id)
    invalid: list[Invalid] = list(pine.invalid)
    checks: list[str] = []
    if pine.config_in_meta is None:
        checks.append("UNVERIFIED: Pine AUDIT2 META khong co CONFIG_ID (task 0.1 chua xong); lay CONFIG_ID tu --config-id")
    elif pine.config_in_meta != config_id:
        invalid.append(Invalid("PINE", pine_path, f"META CONFIG_ID {pine.config_in_meta} khac {config_id}"))
    invalid += attach_pine(pine)

    ea_data: EAData | None = None
    ignored: list[str] = []
    if ea_paths:
        ea_data, ignored = load_ea(ea_paths, config_id, ea_run)
        invalid += ea_data.invalid
        attach_ea(ea_data)
        if not ea_data.meta:
            checks.append("EA: khong co dong META (log bi cat hoac sai file)")
        if not ea_data.summary:
            checks.append("EA: khong co dong SUMMARY (log co the bi cat truoc OnDeinit)")
        if ignored:
            checks.append(f"EA: bo qua {len(ignored)} file cua lan chay khac (khong tron)")
    else:
        checks.append("Khong co file EA: ben EA rong")

    ea_all = ea_data.signals if ea_data else []
    tv_in = [r for r in pine.orders if in_window(r.key, start_ms, end_ms)]
    ea_in = [r for r in ea_all if in_window(r.key, start_ms, end_ms)]
    out_of_window = {"TV": len(pine.orders) - len(tv_in), "EA": len(ea_all) - len(ea_in)}

    pairs = match(tv_in, ea_in)
    cnt = counts(pairs)
    median_price, tol_status = median_spread_price(ea_data, start_ms, end_ms)
    tol = None if median_price is None else 0.5 * median_price
    levels = level_stats(pairs, tol)
    evidence = load_evidence(evidence_path)

    tv_trades = None
    if tv_trades_path:
        if tv_offset is None:
            raise UsageError("--tv-trades can --tv-trades-utc-offset (mui gio xuat, tinh bang gio). Khong gia dinh.")
        entries = [(ms, d) for ms, d in load_tv_trades(tv_trades_path, tv_offset) if in_window(ms, start_ms, end_ms)]
        tv_trades = {"entries": len(entries),
                     "long": sum(1 for _, d in entries if d == 1),
                     "short": sum(1 for _, d in entries if d == -1)}

    return Analysis(
        config_id=config_id, start_ms=start_ms, end_ms=end_ms, synthetic=synthetic, pine=pine, ea=ea_data,
        ignored_files=ignored, pairs=pairs, counts=cnt, out_of_window=out_of_window, invalid=invalid,
        checks=checks, tv_trades=tv_trades, median_spread=median_price, tolerance=tol,
        tolerance_status=tol_status, levels=levels, evidence=evidence,
        verdict=verdict_text(cnt, ea_data is not None, len(invalid)),
    )


# ----------------------------------------------------------------------------
# Bao cao
# ----------------------------------------------------------------------------

CSV_FIELDS = (["config_id", "signal_close_utc_ms", "signal_close_utc_iso", "classification", "tv_dir", "ea_dir",
               "tv_ref", "ea_ref", "cause", "cause_status", "evidence"]
              + [f"{name}_{suffix}" for name, *_ in LEVEL_CHECKS for suffix in ("tv", "ea", "abs_diff")]
              + ["tolerance_price"])


def cls_rows(ana: Analysis) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    tol_txt = "NA" if ana.tolerance is None else f"{ana.tolerance:.6f}"
    for p in ana.pairs:
        rec = p.tv or p.ea
        cause, cstatus, evid = attach_cause(p, ana.evidence)
        row: dict[str, Any] = {
            "config_id": ana.config_id, "signal_close_utc_ms": rec.key,
            "signal_close_utc_iso": ms_to_iso(rec.key), "classification": p.cls,
            "tv_dir": p.tv.direction if p.tv else "", "ea_dir": p.ea.direction if p.ea else "",
            "tv_ref": short_ref(p.tv.ref) if p.tv else "", "ea_ref": short_ref(p.ea.ref) if p.ea else "",
            "cause": cause, "cause_status": cstatus, "evidence": evid, "tolerance_price": tol_txt,
        }
        for name, (a, b) in pair_values(p).items():
            row[f"{name}_tv"] = "NA" if a is None else f"{a:.6f}"
            row[f"{name}_ea"] = "NA" if b is None else f"{b:.6f}"
            row[f"{name}_abs_diff"] = "NA" if (a is None or b is None or p.cls != MATCHED) else f"{abs(a - b):.6f}"
        rows.append(row)
    for inv in ana.invalid:
        src_tv = inv.source == "PINE"
        rows.append({"config_id": ana.config_id, "classification": INVALID_DATA,
                     "tv_ref": short_ref(inv.ref) if src_tv else "", "ea_ref": "" if src_tv else short_ref(inv.ref),
                     "evidence": inv.reason, "tolerance_price": tol_txt})
    return rows


def write_csv(ana: Analysis, path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore")
        w.writeheader()
        for row in cls_rows(ana):
            w.writerow(row)


def _fmt(v: float | None) -> str:
    return "N/A" if v is None else f"{v:.4f}"


def short_ref(ref: str) -> str:
    """Chi giu ten file va so dong trong bao cao (khong dua duong dan day du vao tai lieu)."""
    if not ref:
        return ""
    m = re.match(r"^(.*):(\d+)$", ref)
    if m:
        return f"{os.path.basename(m.group(1))}:{m.group(2)}"
    return os.path.basename(ref)


def write_markdown(ana: Analysis, path: str) -> None:
    c = ana.counts
    tv_n, ea_n, m = c["TV"], c["EA"], c[MATCHED]
    jac, rec_, prec = jaccard(c), ratio(m, c["TV"]), ratio(m, c["EA"])
    tol_text = (f"{ana.tolerance:.6f} (0,5 x trung vi spread {ana.median_spread:.6f})"
                if ana.tolerance is not None else f"UNVERIFIED ({ana.tolerance_status})")
    ea = ana.ea
    L: list[str] = []
    a = L.append
    if ana.synthetic:
        a("> **SYNTHETIC - KHONG PHAI DU LIEU THAT.** Bao cao mau de kiem tra cong cu. Khong dung lam ket qua chien luoc.")
        a("")
    a(f"# Bao cao parity - {ana.config_id}")
    a("")
    a(f"- Cong cu: parity.py {TOOL_VERSION}")
    a(f"- Cua so (thoi diem dong nen, UTC): tu {ms_to_iso(ana.start_ms)} (bao gom) den {ms_to_iso(ana.end_ms)} (loai tru)")
    a(f"- Mac dinh tuong ung 02/11/2026 00:00 den 28/11/2026 00:00 gio Viet Nam (UTC+7).")
    a(f"- Pine log: `{os.path.basename(ana.pine.path)}`, so dong AUDIT2: {ana.pine.audit_lines}")
    a(f"- EA: RUN_ID `{ea.run_id if ea else 'N/A'}`, so file: {len(ea.files) if ea else 0}")
    a("")
    a("## 1. Ket luan ky thuat")
    a("")
    a(f"**{ana.verdict}.** Day chi la chi so ky thuat, khong tuyen bo Gate.")
    a("")
    a("## 2. So luong tin hieu")
    a("")
    a("| Chi tieu | Gia tri |")
    a("|---|---|")
    a(f"| TV (ORDER trong cua so) | {tv_n} |")
    a(f"| EA (SIGNAL trong cua so) | {ea_n} |")
    a(f"| MATCHED | {m} |")
    a(f"| TV_ONLY (EA thieu) | {c[TV_ONLY]} |")
    a(f"| EA_ONLY (EA thua) | {c[EA_ONLY]} |")
    a(f"| WRONG_DIRECTION (cung khoa, nguoc huong; dem trong ca hai tong) | {c[WRONG_DIRECTION]} |")
    a(f"| DUPLICATE_TV | {c[DUPLICATE_TV]} |")
    a(f"| DUPLICATE_EA | {c[DUPLICATE_EA]} |")
    a(f"| INVALID_DATA (khong dua vao so khop; liet ke o muc 5) | {len(ana.invalid)} |")
    a(f"| Ngoai cua so (TV / EA) | {ana.out_of_window['TV']} / {ana.out_of_window['EA']} |")
    a("")
    a("## 3. Chi so")
    a("")
    a("| Chi so | Cong thuc | Gia tri |")
    a("|---|---|---|")
    a(f"| Jaccard parity | M / (TV + EA - M) | {fmt_ratio(jac)} |")
    a(f"| Recall | M / TV | {fmt_ratio(rec_)} |")
    a(f"| Precision | M / EA | {fmt_ratio(prec)} |")
    a("")
    a("Mau so bang 0 hien thi N/A (khong coi la 100%). Nguong 90% la nguong ky thuat tam thoi cua Leader.")
    a("")
    if ana.tv_trades is not None:
        a("## 4. Doi chieu bo sung: List of trades (chi dem entry)")
        a("")
        t = ana.tv_trades
        a(f"- Entry trong cua so: {t['entries']} (long {t['long']}, short {t['short']}).")
        a(f"- ORDER TV trong cua so: {tv_n}. Chenh lech chi de tham khao; dinh dang cot la gia dinh.")
        a("")
    a("## 5. Chi tiet mismatch va ban ghi khong hop le")
    a("")
    mism = [p for p in ana.pairs if p.cls != MATCHED]
    if not mism and not ana.invalid:
        a("Khong co mismatch.")
    else:
        a("| Phan loai | Thoi diem dong nen (UTC) | Huong TV | Huong EA | Nguyen nhan | Trang thai | Tham chieu |")
        a("|---|---|---|---|---|---|---|")
        for p in mism:
            rec_p = p.tv or p.ea
            cause, cstatus, _ = attach_cause(p, ana.evidence)
            a(f"| {p.cls} | {ms_to_iso(rec_p.key)} | {p.tv.direction if p.tv else '-'} | "
              f"{p.ea.direction if p.ea else '-'} | {cause or '-'} | {cstatus or '-'} | {short_ref((p.tv or p.ea).ref)} |")
        for inv in ana.invalid:
            a(f"| INVALID_DATA | - | - | - | - | - | {short_ref(inv.ref)}: {inv.reason} |")
    a("")
    a("Chi gan nguyen nhan khi co bang chung (file --evidence). Mac dinh la UNKNOWN / OPEN.")
    a("")
    a("## 6. Chenh gia SL/TP (chi cap MATCHED)")
    a("")
    a(f"Dung sai: {tol_text}")
    a("")
    a("| Chi tieu | Giai doan | So cap | Trung vi | Lon nhat | Vuot dung sai | Thieu du lieu | NA ca hai ben |")
    a("|---|---|---|---|---|---|---|---|")
    for name, *_ in LEVEL_CHECKS:
        s = ana.levels[name]
        exceed = "UNVERIFIED" if s["exceed"] is None else str(s["exceed"])
        a(f"| {name} | {s['phase']} | {s['n']} | {_fmt(s['median'])} | {_fmt(s['max'])} | "
          f"{exceed} | {s['missing']} | {s['both_na']} |")
    a("")
    a("SL: so SL ban dau voi SL ban dau. SL cuoi (sau fill) chi so voi SL cuoi cua EA, khong so voi SL ban dau.")
    a("Gia sau fill tach rieng khoi gia du kien. TP1/RUN duoc tinh tren tung leg, khong gop doi.")
    a("")
    a("## 7. Kiem tra completeness va CONFIG_ID")
    a("")
    a(f"- CONFIG_ID dang kiem tra: `{ana.config_id}`")
    a(f"- Pine META co CONFIG_ID: {'co' if ana.pine.config_in_meta else 'khong'}")
    a(f"- Pine META: {'co' if ana.pine.meta else 'THIEU'}")
    a(f"- EA META: {'co' if (ea and ea.meta) else 'THIEU'}; EA SUMMARY: {'co' if (ea and ea.summary) else 'THIEU'}")
    a(f"- Pine GAP: {len(ana.pine.gaps)}; NO_FILL: {len(ana.pine.no_fill)}; "
      f"canh bao khac: {dict(ana.pine.warnings) or '{}'}")
    a(f"- Pine kind khac (khong dung trong doi chieu): {dict(ana.pine.other_kinds) or '{}'}")
    if ana.pine.orders:
        a(f"- TV khoa dau/cuoi (tat ca ORDER, ke ca ngoai cua so): {ms_to_iso(min(o.key for o in ana.pine.orders))} / "
          f"{ms_to_iso(max(o.key for o in ana.pine.orders))}")
    if ea and ea.signals:
        a(f"- EA khoa dau/cuoi (tat ca SIGNAL hop le, ke ca ngoai cua so): {ms_to_iso(min(s.key for s in ea.signals))} / {ms_to_iso(max(s.key for s in ea.signals))}")
    for ck in ana.checks:
        a(f"- {ck}")
    a("")
    a("## 8. Gioi han du lieu")
    a("")
    a(f"- Spread: {ana.tolerance_status if ana.tolerance is None else 'lay tu BAR cua EA (points x point), kiem tra spread_unit = points'}.")
    a("- Pine khong ghi spread. Pine META khong co CONFIG_ID (theo baseline v3.1).")
    a("- Ket qua nay chi la so dem va chenh lech. Unit test PASS khong dong nghia du lieu thuc da duoc kiem chung.")
    a("")
    a("## 9. Ke hoach dieu tra")
    a("")
    a("Moi mismatch can bang chung rieng (vi du OHLC cua nen tu hai nguon, log ATR, log pivot). "
      "Ghi vao file `--evidence` voi cac cot: signal_close_utc_ms, dir, cause, status, evidence.")
    a("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def write_outputs(ana: Analysis, out_dir: str) -> tuple[str, str]:
    os.makedirs(out_dir, exist_ok=True)
    base = ("SYNTHETIC_" if ana.synthetic else "") + f"parity_report_{ana.config_id}"
    md = os.path.join(out_dir, base + ".md")
    csv_path = os.path.join(out_dir, base + ".csv")
    write_markdown(ana, md)
    write_csv(ana, csv_path)
    return md, csv_path


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="GD0 strategy parity analyzer (Pine AUDIT2 vs MT5 EA v1.1 CSV).")
    p.add_argument("--config-id", required=True, help="V31-A-20261127, V31-B-20261130 hoac CUSTOM")
    p.add_argument("--pine-log", required=True, help="file log Pine Logs co dong AUDIT2")
    p.add_argument("--ea-dir", help="thu muc chua file EMA920_v11_*.csv")
    p.add_argument("--ea-file", action="append", default=[], help="mot file CSV cua EA (lap lai duoc)")
    p.add_argument("--ea-run-id", help="RUN_ID can phan tich khi thu muc co nhieu lan chay")
    p.add_argument("--tv-trades", help="List of trades cua TradingView (.csv hoac .xlsx), bo sung")
    p.add_argument("--tv-trades-utc-offset", type=float,
                   help="mui gio khi xuat List of trades, tinh bang gio (vi du 7). Bat buoc neu dung --tv-trades")
    p.add_argument("--from", dest="start", default=DEFAULT_FROM, help=f"UTC, bao gom (mac dinh {DEFAULT_FROM})")
    p.add_argument("--to", dest="end", default=DEFAULT_TO, help=f"UTC, loai tru (mac dinh {DEFAULT_TO})")
    p.add_argument("--evidence", help="CSV: signal_close_utc_ms,dir,cause,status,evidence")
    p.add_argument("--out-dir", default="reports", help="thu muc ket qua (mac dinh: reports)")
    p.add_argument("--synthetic", action="store_true", help="danh dau bao cao la du lieu SYNTHETIC")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        ana = analyse(
            config_id=args.config_id, pine_path=args.pine_log, ea_paths=discover_ea_files(args.ea_dir, args.ea_file),
            ea_run=args.ea_run_id, start=args.start, end=args.end, evidence_path=args.evidence,
            tv_trades_path=args.tv_trades, tv_offset=args.tv_trades_utc_offset, synthetic=args.synthetic,
        )
    except (UsageError, InvalidData, ValueError) as exc:
        print(f"parity.py: loi: {exc}", file=sys.stderr)
        return 2
    md, csv_path = write_outputs(ana, args.out_dir)
    c = ana.counts
    print(f"Wrote {md}")
    print(f"Wrote {csv_path}")
    print(f"TV={c['TV']} EA={c['EA']} MATCHED={c[MATCHED]} TV_ONLY={c[TV_ONLY]} EA_ONLY={c[EA_ONLY]} "
          f"WRONG_DIRECTION={c[WRONG_DIRECTION]} DUPLICATE={c[DUPLICATE_TV] + c[DUPLICATE_EA]} "
          f"INVALID={len(ana.invalid)}")
    print(ana.verdict)
    return 0


if __name__ == "__main__":
    sys.exit(main())
