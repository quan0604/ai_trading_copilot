"""Khop TV (Pine ORDER) va EA (SIGNAL) theo khoa + huong; thong ke; bang chung nguyen nhan (GD0-DATA-002, D02/D04).

Quy tac D02: mot khoa co trung lap o bat ky ben nao thi khong ghep 1-1 cho khoa do.
Moi ban ghi trung duoc giu va gan DUPLICATE_TV / DUPLICATE_EA; ban ghi don cung khoa la AMBIGUOUS.
Trung lap khong tang MATCHED, khong tang Jaccard.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import statistics
from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from parity_schema import (
    AMBIGUOUS, CAUSE_STATUS, CAUSES, CLASSES, DUPLICATE_EA, DUPLICATE_TV, EA_ONLY, LEVELS, MATCHED, TV_ONLY,
    WRONG_DIRECTION, InvalidData, Level, Pair, Rec, UsageError, parse_dir_text, parse_key_text,
    read_text,
)


def match(tv: list[Rec], ea: list[Rec]) -> list[Pair]:
    by_key: dict[int, dict[str, list[Rec]]] = defaultdict(lambda: {"TV": [], "EA": []})
    for r in tv:
        by_key[r.key]["TV"].append(r)
    for r in ea:
        by_key[r.key]["EA"].append(r)

    pairs: list[Pair] = []
    for key in sorted(by_key):
        tv_dir = {d: [r for r in by_key[key]["TV"] if r.direction == d] for d in (1, -1)}
        ea_dir = {d: [r for r in by_key[key]["EA"] if r.direction == d] for d in (1, -1)}
        has_dup = any(len(v) > 1 for v in tv_dir.values()) or any(len(v) > 1 for v in ea_dir.values())
        if has_dup:
            for d in (1, -1):
                for r in tv_dir[d]:
                    pairs.append(Pair(r, None, DUPLICATE_TV if len(tv_dir[d]) > 1 else AMBIGUOUS))
                for r in ea_dir[d]:
                    pairs.append(Pair(None, r, DUPLICATE_EA if len(ea_dir[d]) > 1 else AMBIGUOUS))
            continue
        left_tv = {d: v[0] for d, v in tv_dir.items() if v}
        left_ea = {d: v[0] for d, v in ea_dir.items() if v}
        for d in (1, -1):
            if d in left_tv and d in left_ea:
                pairs.append(Pair(left_tv.pop(d), left_ea.pop(d), MATCHED))
        for d in (1, -1):
            if d in left_tv and -d in left_ea:
                pairs.append(Pair(left_tv.pop(d), left_ea.pop(-d), WRONG_DIRECTION))
        pairs += [Pair(r, None, TV_ONLY) for r in left_tv.values()]
        pairs += [Pair(None, r, EA_ONLY) for r in left_ea.values()]
    return pairs


def counts(pairs: list[Pair]) -> dict[str, int]:
    c = {k: 0 for k in CLASSES}
    for p in pairs:
        c[p.cls] += 1
    c["TV"] = sum(1 for p in pairs if p.tv is not None)
    c["EA"] = sum(1 for p in pairs if p.ea is not None)
    return c


def unresolved(c: dict[str, int]) -> int:
    return c[DUPLICATE_TV] + c[DUPLICATE_EA] + c[AMBIGUOUS]


def ratio(num_: int, den: int) -> float | None:
    return None if den == 0 else num_ / den


def fmt_ratio(v: float | None) -> str:
    return "N/A" if v is None else f"{v * 100:.2f}%"


def jaccard(c: dict[str, int]) -> float | None:
    return ratio(c[MATCHED], c["TV"] + c["EA"] - c[MATCHED])


# ----------------------------------------------------------------------------
# So sanh muc gia (chi cap MATCHED). NA-NA o muc bat buoc khong duoc tinh la PASS.
# ----------------------------------------------------------------------------

def level_result(lv: Level, p: Pair, tol: float | None) -> tuple[str, float | None]:
    t = p.tv.vals if p.tv else {}
    e = p.ea.vals if p.ea else {}
    a, b = t.get(lv.tv), e.get(lv.ea)
    if a is None and b is None:
        return ("NA_BOTH_REQUIRED" if lv.required(t, e) else "NOT_APPLICABLE"), None
    if a is None or b is None:
        return "MISSING_ONE_SIDE", None
    d = abs(a - b)
    if tol is None:
        return "COMPARED_NO_TOL", d
    return ("EXCEEDS" if d > tol else "WITHIN_TOL"), d


def level_stats(pairs: list[Pair], tol: float | None) -> dict[str, dict[str, Any]]:
    stats: dict[str, dict[str, Any]] = {}
    for lv in LEVELS:
        diffs: list[float] = []
        tally: dict[str, int] = defaultdict(int)
        for p in pairs:
            if p.cls != MATCHED:
                continue
            status, d = level_result(lv, p, tol)
            tally[status] += 1
            if d is not None:
                diffs.append(d)
        stats[lv.name] = {
            "phase": lv.phase, "n": len(diffs),
            "median": statistics.median(diffs) if diffs else None,
            "max": max(diffs) if diffs else None,
            "exceed": (tally["EXCEEDS"] if tol is not None else None),
            "missing_one": tally["MISSING_ONE_SIDE"],
            "na_both": tally["NA_BOTH_REQUIRED"],
            "not_applicable": tally["NOT_APPLICABLE"],
        }
    return stats


# ----------------------------------------------------------------------------
# Bang chung nguyen nhan (chi gan khi co file --evidence)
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
            key = parse_key_text(row["signal_close_utc_ms"])
            d_raw = (row.get("dir") or "").strip()
            direction = parse_dir_text(d_raw) if d_raw else None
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
    if pair.cls in (MATCHED, DUPLICATE_TV, DUPLICATE_EA, AMBIGUOUS):
        return "", "", ""
    rec = pair.tv or pair.ea
    for ev in evidence:
        if ev.key == rec.key and (ev.direction is None or ev.direction == rec.direction):
            return ev.cause, ev.status, ev.text
    return "UNKNOWN", "OPEN", ""


# ----------------------------------------------------------------------------
# TradingView List of trades (bo sung, chi dem; dinh dang cot la gia dinh)
# ----------------------------------------------------------------------------

def load_tv_trades(path: str, offset_hours: float) -> list[tuple[int, int]]:
    rows = _tv_rows(path)
    if not rows:
        return []
    keys = {k.strip().lower(): k for k in rows[0].keys()}
    type_col, time_col = keys.get("type"), keys.get("date and time")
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
