"""Pine AUDIT2: doc log, gan FILL/LEG/POSITION vao ORDER, kiem tra completeness (GD0-DATA-002).

Ban v3.1.1 la chinh thuc (CONFIG_ID o cuoi META va POSITION). Ban v3.1 chi de chan doan: moi ket qua
duoc danh dau UNVERIFIED va CONFIG_ID KHONG duoc lay tu tham so dong lenh de thay the.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from parity_schema import (
    PINE_LEGACY, PINE_OFFICIAL, PLAIN_WARN_RE, CheckRow, Invalid, InvalidData, Rec,
    check_record, pine_specs, read_text, parse_dir_text, ms_value,
)


@dataclass
class PineData:
    path: str
    audit_lines: int = 0
    version: str = ""
    meta_count: int = 0
    meta: dict[str, Any] = field(default_factory=dict)
    orders: list[Rec] = field(default_factory=list)
    fills: dict[int, list[dict[str, Any]]] = field(default_factory=lambda: defaultdict(list))
    legs: dict[int, list[dict[str, Any]]] = field(default_factory=lambda: defaultdict(list))
    legs_not_own: int = 0
    positions: dict[int, list[dict[str, Any]]] = field(default_factory=lambda: defaultdict(list))
    summaries: list[dict[str, Any]] = field(default_factory=list)
    research_summary_count: int = 0
    other_kinds: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    refs: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))  # GAP, NO_FILL, ...
    invalid: list[Invalid] = field(default_factory=list)

    @property
    def official(self) -> bool:
        return self.version == PINE_OFFICIAL


def load_pine(path: str) -> PineData:
    data = PineData(path=path)
    try:
        text = read_text(path)
    except (OSError, InvalidData) as exc:
        data.invalid.append(Invalid("PINE", path, f"khong doc duoc log: {exc}"))
        return data

    records: list[tuple[str, list[str], str]] = []
    for n, raw_line in enumerate(text.splitlines(), 1):
        ref = f"{path}:{n}"
        pos = raw_line.find("AUDIT2,")
        if pos < 0:
            warn = PLAIN_WARN_RE.search(raw_line)
            if warn:
                data.refs[warn.group(1)].append(ref)
            continue
        data.audit_lines += 1
        body = raw_line[pos + len("AUDIT2,"):].strip().split(",")
        records.append((ref, body, raw_line.strip()[:200]))

    metas = [(r, b, line) for r, b, line in records if b[0] == "META"]
    data.meta_count = len(metas)
    if not metas:
        data.invalid.append(Invalid("PINE", path, "thieu dong AUDIT2,META (log bi cat hoac sai file)"))
        version = ""
    else:
        version = metas[0][1][1].strip() if len(metas[0][1]) > 1 else ""
        if version not in (PINE_OFFICIAL, PINE_LEGACY):
            data.invalid.append(Invalid("PINE", metas[0][0],
                                        f"phien ban Pine '{version[:16]}' khong duoc ho tro"))
    data.version = version
    specs = pine_specs(official=version == PINE_OFFICIAL)

    if len(metas) > 1:
        for ref, _, _ in metas:
            data.invalid.append(Invalid("PINE", ref,
                                        f"META trung lap ({len(metas)} dong): log tron nhieu lan chay hoac bi lap"))
    parsed_meta: list[dict[str, Any]] = []
    for ref, body, line in metas:
        try:
            parsed_meta.append(check_record(body, specs["META"], ref))
        except (InvalidData, ValueError) as exc:
            data.invalid.append(Invalid("PINE", ref, str(exc), line))
    if parsed_meta:
        data.meta = parsed_meta[0]
        signatures = {(m.get("CONFIG_ID"), m["auditFrom"], m["auditTo"]) for m in parsed_meta}
        if len(signatures) > 1:
            data.invalid.append(Invalid("PINE", path,
                                        f"lan chay tron: {len(signatures)} cau hinh META khac nhau trong log"))

    for ref, body, line in records:
        kind = body[0]
        if kind == "META":
            continue
        try:
            if kind not in specs:
                data.other_kinds[kind] += 1
                continue
            v = check_record(body, specs[kind], ref)
            if kind == "ORDER":
                data.orders.append(Rec(source="TV", config_id="", key=v["pKey"], direction=v["direction"],
                                       ref=ref, vals={
                                           "pbar": v["pBar"], "signal_close": v["signalClose"],
                                           "planned_entry": v["plannedEntry"], "sl_initial": v["initialSL"],
                                           "tp1": v["TP1"], "tp2": v["runnerTP"], "atr": v["ATR"],
                                           "qty_planned": v["plannedQty"]}))
            elif kind == "FILL":
                data.fills[v["pKey"]].append({"ref": ref, "actual_entry": v["actualEntry"],
                                              "tp1_after": v["TP1AfterFill"],
                                              "tp2_after": v["runnerTPAfterFill"]})
            elif kind == "LEG":
                if v["pKey"] is None:              # leg cua lenh khong thuoc chien luoc nay
                    data.legs_not_own += 1
                    continue
                data.legs[v["pKey"]].append({"ref": ref, "exit_id": v["exitId"],
                                             "exit_reason": v["exitReason"], "exit_price": v["exitPrice"]})
            elif kind == "POSITION":
                data.positions[v["pKey"]].append({
                    "ref": ref, "sl_initial": v["initialSL"], "sl_final": v["finalSL"],
                    "tp1_hit": v["TP1Hit"], "config": v.get("CONFIG_ID"),
                    "net_pnl": v["netPnL"], "leg_count": v["legCount"]})
            elif kind == "SUMMARY":
                data.summaries.append(v)
            elif kind == "RESEARCH_SUMMARY":
                data.research_summary_count += 1
            elif kind in ("GAP", "NO_FILL", "SIZE_REJECT"):
                data.refs[kind].append(ref)
        except (InvalidData, ValueError) as exc:
            data.invalid.append(Invalid("PINE", ref, str(exc), line))
    return data


def attach_pine(p: PineData, config_id: str) -> list[Invalid]:
    """Loai ban ghi mo coi, trung lap, sai CONFIG_ID; gan FILL/LEG TP/POSITION vao ORDER."""
    inv: list[Invalid] = []
    order_keys = {o.key for o in p.orders}

    for table, kind in ((p.fills, "FILL"), (p.legs, "LEG"), (p.positions, "POSITION")):
        for key in list(table):
            if key not in order_keys:
                for item in table.pop(key):
                    inv.append(Invalid("PINE", item["ref"], f"{kind} mo coi: khong co ORDER cho khoa {key}"))

    if p.official:
        for key in list(p.positions):
            keep = []
            for item in p.positions[key]:
                if item["config"] != config_id:
                    inv.append(Invalid("PINE", item["ref"],
                                       f"POSITION CONFIG_ID {item['config']} khac {config_id}"))
                else:
                    keep.append(item)
            if keep:
                p.positions[key] = keep
            else:
                p.positions.pop(key)

    for table, kind in ((p.fills, "FILL"), (p.positions, "POSITION")):
        for key in list(table):
            if len(table[key]) > 1:
                for item in table.pop(key):
                    inv.append(Invalid("PINE", item["ref"], f"{kind} trung lap cho khoa {key}"))

    for key in list(p.positions):
        if not p.legs.get(key):
            for item in p.positions.pop(key):
                inv.append(Invalid("PINE", item["ref"], f"POSITION khong co LEG nao cho khoa {key}"))

    for o in p.orders:
        fills = p.fills.get(o.key)
        if fills:
            f = fills[0]
            o.vals.update(entry_fill=f["actual_entry"], tp1_after=f["tp1_after"], tp2_after=f["tp2_after"],
                          has_fill=True)
        legs = p.legs.get(o.key, [])
        # TP1 = leg TP1 thoat dung TP1. TP2 = leg RUN thoat dung TP2. SL/BE/Trail khong bao gio la TP.
        tp1 = [x for x in legs if x["exit_id"] == "TP1" and x["exit_reason"] == "TP1"]
        tp2 = [x for x in legs if x["exit_id"] == "RUN" and x["exit_reason"] == "TP2"]
        if len(tp1) > 1 or len(tp2) > 1:
            inv.append(Invalid("PINE", o.ref, f"nhieu leg TP cung loai cho khoa {o.key}"))
        o.vals.update(has_tp1_leg=bool(tp1), tp1_fill=tp1[0]["exit_price"] if len(tp1) == 1 else None,
                      has_tp2_leg=bool(tp2), tp2_fill=tp2[0]["exit_price"] if len(tp2) == 1 else None)
        pos = p.positions.get(o.key)
        if pos:
            o.vals.update(sl_final=pos[0]["sl_final"], sl_initial_pos=pos[0]["sl_initial"],
                          has_position=True, tp1_hit=pos[0]["tp1_hit"])
    return inv


def pine_checks(p: PineData, config_id: str, start_ms: int, end_ms: int
                ) -> tuple[list[CheckRow], list[Invalid], list[str]]:
    rows: list[CheckRow] = []
    inv: list[Invalid] = []
    unv: list[str] = []

    def add(name: str, status: str, detail: str) -> None:
        rows.append(CheckRow("PINE", name, status, detail))
        if status == "INVALID":
            inv.append(Invalid("PINE", p.path, f"{name}: {detail}"))
        elif status == "UNVERIFIED":
            unv.append(f"Pine {name}: {detail}")

    def expect_one(name: str, n: int) -> None:
        if n == 1:
            add(name, "OK", "1 dong")
        elif n == 0:
            add(name, "INVALID", "thieu (log bi cat)")
        else:
            add(name, "INVALID", f"{n} dong")

    if p.version == PINE_OFFICIAL:
        add("phien ban", "OK", "3.1.1 (chinh thuc)")
    elif p.version == PINE_LEGACY:
        add("phien ban", "UNVERIFIED", "3.1 la ban chan doan: khong co CONFIG_ID, ket qua khong xac nhan")
    else:
        add("phien ban", "INVALID", f"'{p.version[:16] or 'khong co'}' khong duoc ho tro")

    if p.meta_count == 1:
        add("META duy nhat", "OK", "1 dong")
    elif p.meta_count == 0:
        add("META duy nhat", "INVALID", "thieu dong META")
    else:
        add("META duy nhat", "INVALID", f"{p.meta_count} dong META (log tron hoac lap)")

    meta = p.meta
    if meta:
        if p.official:
            if meta.get("CONFIG_ID") == config_id:
                add("CONFIG_ID trong META", "OK", config_id)
            else:
                add("CONFIG_ID trong META", "INVALID", f"META ghi {meta.get('CONFIG_ID')}, can {config_id}")
        else:
            add("CONFIG_ID trong META", "UNVERIFIED", "v3.1 khong co CONFIG_ID; khong thay bang --config-id")
        add("timeframe", "OK" if meta["timeframe"] == "5" else "INVALID",
            f"META timeframe = {meta['timeframe']} (can 5)")
        af, at = meta["auditFrom"], meta["auditTo"]
        if af >= at:
            add("audit window", "INVALID", "auditFrom >= auditTo")
        elif start_ms >= af and end_ms <= at:
            add("audit window", "OK", "cua so phan tich nam trong audit window")
        else:
            add("audit window", "UNVERIFIED", "cua so phan tich nam ngoai audit window [auditFrom, auditTo)")

    expect_one("RESEARCH_SUMMARY", p.research_summary_count)
    expect_one("SUMMARY", len(p.summaries))

    gaps = len(p.refs["GAP"])
    add("GAP (thieu chi tiet leg)", "OK" if gaps == 0 else "INVALID",
        "khong co" if gaps == 0 else f"{gaps} dong: log thieu chi tiet leg")

    for name in ("NO_FILL", "SIZE_REJECT", "QTY_MISMATCH", "RECOVERY"):
        rows.append(CheckRow("PINE", f"so dong {name}", "INFO", str(len(p.refs[name]))))
    rows.append(CheckRow("PINE", "LEG khong thuoc vi the (pKey=NA)", "INFO", str(p.legs_not_own)))
    for kind, n in sorted(p.other_kinds.items()):
        rows.append(CheckRow("PINE", f"loai khac {kind}", "INFO", str(n)))

    if len(p.summaries) == 1:
        s = p.summaries[0]
        n_pos = sum(len(v) for v in p.positions.values())
        n_legs = sum(len(v) for v in p.legs.values())
        add("SUMMARY.closedPositions = so POSITION",
            "OK" if s["closedPositions"] == n_pos else "INVALID",
            f"SUMMARY {s['closedPositions']}, log co {n_pos}")
        if s["strategyClosedTrades"] != n_legs:
            add("SUMMARY.strategyClosedTrades = so LEG", "UNVERIFIED",
                f"SUMMARY {s['strategyClosedTrades']}, log co {n_legs} LEG thuoc vi the")
        else:
            add("SUMMARY.strategyClosedTrades = so LEG", "OK", f"{n_legs} = {n_legs}")
        for label, field_name, refs_kind in (
                ("rejectedOrders vs SIZE_REJECT", "rejectedOrders", "SIZE_REJECT"),
                ("fillMismatches vs NO_FILL", "fillMismatches", "NO_FILL"),
                ("qtyMismatches vs QTY_MISMATCH", "qtyMismatches", "QTY_MISMATCH")):
            n = len(p.refs[refs_kind])
            if s[field_name] != n:
                add(f"SUMMARY {label}", "UNVERIFIED", f"SUMMARY {s[field_name]}, log co {n} dong")
            else:
                add(f"SUMMARY {label}", "OK", f"{n} = {n}")
        if s["inPosition"]:
            add("inPosition", "UNVERIFIED", "log ket thuc khi con vi the mo")
    return rows, inv, unv
