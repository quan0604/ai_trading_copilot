"""MT5 EA 1.1 CSV: tim file, doc tung KIND theo header, kiem tra completeness (GD0-DATA-002, R2).

Moi KIND duoc kiem theo kieu o trong parity_schema.EA_SPEC. Dong sai bi loai khoi so khop va bao INVALID_DATA.
"""
from __future__ import annotations

import csv
import io
import os
import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from parity_schema import (
    EA_FILE_RE, EA_HEADERS, EA_SPEC, M5_MS, META_REQUIRED, REQUIRED_KINDS, SRV_RE, CheckRow, Invalid,
    InvalidData, Rec, UsageError, decode_bytes, ea_format_issues, in_window, parse_cell,
)


@dataclass
class EAData:
    config_id: str
    run_id: str
    files: list[str] = field(default_factory=list)
    kinds: set[str] = field(default_factory=set)
    rows: dict[str, list[tuple[str, dict[str, Any]]]] = field(default_factory=lambda: defaultdict(list))
    meta: dict[str, str] = field(default_factory=dict)
    summary: dict[str, Any] | None = None
    bars: list[dict[str, Any]] = field(default_factory=list)
    signals: list[Rec] = field(default_factory=list)
    positions: dict[int, dict[str, Any]] = field(default_factory=dict)
    legs: dict[int, dict[str, dict[str, Any]]] = field(default_factory=lambda: defaultdict(dict))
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
    """Nhom file theo RUN_ID (lay tu ten). Khong tron nhieu lan chay neu khong chi dinh --ea-run-id."""
    by_run: dict[str, list[str]] = defaultdict(list)
    bad_names: list[Invalid] = []
    for p in paths:
        m = EA_FILE_RE.match(os.path.basename(p))
        if not m:
            bad_names.append(Invalid("EA", p, "ten file khong dung mau EMA920_v11_<CONFIG_ID>_<RUN_ID>_<KIND>.csv"))
            continue
        if m.group("cfg") != config_id:
            bad_names.append(Invalid("EA", p, f"CONFIG_ID trong ten file ({m.group('cfg')}) khac {config_id}"))
            continue
        by_run[m.group("run")].append(p)
    if run_id is None:
        if not by_run:
            raise UsageError(f"khong co file EA nao cho CONFIG_ID {config_id}")
        if len(by_run) > 1:
            raise UsageError(f"file EA co {len(by_run)} lan chay cho {config_id}. "
                             "Dung --ea-run-id de chon mot lan chay. Khong tron cac lan chay.")
        run_id = next(iter(by_run))
    elif run_id not in by_run:
        raise UsageError(f"khong co file EA cho CONFIG_ID {config_id} va RUN_ID {run_id}")
    ea = EAData(config_id=config_id, run_id=run_id, files=sorted(by_run[run_id]))
    ea.invalid.extend(bad_names)
    ignored = [p for rid, ps in by_run.items() if rid != run_id for p in ps]
    for p in ea.files:
        _load_file(ea, p)
    _finalise(ea)
    return ea, ignored


def _cross_check(kind: str, v: dict[str, Any]) -> None:
    """Rang buoc giua cac o trong cung mot dong."""
    if kind == "LEG":
        if v["leg"] == "TP1" and v["why"] not in ("TP1", "SL"):
            raise InvalidData(f"leg TP1 co why {v['why']}")
        if v["leg"] == "RUN" and v["why"] not in ("TP2", "SL", "BE/Trail"):
            raise InvalidData(f"leg RUN co why {v['why']}")
        is_tp = v["why"] in ("TP1", "TP2")
        if is_tp != v["fill_kind"].startswith("LIMIT"):
            raise InvalidData(f"fill_kind {v['fill_kind']} khong khop why {v['why']}")
    elif kind == "POSITION":
        if (v["part_why"] == "TP1") != (v["tp1_fill"] is not None):
            raise InvalidData("tp1_fill chi co gia khi part_why = TP1")
        if (v["run_why"] == "TP2") != (v["tp2_fill"] is not None):
            raise InvalidData("tp2_fill chi co gia khi run_why = TP2")
        if v["part_why"] == "TP1" and not v["tp1_hit"]:
            raise InvalidData("part_why = TP1 nhung tp1_hit = 0")
    elif kind == "SUMMARY":
        if v["run_complete"] and v["incomplete_reason"] != "NONE":
            raise InvalidData("run_complete = 1 nhung incomplete_reason khac NONE")
        if not v["run_complete"] and v["incomplete_reason"] == "NONE":
            raise InvalidData("run_complete = 0 nhung incomplete_reason = NONE")


