#!/usr/bin/env python3
"""GD0 strategy parity analyzer (GD0-DATA-003, R3, v0.3.0-GD0).

Doi chieu log Pine AUDIT2 voi MT5 EA v1.1 CSV. Ma nguon chia thanh module:
  parity_schema.py  hang so, schema, bo phan tich o (cell)
  parity_pine.py    Pine AUDIT2: doc log, gan ban ghi, completeness
  parity_ea.py      EA 1.1 CSV: tim file, doc, completeness
  parity_match.py   khop 1-1, thong ke, muc gia, bang chung, List of trades
  parity.py         (file nay) phan tich tong hop, ket luan, bao cao, CLI

Nguyen tac:
* Pine v3.1.1 la chinh thuc. v3.1 chi de chan doan: moi ket qua UNVERIFIED.
* CONFIG_ID khong duoc lay tu tham so dong lenh de thay bang chung trong log.
* Ban ghi khong hop le duoc giu va bao INVALID_DATA. Bao cao chan doan van duoc tao.
* Trung lap khong lam tang MATCHED/Jaccard; trung lap chua giai quyet chan moi ket luan dat nguong.
* Khong tuyen bo Gate PASS/FAIL. Khong dua duong dan day du vao bao cao.
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from dataclasses import dataclass
from typing import Any

from parity_schema import (  # noqa: F401  (tai xuat cho tests va CLI)
    AMBIGUOUS, CLASSES, CONFIG_RE, CheckRow, DEFAULT_FROM, DEFAULT_TO, DUPLICATE_EA, DUPLICATE_TV, EA_HEADERS,
    EA_ONLY, INVALID_DATA, JACCARD_TECH_THRESHOLD, LEVELS, M5_MS, MATCHED, TOOL_VERSION, TV_ONLY,
    V_INVALID, V_MET, V_MET_PRICE, V_NA, V_NOT_MET, V_UNVERIFIED, VERDICT_TEXT, WRONG_DIRECTION,
    Invalid, InvalidData, Pair, Rec, UsageError, ms_to_iso, parse_time_ms, in_window, ms_value,
)
from parity_pine import PineData, attach_pine, load_pine, pine_checks  # noqa: F401
from parity_ea import EAData, discover_ea_files, ea_checks, load_ea, median_spread_price  # noqa: F401
from parity_match import (  # noqa: F401
    Evidence, attach_cause, counts, fmt_ratio, jaccard, level_result, level_stats, load_evidence, load_tv_trades,
    match, ratio, unresolved,
)
from parity_contract import cross_contract_checks  # noqa: F401


def parse_key(raw: Any) -> int:
    """Khoa M5 (ms UTC). Giu ten cu cho tests."""
    return ms_value(str(raw).strip(), "khoa", m5=True)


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
    unverified: list[str]
    checks: list[CheckRow]
    tv_trades: dict[str, int] | None
    median_spread: float | None
    tolerance: float | None
    tolerance_status: str
    levels: dict[str, dict[str, Any]]
    price_missing: int
    price_exceed: int
    evidence: list[Evidence]
    verdict_code: str
    verdict: str


def decide(cnt: dict[str, int], invalid: list[Invalid], unverified: list[str], ea_present: bool,
           price_exceed: int) -> str:
    """Ket luan ky thuat. Khong tra ve PASS/FAIL cua Gate."""
    if invalid:
        return V_INVALID
    if unverified or not ea_present:
        return V_UNVERIFIED
    if cnt["TV"] == 0 and cnt["EA"] == 0:
        return V_NA
    j = jaccard(cnt)
    if j is None:
        return V_NA
    if j < JACCARD_TECH_THRESHOLD:
        return V_NOT_MET
    return V_MET_PRICE if price_exceed else V_MET


def analyse(*, config_id: str, pine_path: str | None, ea_paths: list[str], ea_run: str | None,
            start: str, end: str, evidence_path: str | None = None, tv_trades_path: str | None = None,
            tv_offset: float | None = None, synthetic: bool = False) -> Analysis:
    if not CONFIG_RE.match(config_id):
        raise UsageError(f"CONFIG_ID '{config_id}' phai la V31-A-YYYYMMDD, V31-B-YYYYMMDD hoac CUSTOM")
    start_ms, end_ms = parse_time_ms(start), parse_time_ms(end)
    if start_ms >= end_ms:
        raise UsageError("--from phai truoc --to")
    if not pine_path or not os.path.isfile(pine_path):
        raise UsageError(f"khong tim thay --pine-log: {os.path.basename(pine_path or '')}")

    pine = load_pine(pine_path)
    invalid: list[Invalid] = list(pine.invalid)
    invalid += attach_pine(pine, config_id)
    pine_rows, pine_inv, pine_unv = pine_checks(pine, config_id, start_ms, end_ms)
    invalid += pine_inv
    checks: list[CheckRow] = list(pine_rows)
    unverified: list[str] = list(pine_unv)

    ea: EAData | None = None
    ignored: list[str] = []
    if ea_paths:
        ea, ignored = load_ea(ea_paths, config_id, ea_run)
        ea_rows, ea_inv, ea_unv = ea_checks(ea, config_id, start_ms, end_ms)
        invalid += ea.invalid + ea_inv
        checks += ea_rows
        unverified += ea_unv
        contract_rows, contract_invalid, contract_unverified = cross_contract_checks(pine, ea, config_id)
        checks += contract_rows
        invalid += contract_invalid
        unverified += contract_unverified
        if ignored:
            checks.append(CheckRow("EA", "file cua lan chay khac (bo qua, khong tron)", "INFO", str(len(ignored))))
    else:
        checks.append(CheckRow("EA", "file EA", "UNVERIFIED", "khong co file EA"))
        unverified.append("chua co du lieu EA (ben EA rong)")

    ea_all = ea.signals if ea else []
    tv_in = [r for r in pine.orders if in_window(r.key, start_ms, end_ms)]
    ea_in = [r for r in ea_all if in_window(r.key, start_ms, end_ms)]
    out_of_window = {"TV": len(pine.orders) - len(tv_in), "EA": len(ea_all) - len(ea_in)}

    pairs = match(tv_in, ea_in)
    cnt = counts(pairs)
    median_price, tol_status = median_spread_price(ea, start_ms, end_ms)
    tol = None if median_price is None else 0.5 * median_price
    levels = level_stats(pairs, tol)
    price_missing = sum(v["missing_one"] + v["na_both"] for v in levels.values())
    price_exceed = sum(v["exceed"] or 0 for v in levels.values())

    if cnt[MATCHED] and tol is None:
        unverified.append(f"dung sai gia UNVERIFIED ({tol_status})")
    if price_missing:
        unverified.append(f"{price_missing} o gia bat buoc thieu o mot ben hoac ca hai ben")
    u = unresolved(cnt)
    if u:
        unverified.append(f"{u} ban ghi trung lap hoac mo ho chua giai quyet (DUPLICATE/AMBIGUOUS)")

    evidence = load_evidence(evidence_path)
    tv_trades = None
    if tv_trades_path:
        if tv_offset is None:
            raise UsageError("--tv-trades can --tv-trades-utc-offset (mui gio xuat, tinh bang gio).")
        entries = [(ms, d) for ms, d in load_tv_trades(tv_trades_path, tv_offset) if in_window(ms, start_ms, end_ms)]
        tv_trades = {"entries": len(entries), "long": sum(1 for _, d in entries if d == 1),
                     "short": sum(1 for _, d in entries if d == -1)}

    code = decide(cnt, invalid, unverified, ea is not None, price_exceed)
    return Analysis(
        config_id=config_id, start_ms=start_ms, end_ms=end_ms, synthetic=synthetic, pine=pine, ea=ea,
        ignored_files=ignored, pairs=pairs, counts=cnt, out_of_window=out_of_window, invalid=invalid,
        unverified=unverified, checks=checks, tv_trades=tv_trades, median_spread=median_price,
        tolerance=tol, tolerance_status=tol_status, levels=levels, price_missing=price_missing,
        price_exceed=price_exceed, evidence=evidence, verdict_code=code, verdict=VERDICT_TEXT[code],
    )


# ----------------------------------------------------------------------------
# Bao cao
# ----------------------------------------------------------------------------

def short_ref(ref: str) -> str:
    """Chi giu ten file va so dong (khong dua duong dan day du vao tai lieu)."""
    if not ref:
        return ""
    import re
    m = re.match(r"^(.*):(\d+)$", ref)
    if m:
        return f"{os.path.basename(m.group(1))}:{m.group(2)}"
    return os.path.basename(ref)


CSV_FIELDS = (["config_id", "signal_close_utc_ms", "signal_close_utc_iso", "classification", "tv_dir", "ea_dir",
               "tv_ref", "ea_ref", "cause", "cause_status", "evidence"]
              + [f"{lv.name}_{s}" for lv in LEVELS for s in ("tv", "ea", "status", "abs_diff")]
              + ["tolerance_price"])


def cls_rows(ana: Analysis) -> list[dict[str, Any]]:
    from parity_match import level_result
    rows: list[dict[str, Any]] = []
    tol_txt = "NA" if ana.tolerance is None else f"{ana.tolerance:.6f}"
    for p in ana.pairs:
        rec = p.tv or p.ea
        cause, cstatus, evid = attach_cause(p, ana.evidence)
        row: dict[str, Any] = {
            "config_id": ana.config_id, "signal_close_utc_ms": rec.key, "signal_close_utc_iso": ms_to_iso(rec.key),
            "classification": p.cls, "tv_dir": p.tv.direction if p.tv else "",
            "ea_dir": p.ea.direction if p.ea else "", "tv_ref": short_ref(p.tv.ref) if p.tv else "",
            "ea_ref": short_ref(p.ea.ref) if p.ea else "", "cause": cause, "cause_status": cstatus,
            "evidence": evid, "tolerance_price": tol_txt,
        }
        for lv in LEVELS:
            if p.cls == MATCHED:
                status, d = level_result(lv, p, ana.tolerance)
            else:
                status, d = "NOT_COMPARED", None
            a = p.tv.vals.get(lv.tv) if p.tv else None
            b = p.ea.vals.get(lv.ea) if p.ea else None
            row[f"{lv.name}_tv"] = "NA" if a is None else f"{a:.6f}"
            row[f"{lv.name}_ea"] = "NA" if b is None else f"{b:.6f}"
            row[f"{lv.name}_status"] = status
            row[f"{lv.name}_abs_diff"] = "NA" if d is None else f"{d:.6f}"
        rows.append(row)
    for inv in ana.invalid:
        from_pine = inv.source == "PINE"
        rows.append({"config_id": ana.config_id, "classification": INVALID_DATA,
                     "tv_ref": short_ref(inv.ref) if from_pine else "",
                     "ea_ref": "" if from_pine else short_ref(inv.ref), "evidence": inv.reason,
                     "tolerance_price": tol_txt})
    return rows


def write_csv(ana: Analysis, path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore")
        w.writeheader()
        for row in cls_rows(ana):
            w.writerow(row)


def _fmt(v: float | None) -> str:
    return "N/A" if v is None else f"{v:.4f}"


def verdict_display(ana: Analysis) -> str:
    """Chuoi ket luan hien thi. Khong lap ma khi noi dung da bat dau bang ma (vi du UNVERIFIED: ...)."""
    if ana.verdict.startswith(ana.verdict_code):
        return ana.verdict
    return f"{ana.verdict_code}: {ana.verdict}"


def write_markdown(ana: Analysis, path: str) -> None:
    c = ana.counts
    tv_n, ea_n, m = c["TV"], c["EA"], c[MATCHED]
    jac, rec_, prec = jaccard(c), ratio(m, c["TV"]), ratio(m, c["EA"])
    tol_text = (f"{ana.tolerance:.6f} (0,5 x trung vi spread {ana.median_spread:.6f})"
                if ana.tolerance is not None else f"UNVERIFIED ({ana.tolerance_status})")
    pine, ea = ana.pine, ana.ea
    L: list[str] = []
    a = L.append
    if ana.synthetic:
        a("> **SYNTHETIC - KHONG PHAI DU LIEU THAT.** Bao cao mau de kiem tra cong cu. Khong dung lam ket qua chien luoc.")
        a("")
    a(f"# Bao cao parity - {ana.config_id}")
    a("")
    a(f"- Cong cu: parity.py {TOOL_VERSION} (Pine 3.1.1 chinh thuc; EA 1.1)")
    a(f"- Cua so (thoi diem dong nen, UTC): tu {ms_to_iso(ana.start_ms)} (bao gom) den {ms_to_iso(ana.end_ms)} (loai tru)")
    is_default = (ana.start_ms, ana.end_ms) == (parse_time_ms(DEFAULT_FROM), parse_time_ms(DEFAULT_TO))
    a("- Cua so: mac dinh (02/11/2026 00:00 den 28/11/2026 00:00 gio Viet Nam, UTC+7)" if is_default
      else "- Cua so: tuy chinh (--from/--to), khong phai cua so mac dinh")
    a(f"- Pine: phien ban `{pine.version or 'khong co'}`, so dong AUDIT2: {pine.audit_lines}")
    a(f"- EA: RUN_ID `{ea.run_id if ea else 'N/A'}`, so file: {len(ea.files) if ea else 0}")
    a("")
    a("## 1. Ket luan ky thuat")
    a("")
    a(f"**{verdict_display(ana)}**. Day chi la ket luan ky thuat, khong tuyen bo Gate.")
    a("")
    if ana.unverified:
        a("Ly do chua ket luan duoc:")
        for r in ana.unverified:
            a(f"- {r}")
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
    a(f"| DUPLICATE_TV (trung lap phia TV, khong tang MATCHED) | {c[DUPLICATE_TV]} |")
    a(f"| DUPLICATE_EA (trung lap phia EA, khong tang MATCHED) | {c[DUPLICATE_EA]} |")
    a(f"| AMBIGUOUS (khoa co trung lap, ban ghi don chua giai quyet) | {c[AMBIGUOUS]} |")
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
    a("## 4. Doi chieu bo sung: List of trades (chi dem entry)")
    a("")
    if ana.tv_trades is not None:
        t = ana.tv_trades
        a(f"- Entry trong cua so: {t['entries']} (long {t['long']}, short {t['short']}).")
        a(f"- ORDER TV trong cua so: {tv_n}. Chenh lech chi de tham khao; dinh dang cot la gia dinh.")
    else:
        a("Khong co file --tv-trades; muc nay khong duoc tinh.")
    a("")
    a("## 5. Chi tiet mismatch va ban ghi khong hop le")
    a("")
    mism = [p for p in ana.pairs if p.cls != MATCHED]
    if not mism and not ana.invalid:
        a("Khong co mismatch va khong co ban ghi khong hop le.")
    else:
        a("| Phan loai | Thoi diem dong nen (UTC) | Huong TV | Huong EA | Nguyen nhan | Trang thai | Tham chieu |")
        a("|---|---|---|---|---|---|---|")
        for p in mism:
            rec_p = p.tv or p.ea
            cause, cstatus, _ = attach_cause(p, ana.evidence)
            a(f"| {p.cls} | {ms_to_iso(rec_p.key)} | {p.tv.direction if p.tv else '-'} | "
              f"{p.ea.direction if p.ea else '-'} | {cause or '-'} | {cstatus or '-'} | {short_ref(rec_p.ref)} |")
        for inv in ana.invalid:
            a(f"| INVALID_DATA | - | - | - | - | - | {short_ref(inv.ref)}: {inv.reason} |")
    a("")
    a("Chi gan nguyen nhan khi co bang chung (file --evidence). Mac dinh la UNKNOWN / OPEN.")
    a("")
    a("## 6. Chenh gia (chi cap MATCHED)")
    a("")
    a(f"Dung sai: {tol_text}")
    a("")
    a("| Chi tieu | Giai doan | So sanh | Trung vi | Lon nhat | Vuot dung sai | Thieu 1 ben | NA ca hai (bat buoc) | Khong ap dung |")
    a("|---|---|---|---|---|---|---|---|---|")
    for lv in LEVELS:
        s = ana.levels[lv.name]
        exceed = "UNVERIFIED" if s["exceed"] is None else str(s["exceed"])
        a(f"| {lv.name} | {s['phase']} | {s['n']} | {_fmt(s['median'])} | {_fmt(s['max'])} | {exceed} | "
          f"{s['missing_one']} | {s['na_both']} | {s['not_applicable']} |")
    a("")
    a("Quy uoc: initial SL so voi initial SL; TP du kien so voi TP du kien; TP sau fill so voi FILL/POSITION;")
    a("thoat TP chi so khi ca hai ben co TP khop; SL cuoi so voi SL cuoi. Khong so SL exit voi TP.")
    a("NA ca hai ben o muc bat buoc se chan PASS (khong duoc coi la khop).")
    a("")
    a("## 7. Kiem tra completeness va CONFIG_ID")
    a("")
    a("| Pham vi | Kiem tra | Trang thai | Chi tiet |")
    a("|---|---|---|---|")
    for row in ana.checks:
        a(f"| {row.scope} | {row.name} | {row.status} | {row.detail} |")
    a("")
    a("## 8. Gioi han du lieu")
    a("")
    a(f"- Spread: {ana.tolerance_status if ana.tolerance is None else 'lay tu BAR cua EA (spread_pts x mt5_point), spread_unit = points'}.")
    a("- Pine v3.1 (neu co) khong co CONFIG_ID: ket qua la UNVERIFIED, khong duoc thay bang --config-id.")
    a("- Ket qua nay chi la so dem va chenh lech. Unit test PASS khong dong nghia du lieu thuc da duoc kiem chung.")
    a("- POSITION.TP1/runnerTP cuoi cua Pine khong co truong tuong duong trong EA 1.1; chua doi chieu.")
    a("")
    a("## 9. Ke hoach dieu tra")
    a("")
    a("Moi mismatch can bang chung rieng (vi du OHLC cua nen tu hai nguon, log ATR, log pivot). "
      "Ghi vao file `--evidence` voi cac cot: signal_close_utc_ms, dir, cause, status, evidence.")
    a("")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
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
    p = argparse.ArgumentParser(description="GD0 strategy parity analyzer (Pine AUDIT2 v3.1.1 vs MT5 EA v1.1).")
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
            config_id=args.config_id, pine_path=args.pine_log,
            ea_paths=discover_ea_files(args.ea_dir, args.ea_file), ea_run=args.ea_run_id,
            start=args.start, end=args.end, evidence_path=args.evidence,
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
          f"WRONG_DIRECTION={c[WRONG_DIRECTION]} DUP={c[DUPLICATE_TV] + c[DUPLICATE_EA]} "
          f"AMBIGUOUS={c[AMBIGUOUS]} INVALID={len(ana.invalid)}")
    print(verdict_display(ana))
    return 0


if __name__ == "__main__":
    sys.exit(main())
