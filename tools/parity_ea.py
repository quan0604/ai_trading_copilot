"""MT5 EA 1.1 CSV: tim file, doc tung KIND theo header, kiem tra completeness (GD0-DATA-003, R3).

Moi KIND duoc kiem theo kieu o trong parity_schema.EA_SPEC. Dong sai bi loai khoi so khop va bao INVALID_DATA.
"""
from __future__ import annotations

import csv
import io
import math
import os
import statistics
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from parity_schema import (
    EA_FILE_RE, EA_HEADERS, EA_HTF_SPEC, EA_SPEC, M5_MS, META_REQUIRED, REQUIRED_KINDS, SRV_RE, CheckRow, Invalid,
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


def discover_ea_files(ea_dir: str | None, ea_files: list[str] | None, config_id: str | None = None) -> list[str]:
    files: list[str] = []
    if ea_dir:
        if not os.path.isdir(ea_dir):
            raise UsageError(f"khong tim thay --ea-dir: {ea_dir}")
        for name in sorted(os.listdir(ea_dir)):
            match = EA_FILE_RE.fullmatch(name)
            if match and (config_id is None or match.group("cfg") == config_id):
                files.append(os.path.join(ea_dir, name))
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


def _validate_htf_row(kind: str, vals: dict[str, Any]) -> None:
    quote = (vals["htf_c"], vals["htf_e"], vals["htf_bar_open_utc_ms"])
    if vals["htf_status"] == "MISSING":
        if any(value is not None for value in quote):
            raise InvalidData("HTF MISSING phai ghi NA cho gia, EMA va moc H4")
        return
    if any(value is None for value in quote):
        raise InvalidData("HTF READY thieu gia, EMA hoac moc H4")
    m5_close_key = "bar_close_utc_ms" if kind == "BAR" else "signal_close_utc_ms"
    if vals["htf_bar_open_utc_ms"] >= vals[m5_close_key] - M5_MS:
        raise InvalidData("HTF source bar phai mo truoc nen M5 dang doi chieu")


def load_h4_reference(path: str) -> list[tuple[int, int]]:
    """Read a sorted UTC broker H4 grid. Session gaps and shortened bars are valid."""
    spans: list[tuple[int, int]] = []
    with open(path, encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        columns = ("bar_open_utc_ms", "bar_close_utc_ms")
        if reader.fieldnames is None or not set(columns).issubset(reader.fieldnames):
            raise InvalidData("H4 reference thieu cot UTC open/close")
        for line, row in enumerate(reader, 2):
            start, end = (parse_cell("ms", row.get(key) or "", f"H4 reference:{line}:{key}")
                          for key in columns)
            if not 0 < end - start <= 4 * 3600 * 1000 or (spans and start < spans[-1][1]):
                raise InvalidData(f"H4 reference:{line}: nen sai do dai, trung, chong lan hoac sai thu tu")
            spans.append((start, end))
    if len(spans) < 2:
        raise InvalidData("H4 reference can tu hai nen lien tiep trong chuoi broker")
    return spans


def check_h4_reference(ea: EAData, spans: list[tuple[int, int]], start_ms: int, end_ms: int
                       ) -> tuple[int, list[Invalid], list[str]]:
    opens = [start for start, _ in spans]
    checked = 0
    uncovered = 0
    missing = 0
    invalid: list[Invalid] = []
    for kind, key in (("BAR", "bar_close_utc_ms"), ("CANDIDATE", "signal_close_utc_ms")):
        for ref, bar in ea.rows[kind]:
            if not in_window(bar[key], start_ms, end_ms):
                continue
            if bar["htf_status"] == "MISSING":
                missing += 1
                continue
            m5_open = bar[key] - M5_MS
            active = bisect_right(opens, m5_open) - 1
            if active < 1 or m5_open >= spans[active][1]:
                uncovered += 1
                continue
            expected_open, previous_close = spans[active - 1]
            if bar["htf_bar_open_utc_ms"] != expected_open or previous_close > m5_open:
                invalid.append(Invalid("EA", ref, f"{kind}: HTF source khong phai nen H4 vua dong, "
                                       f"can H4 open UTC {expected_open}"))
            checked += 1
    unverified = []
    if uncovered:
        unverified.append(f"{uncovered} dong nam ngoai do phu H4 reference")
    if missing:
        unverified.append(f"{missing} dong HTF MISSING trong cua so")
    if checked == 0:
        unverified.append("khong co dong HTF READY doi chieu duoc")
    return checked, invalid, unverified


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
    is_c_htf = ea.config_id.startswith("V31-C-") and kind in ("BAR", "CANDIDATE")
    spec = {**EA_SPEC[kind], **EA_HTF_SPEC} if is_c_htf else EA_SPEC[kind]
    columns = EA_HEADERS[kind] + list(EA_HTF_SPEC) if is_c_htf else EA_HEADERS[kind]
    expected = ["config_id", "run_id"] + columns
    if header != expected:
        ea.invalid.append(Invalid("EA", path,
                                  f"header {kind} khong dung hop dong 1.1 (co {len(header)} cot, can {len(expected)})"))
        return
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
                    for name, cell in zip(columns, row[2:])}
            _cross_check(kind, vals)
            if is_c_htf:
                _validate_htf_row(kind, vals)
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
        if ea.config_id.startswith("V31-C-"):
            missing_h4 = any(v.get("htf_status") == "MISSING" for _, v in ea.rows["BAR"])
            if missing_h4 and "HTF_DATA_MISSING" not in ea.summary["incomplete_reason"].split("|"):
                ea.invalid.append(Invalid("EA", summaries[0][0], "BAR co HTF MISSING nhung SUMMARY thieu HTF_DATA_MISSING"))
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
    """Return an EA BAR spread estimate, never an independently verified tolerance basis."""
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
    median = statistics.median(spreads) * point
    if not math.isfinite(median) or median <= 0:
        return None, "UNVERIFIED: median spread bang 0/invalid; khong the tao dung sai gia"
    return median, "UNVERIFIED: estimate tu EA BAR; can evidence doc lap duoc khai bao rieng"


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
    add("file bat buoc (9 KIND)", "UNVERIFIED" if missing else "OK",
        f"thieu {', '.join(missing)}" if missing else f"du {len(REQUIRED_KINDS)} KIND (ke ca file rong)")

    if not ea.meta:
        add("META", "UNVERIFIED", "khong co dong META hop le")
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
        add("SUMMARY", "UNVERIFIED", "thieu SUMMARY duy nhat; khong the danh gia ket thuc run")
    else:
        s = ea.summary
        if not s["run_complete"]:
            add("SUMMARY run_complete", "UNVERIFIED", f"run chua hoan chinh: {s['incomplete_reason']}")
        counters = {k: s[k] for k in ("skipped_bars", "process_resets", "write_errors", "data_missing_events")
                    if s[k]}
        add("SUMMARY bo dem mat du lieu", "UNVERIFIED" if counters else "OK",
            f"khac 0: {counters}" if counters else "skipped/resets/write_errors/missing = 0")
        if s["spread_unit"] != "points":
            add("SUMMARY spread_unit", "UNVERIFIED", f"spread_unit = {s['spread_unit']}")
        if s["end_state"] == "OPEN_AT_STOP":
            add("SUMMARY end state", "UNVERIFIED", "vi the PAPER con mo luc dung run; khong coi la vi the da dong")
        else:
            add("SUMMARY end state", "INFO", "FLAT luc dung run")

    bars = ea.bars
    if not bars:
        add("BAR co du lieu", "UNVERIFIED", "khong co dong BAR hop le nao")
    else:
        first = min(b["bar_close_utc_ms"] for b in bars)
        last = max(b["bar_close_utc_ms"] for b in bars)
        covered = first <= start_ms and last >= end_ms - M5_MS
        add("BAR phu cua so", "OK" if covered else "UNVERIFIED",
            "BAR phu tu dau den cuoi cua so" if covered else
            f"BAR close range={first}..{last} chua phu moc cua so; co the gap do market close, can session calendar de phan loai")
        bar_times = sorted(x["bar_close_utc_ms"] for x in bars)
        gap_pairs = [(a, b) for a, b in zip(bar_times, bar_times[1:]) if b - a > M5_MS]
        gaps = len(gap_pairs)
        gap_examples = ", ".join(f"{a}->{b} (+{(b-a)//1000}s)" for a, b in gap_pairs[:3]) or "khong co"
        rows.append(CheckRow("EA", "BAR gap > 1 M5", "INFO",
                             f"{gaps}; vi du close UTC ms: {gap_examples}. Gap khi thi truong dong/nghi le khong phai loi; can lich giao dich broker de phan loai gap trong gio mo cua."))
        if ea.summary is not None:
            s = ea.summary
            if s["first_processed_bar_utc_ms"] is None:
                add("SUMMARY moc xu ly", "UNVERIFIED", "first_processed_bar_utc_ms la NA trong khi BAR co du lieu")
            else:
                if s["first_processed_bar_utc_ms"] > first:
                    add("SUMMARY moc dau vs BAR", "UNVERIFIED",
                        "first_processed_bar_utc_ms nam sau BAR dau; co the log/moc dau khong day du")
                else:
                    rows.append(CheckRow("EA", "SUMMARY moc dau vs BAR", "INFO",
                                         "SUMMARY bao gom warmup truoc MinIdx; first BAR co the muon hon"))
                if s["last_processed_bar_utc_ms"] != last:
                    add("SUMMARY moc cuoi vs BAR", "UNVERIFIED",
                        f"SUMMARY last={s['last_processed_bar_utc_ms']}, BAR last={last}")
                else:
                    rows.append(CheckRow("EA", "SUMMARY moc cuoi vs BAR", "OK", "SUMMARY va BAR cung moc cuoi"))
            if s["processed_bars"] < len(bars):
                add("SUMMARY processed_bars vs BAR", "UNVERIFIED",
                    f"processed_bars={s['processed_bars']} nho hon {len(bars)} dong BAR")
            else:
                rows.append(CheckRow("EA", "SUMMARY processed_bars vs BAR", "INFO",
                                     f"processed_bars={s['processed_bars']} bao gom warmup; BAR={len(bars)} tu MinIdx"))
            spreads = [b["spread_pts"] for b in bars]
            problems = []
            n = s["spread_n"]
            if n != len(spreads):
                add("SUMMARY spread sample count vs BAR", "UNVERIFIED",
                    f"spread_n={n}, BAR rows={len(spreads)}; EA ghi mot sample spread cung luc moi BAR sau MinIdx")
            else:
                add("SUMMARY spread sample count vs BAR", "OK", f"{n} = {len(spreads)}")
                if s["spread_median_pts"] is None or abs(s["spread_median_pts"] - statistics.median(spreads)) > 1e-6:
                    problems.append("spread_median_pts khong khop BAR")
                if s["spread_min_pts"] != min(spreads) or s["spread_max_pts"] != max(spreads):
                    problems.append("min/max spread khong khop BAR")
            if n == len(spreads):
                add("SUMMARY spread doi chieu BAR", "INVALID" if problems else "OK",
                    "; ".join(problems) if problems else f"median/min/max khop {n} BAR")

            # The EA counts gaps over the full processed history; BAR begins at MinIdx.
            # Therefore full-run counts may exceed the visible BAR subset. Never treat
            # weekend/holiday closures as errors without a broker trading calendar.
            if s["data_gap_bars"] < gaps:
                add("SUMMARY data gaps vs BAR", "UNVERIFIED",
                    f"SUMMARY full-history={s['data_gap_bars']} nho hon {gaps} gap quan sat tu MinIdx")
            else:
                rows.append(CheckRow("EA", "SUMMARY data gaps vs BAR", "INFO",
                                     f"SUMMARY full-history={s['data_gap_bars']}; BAR subset tu MinIdx co {gaps} gap > 1 M5"))

    # EA 1.1 META records warmup/runtime start evidence. Missing/inconsistent evidence
    # is unverified, not malformed input; the source has no Pine-state snapshot.
    if ea.meta:
        warmup_keys = ("warmup_requested_bars", "warmup_received_bars", "warmup_status",
                       "warmup_first_bar_server", "warmup_first_bar_close_utc_ms",
                       "warmup_last_bar_server", "warmup_last_bar_close_utc_ms", "indicator_min_idx",
                       "ema_fast_seed_fraction_left", "ema_slow_seed_fraction_left",
                       "ema_trend_seed_fraction_left", "warmup_replay_mode", "start_state_position",
                       "start_state_equity_tv", "start_state_note", "parity_claim")
        missing_warmup = [k for k in warmup_keys if k not in ea.meta]
        if missing_warmup:
            add("META warmup/start-state evidence", "UNVERIFIED",
                f"thieu {', '.join(missing_warmup)}")
        else:
            try:
                requested = int(ea.meta["warmup_requested_bars"])
                received = int(ea.meta["warmup_received_bars"])
                min_idx = int(ea.meta["indicator_min_idx"])
                warm_first = parse_cell("key", ea.meta["warmup_first_bar_close_utc_ms"],
                                        "warmup_first_bar_close_utc_ms")
                warm_last = parse_cell("key", ea.meta["warmup_last_bar_close_utc_ms"],
                                       "warmup_last_bar_close_utc_ms")
                tv_initial = parse_cell("pos", ea.meta["tv_initial_capital"], "tv_initial_capital")
                start_equity = parse_cell("num", ea.meta["start_state_equity_tv"], "start_state_equity_tv")
                seeds = {key: parse_cell("num", ea.meta[key], key) for key in
                         ("ema_fast_seed_fraction_left", "ema_slow_seed_fraction_left",
                          "ema_trend_seed_fraction_left")}
                warm_problems = []
                if requested < 1500:
                    warm_problems.append(f"warmup_requested_bars={requested} (<1500)")
                if received < requested:
                    warm_problems.append(f"warmup_received_bars={received} < requested {requested}")
                if min_idx < 0 or min_idx >= received:
                    warm_problems.append(f"indicator_min_idx={min_idx} khong nam trong warmup")
                if warm_first >= warm_last:
                    warm_problems.append("warmup bar range rong/nguoc")
                if not SRV_RE.fullmatch(ea.meta["warmup_first_bar_server"]):
                    warm_problems.append("warmup_first_bar_server sai dinh dang")
                if not SRV_RE.fullmatch(ea.meta["warmup_last_bar_server"]):
                    warm_problems.append("warmup_last_bar_server sai dinh dang")
                if any(not 0 <= value <= 1 for value in seeds.values()):
                    warm_problems.append("EMA seed fraction phai nam trong [0,1]")
                if ea.meta["warmup_status"] != "READY":
                    warm_problems.append(f"warmup_status={ea.meta['warmup_status']}")
                if ea.meta["warmup_replay_mode"] != "REPLAY_NO_ENTRY":
                    warm_problems.append(f"warmup_replay_mode={ea.meta['warmup_replay_mode']}")
                if ea.meta["start_state_position"] != "FLAT":
                    warm_problems.append(f"start_state_position={ea.meta['start_state_position']}")
                if not ea.meta["start_state_note"].strip():
                    warm_problems.append("start_state_note rong")
                if abs(start_equity - tv_initial) > 1e-6:
                    warm_problems.append(f"start equity {start_equity} != initial capital {tv_initial}")
                if ea.meta["parity_claim"] != "UNVERIFIED":
                    warm_problems.append(f"parity_claim={ea.meta['parity_claim']}")
                add("META warmup/start-state evidence", "UNVERIFIED" if warm_problems else "INFO",
                    "; ".join(warm_problems) if warm_problems else
                    f"received={received}/{requested}; range={warm_first}..{warm_last}; min_idx={min_idx}; "
                    f"EMA seed fractions={seeds}; replay={ea.meta['warmup_replay_mode']}; "
                    f"EA start FLAT/equity={start_equity}; "
                    "day la state EA, khong thay the Pine state tai auditFrom")
            except (InvalidData, ValueError, KeyError):
                add("META warmup/start-state evidence", "UNVERIFIED", "gia tri warmup/start-state khong parse duoc")
    else:
        add("META warmup/start-state evidence", "UNVERIFIED", "khong co META de xac minh")

    for key in sorted(ea.positions):
        if not ea.legs.get(key):
            add("POSITION co LEG", "INVALID", f"POSITION khoa {key} khong co LEG")
    rows.append(CheckRow("EA", "so SIGNAL / POSITION / LEG", "INFO",
                         f"{len(ea.signals)} / {len(ea.positions)} / {sum(len(v) for v in ea.legs.values())}"))
    return rows, inv, unv


def attach_ea(ea: EAData) -> None:
    """Kept for API compatibility; gan du lieu POSITION vao SIGNAL da thuc hien trong _finalise."""
    return None