def _load_file(ea: EAData, path: str) -> None:
    kind = EA_FILE_RE.match(os.path.basename(path)).group("kind")
    if kind not in EA_HEADERS:
        ea.invalid.append(Invalid("EA", path, f"KIND khong biet: {kind}"))
        return
    ea.kinds.add(kind)
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError as exc:
        ea.invalid.append(Invalid("EA", path, f"{kind}: khong doc duoc file ({exc.strerror})"))
        return
    for issue in ea_format_issues(raw):
        ea.invalid.append(Invalid("EA", path, f"{kind}: {issue}"))
    try:
        text = decode_bytes(raw, path)
    except InvalidData as exc:
        ea.invalid.append(Invalid("EA", path, f"{kind}: {exc}"))
        return
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        ea.invalid.append(Invalid("EA", path, f"{kind}: file rong, thieu header"))
        return
    header = [h.strip() for h in rows[0]]
    expected = ["config_id", "run_id"] + EA_HEADERS[kind]
    if header != expected:
        ea.invalid.append(Invalid("EA", path,
                                  f"header {kind} khong dung hop dong 1.1 (co {len(header)} cot, can {len(expected)})"))
        return
    spec = EA_SPEC[kind]
    for n, row in enumerate(rows[1:], 2):
        ref = f"{path}:{n}"
        if len(row) != len(expected):
            ea.invalid.append(Invalid("EA", ref, f"dong {kind} co {len(row)} truong, can {len(expected)}"))
            continue
        if row[0] != ea.config_id:
            ea.invalid.append(Invalid("EA", ref, f"config_id dong ({row[0]}) khac {ea.config_id}"))
            continue
        if row[1] != ea.run_id:
            ea.invalid.append(Invalid("EA", ref, f"run_id dong ({row[1]}) khac run cua file ({ea.run_id})"))
            continue
        try:
            vals = {name: parse_cell(spec[name], cell, f"{kind}.{name}")
                    for name, cell in zip(EA_HEADERS[kind], row[2:])}
            _cross_check(kind, vals)
        except InvalidData as exc:
            ea.invalid.append(Invalid("EA", ref, str(exc)))
            continue
        ea.rows[kind].append((ref, vals))


def _finalise(ea: EAData) -> None:
    """Loai trung lap (META, BAR, POSITION, LEG), mo coi; dung cac cau truc chinh."""
    meta_items: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for ref, v in ea.rows["META"]:
        meta_items[v["key"]].append((ref, v["value"]))
    for key, items in meta_items.items():
        if len(items) > 1:
            for ref, _ in items:
                ea.invalid.append(Invalid("EA", ref, f"META trung khoa '{key}'"))
        else:
            ea.meta[key] = items[0][1]

    bar_count: dict[int, int] = defaultdict(int)
    for _, v in ea.rows["BAR"]:
        bar_count[v["bar_close_utc_ms"]] += 1
    for ref, v in ea.rows["BAR"]:
        if bar_count[v["bar_close_utc_ms"]] > 1:
            ea.invalid.append(Invalid("EA", ref, f"BAR trung khoa {v['bar_close_utc_ms']}"))
        else:
            ea.bars.append(v)

    summaries = ea.rows["SUMMARY"]
    if len(summaries) == 1:
        ea.summary = summaries[0][1]
    elif len(summaries) > 1:
        for ref, _ in summaries:
            ea.invalid.append(Invalid("EA", ref, f"{len(summaries)} dong SUMMARY"))

    signal_keys = set()
    for ref, v in ea.rows["SIGNAL"]:
        signal_keys.add(v["signal_close_utc_ms"])
        ea.signals.append(Rec(
            source="EA", config_id=ea.config_id, key=v["signal_close_utc_ms"], direction=v["dir"], ref=ref,
            run_id=ea.run_id, vals={
                "entry_expected": v["entry_expected"], "sl_initial": v["sl_initial"],
                "tp1_expected": v["tp1_expected"],
                "tp2_expected": None if v["tp2_expected"] == "TRAIL" else v["tp2_expected"],
                "tp2_trail": v["tp2_expected"] == "TRAIL", "spread_pts": v["spread_pts"], "mode": v["mode"]}))

    pos_count: dict[int, list[str]] = defaultdict(list)
    for ref, v in ea.rows["POSITION"]:
        pos_count[v["signal_close_utc_ms"]].append(ref)
    for key, refs in pos_count.items():
        if len(refs) > 1:
            for ref in refs:
                ea.invalid.append(Invalid("EA", ref, f"POSITION trung khoa {key}"))
        elif key not in signal_keys:
            ea.invalid.append(Invalid("EA", refs[0], f"POSITION khong co SIGNAL (khoa {key})"))
        else:
            v = next(v for r, v in ea.rows["POSITION"] if r == refs[0])
            ea.positions[key] = v

    leg_count: dict[tuple[int, str], list[str]] = defaultdict(list)
    for ref, v in ea.rows["LEG"]:
        leg_count[(v["signal_close_utc_ms"], v["leg"])].append(ref)
    for (key, leg), refs in leg_count.items():
        if len(refs) > 1:
            for ref in refs:
                ea.invalid.append(Invalid("EA", ref, f"LEG {leg} trung khoa {key}"))
        elif key not in signal_keys:
            ea.invalid.append(Invalid("EA", refs[0], f"LEG {leg} khong co SIGNAL (khoa {key})"))
        else:
            ea.legs[key][leg] = next(v for r, v in ea.rows["LEG"] if r == refs[0])

    for ref, v in ea.rows["SLMOVE"]:
        if v["signal_close_utc_ms"] not in signal_keys:
            ea.invalid.append(Invalid("EA", ref, "SLMOVE khong co SIGNAL"))

    for rec in ea.signals:
        pos = ea.positions.get(rec.key)
        if pos:
            rec.vals.update({
                "entry_fill": pos["entry_sim"], "sl_initial_pos": pos["sl_initial"],
                "sl_final": pos["sl_final"], "tp1_post_fill": pos["tp1_post_fill"],
                "tp2_post_fill": None if pos["tp2_post_fill"] == "TRAIL" else pos["tp2_post_fill"],
                "tp1_fill": pos["tp1_fill"], "tp2_fill": pos["tp2_fill"], "has_position": True,
                "part_why": pos["part_why"], "run_why": pos["run_why"], "tp1_hit": pos["tp1_hit"]})


