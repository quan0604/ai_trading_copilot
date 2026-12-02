#!/usr/bin/env python3
"""GD0-R12: chuan hoa H4 MT5 sang UTC, doi chieu H4 MT5/TradingView va kiem EMA H4.

Chi dung thu vien chuan Python. Khong suy doan quy tac gio server: moi lenh deu bat buoc --server-rule.

Quy tac gio server (--server-rule):
  ny-close  GMT+2 khi DST My tat, GMT+3 khi DST My bat (quy tac trong META/EA, CHUA PO XAC NHAN)
  fixed:N   lech co dinh N gio (N nguyen, -12..14)

Thoi gian noi bo la datetime khong mui gio: UTC hoac gio server, ghi ro o tung ham.

Lenh:
  convert  H4 MT5 raw (gio server) -> CSV UTC cho --ea-h4-reference, kem bao cao chan/phu cua so
  probe    thu cac quy tac gio server tren H4 MT5 raw va dem so khop voi H4 TradingView
  compare  so H4 MT5 UTC voi H4 TradingView raw theo ranh gioi va OHLC, kem nen M5 -> nguon H4
  ema      kiem EMA200 TradingView voi hai seed (SMA va gia dong dau tien)
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import re
import sys
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

H4 = dt.timedelta(hours=4)
M5 = dt.timedelta(minutes=5)
MS = dt.timedelta(milliseconds=1)
EPOCH = dt.datetime(1970, 1, 1)
VN_OFFSET = dt.timedelta(hours=7)
PRICE_KEYS = ("open", "high", "low", "close")
EMA_TOLERANCE = 0.005  # mot phan nghin lon hon 0,5 cent, du cho lam tron 2 chu so thap phan
MIN_EMA_HISTORY = 1000


class InputError(Exception):
    """Du lieu dau vao khong dung dinh dang hoac thieu cot."""


class TimeMapError(Exception):
    """Thoi gian server khong anh xa duy nhat sang UTC."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


# ---------------------------------------------------------------- quy tac gio
def nth_sunday(year: int, month: int, n: int) -> dt.date:
    first = dt.date(year, month, 1)
    return first + dt.timedelta(days=(6 - first.weekday()) % 7 + 7 * (n - 1))


def us_dst_bounds_utc(year: int) -> tuple[dt.datetime, dt.datetime]:
    """DST My theo UTC: bat dau CN thu 2 thang 3 luc 07:00 UTC, ket thuc CN dau thang 11 luc 06:00 UTC."""
    start = dt.datetime.combine(nth_sunday(year, 3, 2), dt.time(7, 0))
    end = dt.datetime.combine(nth_sunday(year, 11, 1), dt.time(6, 0))
    return start, end


class NyCloseRule:
    name = "ny-close"
    candidates = (2, 3)

    def offset_at(self, utc: dt.datetime) -> int:
        start, end = us_dst_bounds_utc(utc.year)
        return 3 if start <= utc < end else 2


class FixedRule:
    def __init__(self, hours: int):
        self.hours = hours
        self.name = f"fixed:{hours}"
        self.candidates = (hours,)

    def offset_at(self, utc: dt.datetime) -> int:
        return self.hours


def parse_rule(text: str | None):
    if text == "ny-close":
        return NyCloseRule()
    match = re.fullmatch(r"fixed:(-?\d{1,2})", text or "")
    if not match or not -12 <= int(match.group(1)) <= 14:
        raise InputError(f"--server-rule khong hop le: {text!r} (dung ny-close hoac fixed:N)")
    return FixedRule(int(match.group(1)))


def server_to_utc(local: dt.datetime, rule) -> dt.datetime:
    """Anh xa gio server sang UTC. Tu choi thoi gian khong ton tai hoac lap lai (DST)."""
    found = []
    for offset in rule.candidates:
        utc = local - dt.timedelta(hours=offset)
        if rule.offset_at(utc) == offset:
            found.append(utc)
    if not found:
        raise TimeMapError("KHONG_TON_TAI")
    if len(found) > 1:
        raise TimeMapError("MO_HO")
    return found[0]


def ms_of(value: dt.datetime) -> int:
    return (value - EPOCH) // MS


def fmt_utc(value: dt.datetime | None) -> str:
    return "NA" if value is None else value.strftime("%Y-%m-%d %H:%M") + "Z"


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as source:
        for chunk in iter(lambda: source.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


# ---------------------------------------------------------------- doc CSV
def _read_text(path: str | Path) -> str:
    raw = Path(path).read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise InputError("file khong phai UTF-8 hoac UTF-16") from exc


def _sniff_delimiter(first_line: str) -> str:
    counts = {delim: first_line.count(delim) for delim in ("\t", ";", ",")}
    best = max(counts, key=counts.get)
    if counts[best] == 0:
        raise InputError("khong xac dinh duoc dau phan cach CSV (tab, ; hoac ,)")
    return best


def _norm_header(name: str) -> str:
    return re.sub(r"[<>\s_]", "", name).lower()


def _parse_local(text: str) -> dt.datetime:
    text = text.strip()
    for fmt in ("%Y.%m.%d %H:%M:%S", "%Y.%m.%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return dt.datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise InputError(f"thoi gian khong dung dinh dang: {text[:32]!r}")


def _rows(text: str):
    delim = _sniff_delimiter(text.splitlines()[0])
    reader = csv.reader(io.StringIO(text), delimiter=delim)
    for row in reader:
        if any(cell.strip() for cell in row):
            yield reader.line_num, row


@dataclass(frozen=True)
class RawBar:
    line: int
    local_open: dt.datetime
    prices: tuple[str, str, str, str]


def read_mt5_raw(path: str | Path) -> tuple[list[RawBar], dict]:
    """Doc H4 MT5 xuat ra. Thoi gian la gio server. Cot can: thoi gian (hoac date + time) va OHLC."""
    text = _read_text(path)
    lines = _rows(text)
    try:
        line_no, header_row = next(lines)
    except StopIteration as exc:
        raise InputError("file trong") from exc
    header = [_norm_header(cell) for cell in header_row]

    def column(name: str):
        return header.index(name) if name in header else None

    missing = [key for key in PRICE_KEYS if column(key) is None]
    if missing:
        raise InputError(f"thieu cot {missing}; header={header}")
    if column("date") is not None and column("time") is not None:
        date_col, time_col = column("date"), column("time")
    elif column("datetime") is not None:
        date_col, time_col = column("datetime"), None
    elif column("time") is not None:
        date_col, time_col = column("time"), None
    else:
        raise InputError(f"thieu cot thoi gian; header={header}")
    price_cols = [column(key) for key in PRICE_KEYS]

    bars: list[RawBar] = []
    for line, row in lines:
        try:
            stamp = row[date_col] if time_col is None else f"{row[date_col]} {row[time_col]}"
            prices = tuple(row[col].strip() for col in price_cols)
        except IndexError as exc:
            raise InputError(f"dong {line} thieu o") from exc
        for value in prices:
            try:
                Decimal(value)
            except InvalidOperation as exc:
                raise InputError(f"dong {line}: gia khong hop le {value[:16]!r}") from exc
        bars.append(RawBar(line, _parse_local(stamp), prices))
    info = {"rows": len(bars), "header": header, "delimiter": _sniff_delimiter(text.splitlines()[0])}
    return bars, info


# ---------------------------------------------------------------- chuyen doi H4
@dataclass
class Resolved:
    line: int
    local_open: dt.datetime
    open_utc: dt.datetime
    close_utc: dt.datetime
    prices: tuple[str, str, str, str]


@dataclass
class Blocked:
    line: int
    local_open: dt.datetime
    reason: str


@dataclass
class Converted:
    rule: str
    resolved: list[Resolved]
    blocked: list[Blocked]
    unsorted_input: int
    input_rows: int


def convert(raw: list[RawBar], rule) -> Converted:
    """Anh xa tung nen H4 sang UTC. Nen khong chac chan bi chan thay vi doan."""
    unsorted = sum(1 for a, b in zip(raw, raw[1:]) if b.local_open < a.local_open)
    counts = Counter(bar.local_open for bar in raw)
    resolved: list[Resolved] = []
    blocked: list[Blocked] = []
    for bar in sorted(raw, key=lambda b: (b.local_open, b.line)):
        local = bar.local_open
        if counts[local] > 1:
            blocked.append(Blocked(bar.line, local, "TRUNG_GIO_SERVER"))
            continue
        if local.minute or local.second or local.hour % 4:
            blocked.append(Blocked(bar.line, local, "NGOAI_LUOI_H4_SERVER"))
            continue
        try:
            open_utc = server_to_utc(local, rule)
        except TimeMapError as exc:
            blocked.append(Blocked(bar.line, local, f"MO_{exc.reason}"))
            continue
        try:
            close_utc = server_to_utc(local + H4, rule)
        except TimeMapError as exc:
            blocked.append(Blocked(bar.line, local, f"DONG_{exc.reason}"))
            continue
        if not dt.timedelta(0) < close_utc - open_utc <= H4:
            blocked.append(Blocked(bar.line, local, "THOI_LUONG_NGOAI_0_4H"))
            continue
        resolved.append(Resolved(bar.line, local, open_utc, close_utc, bar.prices))
    resolved.sort(key=lambda r: r.open_utc)
    clean: list[Resolved] = []
    for index, item in enumerate(resolved):
        overlaps = (index + 1 < len(resolved) and resolved[index + 1].open_utc < item.close_utc) or (
            index > 0 and resolved[index - 1].close_utc > item.open_utc)
        if overlaps:
            blocked.append(Blocked(item.line, item.local_open, "CHONG_LAN_UTC"))
        else:
            clean.append(item)
    blocked.sort(key=lambda b: b.line)
    return Converted(rule.name, clean, blocked, unsorted, len(raw))


@dataclass
class WindowSelection:
    start_utc: dt.datetime
    end_utc: dt.datetime
    prior: Resolved | None
    emitted: list[Resolved]
    cut_blocked: list[Blocked]
    blocked_in_window: list[Blocked]
    gaps: list[tuple[dt.datetime, dt.datetime]]
    status: str
    reasons: list[str] = field(default_factory=list)


def select_window(conv: Converted, start_utc: dt.datetime, end_utc: dt.datetime) -> WindowSelection:
    """Chon chuoi H4 lien tuc phu cua so. Duoi nen bi chan la vung khong duoc dung lam tham chieu."""
    reasons: list[str] = []
    before = [r for r in conv.resolved if r.open_utc < start_utc]
    prior = before[-1] if before else None
    window_items = [r for r in conv.resolved if start_utc <= r.open_utc < end_utc]
    if prior is None:
        reasons.append("THIEU_NEN_LIEN_TRUOC_CUA_SO")
    # Chan nam giua nen lien truoc va cuoi cua so (theo gio server) lam mat tinh lien tuc.
    if not window_items:
        reasons.append("KHONG_CO_NEN_H4_TRONG_CUA_SO")
    elif window_items[-1].close_utc < end_utc:
        reasons.append("CHUA_CHUNG_MINH_PHU_MOC_CUOI_CUA_SO")
    last_local = window_items[-1].local_open if window_items else None
    first_local = prior.local_open if prior else (window_items[0].local_open if window_items else None)
    blocked_in_window = []
    if first_local is not None and last_local is not None:
        blocked_in_window = [b for b in conv.blocked if first_local < b.local_open <= last_local]
    if blocked_in_window:
        reasons.append("CO_NEN_BI_CHAN_TRONG_CUA_SO")
    cut_candidates = [b for b in conv.blocked if prior is not None and b.local_open <= prior.local_open]
    cut_local = max((b.local_open for b in cut_candidates), default=None)
    cut_blocked = [b for b in conv.blocked if cut_local is not None and b.local_open <= cut_local]
    emitted = [r for r in conv.resolved if cut_local is None or r.local_open > cut_local]
    gaps = _gaps(conv.resolved, start_utc, end_utc)
    status = "OK" if not reasons else "BLOCKED"
    return WindowSelection(start_utc, end_utc, prior, emitted, cut_blocked, blocked_in_window, gaps, status,
                           reasons)


def _gaps(resolved: list[Resolved], start: dt.datetime, end: dt.datetime):
    gaps = []
    cursor = start
    for item in resolved:
        if item.close_utc <= cursor or item.open_utc >= end:
            continue
        if item.open_utc > cursor:
            gaps.append((cursor, min(item.open_utc, end)))
        cursor = max(cursor, item.close_utc)
        if cursor >= end:
            break
    if cursor < end:
        gaps.append((cursor, end))
    return [(a, b) for a, b in gaps if b > a]


def write_reference_csv(path: str | Path, rows: list[Resolved], rule_name: str) -> None:
    """CSV cho --ea-h4-reference: bar_open_utc_ms, bar_close_utc_ms; kem cot kiem tra de doc."""
    header = ["bar_open_utc_ms", "bar_close_utc_ms", "duration_h", "server_open", "open", "high", "low", "close",
              "close_basis"]
    with open(path, "w", encoding="utf-8", newline="") as target:
        writer = csv.writer(target, lineterminator="\n")
        writer.writerow(header)
        for item in rows:
            duration = (item.close_utc - item.open_utc) / dt.timedelta(hours=1)
            writer.writerow([ms_of(item.open_utc), ms_of(item.close_utc), f"{duration:g}",
                             item.local_open.strftime("%Y.%m.%d %H:%M"), *item.prices,
                             f"server_open+4h mapped with {rule_name}"])


def check_reference_rows(rows: list[Resolved]) -> list[str]:
    """Kiem tra giong load_h4_reference cua analyzer: tang dan, khong trung, khong chong lan, do dai 0-4h."""
    problems = []
    for prev, cur in zip(rows, rows[1:]):
        if cur.open_utc <= prev.open_utc:
            problems.append(f"thu tu sai tai {cur.open_utc}")
        if cur.open_utc < prev.close_utc:
            problems.append(f"chong lan tai {cur.open_utc}")
    for item in rows:
        if not dt.timedelta(0) < item.close_utc - item.open_utc <= H4:
            problems.append(f"do dai ngoai 0-4h tai {item.open_utc}")
    return problems


# ---------------------------------------------------------------- phan loai khoang trong
def ny_offset_hours(utc: dt.datetime) -> int:
    """Lech gio New York so voi UTC: -4 khi DST My, -5 khi khong."""
    start, end = us_dst_bounds_utc(utc.year)
    return -4 if start <= utc < end else -5


def weekend_closed_utc(instant: dt.datetime) -> bool:
    """Khoang dong cua theo lich OANDA XAU/USD: Thu 6 17:00 NY den CN 17:00 NY (chua tinh ngay le)."""
    ny = instant + dt.timedelta(hours=ny_offset_hours(instant))
    weekday = ny.weekday()  # thu 2 = 0, CN = 6
    if weekday == 5:
        return True
    if weekday == 4 and ny.time() >= dt.time(17):
        return True
    if weekday == 6 and ny.time() < dt.time(17):
        return True
    return False


def classify_gap(start: dt.datetime, end: dt.datetime) -> str:
    cursor = start
    step = dt.timedelta(minutes=5)
    while cursor < end:
        if not weekend_closed_utc(cursor):
            return "CAN_DOI_CHIEU_LICH_PHIEN"
        cursor += step
    return "CUOI_TUAN_THEO_LICH_OANDA"


# ---------------------------------------------------------------- probe va so sanh
@dataclass
class TvBar:
    line: int
    open_utc: dt.datetime
    prices: tuple[str, str, str, str]
    ema: str | None


def read_tv_raw(path: str | Path) -> tuple[list[TvBar], dict]:
    """Doc H4 TradingView xuat ra. Cot time la epoch giay UTC (hoac ISO co Z/UTC)."""
    text = _read_text(path)
    lines = _rows(text)
    try:
        _, header_row = next(lines)
    except StopIteration as exc:
        raise InputError("file TradingView trong") from exc
    header = [_norm_header(cell) for cell in header_row]
    if "time" not in header:
        raise InputError(f"thieu cot time; header={header}")
    time_col = header.index("time")
    price_cols = []
    for key in PRICE_KEYS:
        if key not in header:
            raise InputError(f"thieu cot {key}; header={header}")
        price_cols.append(header.index(key))
    ema_cols = [i for i, name in enumerate(header) if name.startswith("ema")]
    ema_col = ema_cols[0] if ema_cols else None
    bars = []
    for line, row in lines:
        raw_time = row[time_col].strip()
        bars.append(TvBar(line, _tv_time(raw_time, line), tuple(row[c].strip() for c in price_cols),
                          row[ema_col].strip() if ema_col is not None else None))
    info = {"rows": len(bars), "header": header, "ema_column": header[ema_col] if ema_col is not None else None}
    return bars, info


def _tv_time(text: str, line: int) -> dt.datetime:
    if re.fullmatch(r"\d{9,13}", text):
        number = int(text)
        if number > 10**11:  # epoch mili giay
            return EPOCH + dt.timedelta(milliseconds=number)
        return EPOCH + dt.timedelta(seconds=number)
    try:
        parsed = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise InputError(f"TradingView dong {line}: thoi gian khong hop le {text[:24]!r}") from exc
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(dt.timezone.utc).replace(tzinfo=None)
    return parsed


def probe(raw: list[RawBar], tv: list[TvBar], rules) -> list[dict]:
    tv_by_open = {b.open_utc: b for b in tv}
    results = []
    for rule in rules:
        conv = convert(raw, rule)
        boundary = ohlc = 0
        for item in conv.resolved:
            match = tv_by_open.get(item.open_utc)
            if match is None:
                continue
            boundary += 1
            if _same_prices(item.prices, match.prices):
                ohlc += 1
        results.append({"rule": rule.name, "resolved": len(conv.resolved), "blocked": len(conv.blocked),
                        "boundary_match": boundary, "ohlc_match": ohlc})
    return results


def _same_prices(a, b) -> bool:
    return all(Decimal(x) == Decimal(y) for x, y in zip(a, b))


def _diff_prices(a, b) -> str:
    parts = []
    for key, x, y in zip(PRICE_KEYS, a, b):
        if Decimal(x) != Decimal(y):
            parts.append(f"{key} {x} vs {y}")
    return "; ".join(parts)


@dataclass
class Compared:
    open_utc: dt.datetime
    category: str
    detail: str
    mt5_close: dt.datetime | None
    mt5_prices: tuple | None
    tv_prices: tuple | None
    tv_open: dt.datetime | None


def compare(mt5_rows: list[Resolved], tv: list[TvBar]) -> list[Compared]:
    """Phan loai tung nen theo mo UTC. Khac ranh gioi tach rieng khoi cung ranh gioi khac gia."""
    tv_by_open = {b.open_utc: b for b in tv}
    tv_opens = [b.open_utc for b in tv]
    mt5_opens = {r.open_utc for r in mt5_rows}
    out: list[Compared] = []
    for item in mt5_rows:
        match = tv_by_open.get(item.open_utc)
        if match is not None:
            if _same_prices(item.prices, match.prices):
                cat, detail = "OHLC_KHOP", ""
            else:
                cat, detail = "CUNG_BIEN_KHAC_GIA", _diff_prices(item.prices, match.prices)
            out.append(Compared(item.open_utc, cat, detail, item.close_utc, item.prices, match.prices,
                                match.open_utc))
        else:
            nearest = _nearest(tv_opens, item.open_utc)
            detail = "TV khong co nen mo tai moc nay" if nearest is None else (
                f"TV mo gan nhat {fmt_utc(nearest)}, lech {(nearest - item.open_utc)}")
            out.append(Compared(item.open_utc, "KHAC_BIEN_MT5", detail, item.close_utc, item.prices, None,
                                nearest))
    for tv_bar in tv:
        if tv_bar.open_utc not in mt5_opens and mt5_rows and mt5_rows[0].open_utc <= tv_bar.open_utc <= mt5_rows[-1].open_utc:
            out.append(Compared(tv_bar.open_utc, "KHAC_BIEN_TV", "MT5 khong co nen mo tai moc nay", None, None,
                                tv_bar.prices, tv_bar.open_utc))
    out.sort(key=lambda c: c.open_utc)
    return out


def _nearest(sorted_opens: list[dt.datetime], target: dt.datetime):
    if not sorted_opens:
        return None
    pos = bisect_right(sorted_opens, target)
    candidates = sorted_opens[max(0, pos - 1):pos + 1]
    return min(candidates, key=lambda x: abs(x - target))


def h4_source_for_m5(spans: list[Resolved], m5_open: dt.datetime) -> Resolved | None:
    """Giong analyzer: nen M5 mo tai m5_open dung nguon la nen H4 truoc nen H4 chua no (khi do da dong)."""
    opens = [s.open_utc for s in spans]
    active = bisect_right(opens, m5_open) - 1
    if active < 1 or m5_open >= spans[active].close_utc:
        return None
    return spans[active - 1]


# ---------------------------------------------------------------- EMA
def ema_check(tv: list[TvBar], length: int = 200, tol: float = EMA_TOLERANCE, min_history: int = MIN_EMA_HISTORY,
              tail: int = 100) -> dict:
    """So EMA TradingView voi hai seed: SMA cua 'length' nen dau, va gia dong nen dau tien."""
    closes = [float(b.prices[3]) for b in tv]
    emas = [float(b.ema) if b.ema not in (None, "") else None for b in tv]
    n = len(closes)
    if n < length:
        return {"verdict": "CHUA_DU_NEN", "bars": n}
    if all(v is None for v in emas):
        return {"verdict": "KHONG_CO_COT_EMA_HOAC_RONG", "bars": n}
    alpha = 2.0 / (length + 1)
    seed_a = [None] * n
    value = sum(closes[:length]) / length
    seed_a[length - 1] = value
    for i in range(length, n):
        value = alpha * closes[i] + (1 - alpha) * value
        seed_a[i] = value
    seed_b = [None] * n
    value = closes[0]
    seed_b[0] = value
    for i in range(1, n):
        value = alpha * closes[i] + (1 - alpha) * value
        seed_b[i] = value
    idx = [i for i in range(length - 1, n) if emas[i] is not None]
    tail_idx = idx[-tail:] if idx else []

    def worst(seed, indices):
        return max((abs(seed[i] - emas[i]) for i in indices), default=float("nan"))

    result = {
        "bars": n,
        "first_tv_ema": tv[idx[0]].open_utc if idx else None,
        "last_tv_ema": tv[idx[-1]].open_utc if idx else None,
        "tail_bars": len(tail_idx),
        "tail_max_diff_seed_sma": worst(seed_a, tail_idx),
        "tail_max_diff_seed_first_close": worst(seed_b, tail_idx),
        "tol": tol,
    }
    a_ok = result["tail_max_diff_seed_sma"] <= tol + 1e-9
    b_ok = result["tail_max_diff_seed_first_close"] <= tol + 1e-9
    if n < min_history:
        verdict = "CHUA_DU_LICH_SU_DE_KET_LUAN"
    elif a_ok and b_ok:
        verdict = "HOI_TU_TREN_DUOI_CHUOI_DU_LICH_SU"
    elif a_ok:
        verdict = "KHOP_SEED_SMA"
    elif b_ok:
        verdict = "KHOP_SEED_GIA_DAU"
    else:
        verdict = "KHONG_KHOP_CAN_KIEM_CHUOI"
    result["verdict"] = verdict
    return result


# ---------------------------------------------------------------- CLI
def _parse_window_vn(text: str) -> dt.datetime:
    """Doc thoi diem gio VN (UTC+7 co dinh) va tra ve UTC naive."""
    return _parse_local(text) - VN_OFFSET


def _load_reference_csv(path: str | Path) -> list[Resolved]:
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        for line, row in enumerate(reader, 2):
            start = dt.datetime(1970, 1, 1) + dt.timedelta(milliseconds=int(row["bar_open_utc_ms"]))
            end = dt.datetime(1970, 1, 1) + dt.timedelta(milliseconds=int(row["bar_close_utc_ms"]))
            prices = (row["open"], row["high"], row["low"], row["close"])
            rows.append(Resolved(line, dt.datetime.strptime(row["server_open"], "%Y.%m.%d %H:%M"), start, end,
                                 prices))
    return rows


def _cmd_convert(args) -> int:
    rule = parse_rule(args.server_rule)
    raw, info = read_mt5_raw(args.mt5_raw)
    conv = convert(raw, rule)
    start = _parse_window_vn(args.window_start_vn)
    end = _parse_window_vn(args.window_end_vn)
    sel = select_window(conv, start, end)
    lines = [
        "# Bao cao chuan hoa H4 MT5 sang UTC (GD0-R12)",
        "",
        f"- Nguon: {Path(args.mt5_raw).name}, SHA-256 {sha256_file(args.mt5_raw)}",
        f"- Quy tac gio server: {rule.name} (quy tac nguoi chay cung cap)",
        f"- Cot: {info['header']}, dau phan cach: {info['delimiter']!r}, so dong: {info['rows']}",
        f"- Dong bi chan: {len(conv.blocked)}, nen da anh xa: {len(conv.resolved)}, dong nhap khong sap xep: {conv.unsorted_input}",
        f"- Cua so UTC: {fmt_utc(start)} den {fmt_utc(end)} (tu {args.window_start_vn} den {args.window_end_vn} gio VN)",
        f"- Trang thai phu cua so: {sel.status} {sel.reasons}",
        f"- Nen lien truoc cua so: {fmt_utc(sel.prior.open_utc) if sel.prior else 'NA'}"
        f" den {fmt_utc(sel.prior.close_utc) if sel.prior else 'NA'}",
        f"- So nen xuat ra: {len(sel.emitted)}; bo {len(conv.resolved) - len(sel.emitted)} nen truoc nen bi chan cuoi cung",
        "",
        "## Dong bi chan (gio server)",
    ]
    for item in conv.blocked:
        lines.append(f"- dong {item.line}: {item.local_open:%Y.%m.%d %H:%M} server, ly do {item.reason}")
    lines += ["", "## Khoang trong trong cua so (UTC)"]
    for a, b in sel.gaps:
        lines.append(f"- {fmt_utc(a)} -> {fmt_utc(b)}, {(b - a)}, {classify_gap(a, b)}")
    if args.out and sel.status == "OK":
        write_reference_csv(args.out, sel.emitted, rule.name)
        problems = check_reference_rows(sel.emitted)
        lines += ["", f"- Kiem tra dinh dang analyzer: {'OK' if not problems else problems[:5]}"]
    elif args.out:
        lines += ["", "- Khong ghi CSV UTC vi phu cua so BLOCKED. Xem ly do ben tren."]
    text = "\n".join(lines) + "\n"
    if args.report:
        Path(args.report).write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0 if sel.status == "OK" else 2


def _cmd_probe(args) -> int:
    raw, _ = read_mt5_raw(args.mt5_raw)
    tv, _ = read_tv_raw(args.tv_raw)
    rules = [FixedRule(h) for h in range(-1, 5)] + [NyCloseRule()]
    for row in probe(raw, tv, rules):
        print(row)
    return 0


def _cmd_compare(args) -> int:
    rows = _load_reference_csv(args.mt5_utc)
    tv, _ = read_tv_raw(args.tv_raw)
    around = dt.datetime.fromisoformat(args.around_utc.replace("Z", ""))
    results = compare(rows, tv)
    counts = Counter(c.category for c in results)
    print("Tong hop toan bo phan chung:", dict(counts))
    before = [r for r in rows if r.open_utc < around][-args.n:]
    after = [r for r in rows if r.open_utc >= around][:args.n]
    sample = {r.open_utc for r in before + after}
    for c in results:
        if c.open_utc in sample:
            print(fmt_utc(c.open_utc), c.category, c.detail)
    for boundary in [r.open_utc for r in after[:2]]:
        for m5 in (boundary - M5, boundary):
            src = h4_source_for_m5(rows, m5)
            print(f"M5 mo {fmt_utc(m5)} dung nguon H4 mo {fmt_utc(src.open_utc) if src else 'KHONG_CO'}")
    return 0


def _cmd_ema(args) -> int:
    tv, info = read_tv_raw(args.tv_raw)
    print(ema_check(tv, length=args.length, min_history=args.min_history))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("convert", help="H4 MT5 raw -> UTC CSV")
    p.add_argument("--mt5-raw", required=True)
    p.add_argument("--server-rule", required=True)
    p.add_argument("--window-start-vn", default="2026-11-02 00:00")
    p.add_argument("--window-end-vn", default="2026-11-28 00:00")
    p.add_argument("--out")
    p.add_argument("--report")
    p.set_defaults(func=_cmd_convert)

    p = sub.add_parser("probe", help="thu quy tac gio server tren H4 MT5 va TradingView")
    p.add_argument("--mt5-raw", required=True)
    p.add_argument("--tv-raw", required=True)
    p.set_defaults(func=_cmd_probe)

    p = sub.add_parser("compare", help="so H4 MT5 UTC voi TradingView")
    p.add_argument("--mt5-utc", required=True)
    p.add_argument("--tv-raw", required=True)
    p.add_argument("--around-utc", required=True, help="moc bien, vi du 2026-11-01T06:00:00")
    p.add_argument("--n", type=int, default=10)
    p.set_defaults(func=_cmd_compare)

    p = sub.add_parser("ema", help="kiem EMA TradingView")
    p.add_argument("--tv-raw", required=True)
    p.add_argument("--length", type=int, default=200)
    p.add_argument("--min-history", type=int, default=MIN_EMA_HISTORY)
    p.set_defaults(func=_cmd_ema)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (InputError, ValueError) as exc:
        print(f"LOI: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