def median_spread_price(ea: EAData | None, start_ms: int, end_ms: int) -> tuple[float | None, str]:
    """Trung vi spread (don vi gia) trong cua so: BAR spread_pts x mt5_point. Tra ve (gia tri, trang thai)."""
    if ea is None:
        return None, "UNVERIFIED: khong co du lieu EA"
    unit = ea.summary.get("spread_unit") if ea.summary else None
    if not unit:
        return None, "UNVERIFIED: thieu spread_unit trong SUMMARY"
    if unit != "points":
        return None, f"UNVERIFIED: spread_unit = {unit}, khong phai points"
    try:
        point = parse_cell("pos", ea.meta.get("mt5_point", ""), "mt5_point")
    except InvalidData:
        return None, "UNVERIFIED: META mt5_point thieu hoac khong hop le"
    spreads = [b["spread_pts"] for b in ea.bars if in_window(b["bar_close_utc_ms"], start_ms, end_ms)]
    if not spreads:
        return None, "UNVERIFIED: khong co BAR trong cua so"
    return statistics.median(spreads) * point, "OK"


def ea_checks(ea: EAData, config_id: str, start_ms: int, end_ms: int
              ) -> tuple[list[CheckRow], list[Invalid], list[str]]:
    rows: list[CheckRow] = []
    inv: list[Invalid] = []
    unv: list[str] = []

    def add(name: str, status: str, detail: str, ref: str = "") -> None:
        rows.append(CheckRow("EA", name, status, detail))
        if status == "INVALID":
            inv.append(Invalid("EA", ref, f"{name}: {detail}"))
        elif status == "UNVERIFIED":
            unv.append(f"EA {name}: {detail}")

    missing = [k for k in REQUIRED_KINDS if k not in ea.kinds]
    add("file bat buoc (9 KIND)", "INVALID" if missing else "OK",
        f"thieu {', '.join(missing)}" if missing else f"du {len(REQUIRED_KINDS)} KIND (ke ca file rong)")

    if not ea.meta:
        add("META", "INVALID", "khong co dong META")
    else:
        problems = []
        miss = [k for k in META_REQUIRED if k not in ea.meta]
        if miss:
            problems.append(f"thieu key {', '.join(miss)}")
        if ea.meta.get("config_id") != config_id:
            problems.append("config_id khac --config-id")
        if ea.meta.get("run_id") != ea.run_id:
            problems.append("run_id khac ten file")
        if ea.meta.get("mode") != "PAPER":
            problems.append("mode khac PAPER")
        if not ea.meta.get("ea_version", "").startswith("1.1."):
            problems.append("ea_version khong thuoc 1.1.x")
        if ea.meta.get("real_trading_compiled") != "0" or ea.meta.get("external_notify_compiled") != "0":
            problems.append("EA bien dich voi real trading hoac external notify (GD0 yeu cau 0)")
        if ea.meta.get("run_id_source") not in ("AUTO_TIME_SEQ", "PO_INPUT"):
            problems.append("run_id_source khong hop le")
        if ea.meta.get("tester") not in ("0", "1"):
            problems.append("tester khong phai 0/1")
        if not SRV_RE.fullmatch(ea.meta.get("start_server", "")):
            problems.append("start_server khong dung dinh dang")
        for k in ("mt5_point", "tv_tick_size", "tv_point_value", "tv_fx_rate", "tv_qty_step"):
            try:
                parse_cell("pos", ea.meta.get(k, ""), k)
            except InvalidData:
                problems.append(f"{k} khong phai so duong hop le")
        add("META (ban, PAPER, CONFIG_ID, RUN_ID, bien dich)", "INVALID" if problems else "OK",
            "; ".join(problems) if problems else f"ea_version {ea.meta.get('ea_version')}, PAPER, RUN_ID khop")

    if ea.summary is None:
        add("SUMMARY", "INVALID", "thieu hoac trung dong SUMMARY (log bi cat truoc OnDeinit)")
    else:
        s = ea.summary
        if not s["run_complete"]:
            add("SUMMARY run_complete", "INVALID", f"run chua hoan chinh: {s['incomplete_reason']}")
        counters = {k: s[k] for k in ("skipped_bars", "process_resets", "write_errors", "data_missing_events")
                    if s[k]}
        add("SUMMARY bo dem mat du lieu", "INVALID" if counters else "OK",
            f"khac 0: {counters}" if counters else "skipped/resets/write_errors/missing = 0")
        if s["spread_unit"] != "points":
            add("SUMMARY spread_unit", "UNVERIFIED", f"spread_unit = {s['spread_unit']}")

    bars = ea.bars
    if not bars:
        add("BAR co du lieu", "INVALID", "khong co dong BAR hop le nao")
    else:
        first = min(b["bar_close_utc_ms"] for b in bars)
        last = max(b["bar_close_utc_ms"] for b in bars)
        covered = first <= start_ms and last >= end_ms - M5_MS
        add("BAR phu cua so", "OK" if covered else "UNVERIFIED",
            "BAR phu tu dau den cuoi cua so" if covered else "BAR khong phu het cua so phan tich")
        gaps = sum(1 for a, b in zip(sorted(x["bar_close_utc_ms"] for x in bars),
                                     sorted(x["bar_close_utc_ms"] for x in bars)[1:]) if b - a > M5_MS)
        rows.append(CheckRow("EA", "BAR khoang trong > 1 M5 (thong tin)", "INFO",
                             f"{gaps} (cuoi tuan va nghi le la binh thuong; UNVERIFIED nguyen nhan)"))
        if ea.summary is not None:
            s = ea.summary
            if s["first_processed_bar_utc_ms"] is None:
                add("SUMMARY moc xu ly", "INVALID", "NA trong khi BAR ton tai")
            spreads = [b["spread_pts"] for b in bars]
            problems = []
            n = s["spread_n"]
            if n < len(spreads):
                problems.append(f"spread_n ({n}) nho hon so BAR ({len(spreads)})")
            if s["spread_min_pts"] is not None and s["spread_min_pts"] > min(spreads):
                problems.append("spread_min_pts lon hon min BAR")
            if s["spread_max_pts"] is not None and s["spread_max_pts"] < max(spreads):
                problems.append("spread_max_pts nho hon max BAR")
            if n == len(spreads):
                if s["spread_median_pts"] is None or abs(s["spread_median_pts"] - statistics.median(spreads)) > 1e-6:
                    problems.append("spread_median_pts khong khop BAR")
                if s["spread_min_pts"] != min(spreads) or s["spread_max_pts"] != max(spreads):
                    problems.append("min/max spread khong khop BAR")
            add("SUMMARY spread doi chieu BAR", "INVALID" if problems else "OK",
                "; ".join(problems) if problems else f"n={n}, khop BAR")

    for key in sorted(ea.positions):
        if not ea.legs.get(key):
            add("POSITION co LEG", "INVALID", f"POSITION khoa {key} khong co LEG")
    rows.append(CheckRow("EA", "so SIGNAL / POSITION / LEG", "INFO",
                         f"{len(ea.signals)} / {len(ea.positions)} / {sum(len(v) for v in ea.legs.values())}"))
    return rows, inv, unv


def attach_ea(ea: EAData) -> None:
    """Kept for API compatibility; gan du lieu POSITION vao SIGNAL da thuc hien trong _finalise."""
    return None
