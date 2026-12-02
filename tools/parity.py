#!/usr/bin/env python3
"""GD0 strategy parity analyzer (GD0-DATA-005, v0.4.0-GD0-DATA-005).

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
import json
import math
import os
import random
import statistics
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
from parity_ea import (  # noqa: F401
    EAData, check_h4_reference, discover_ea_files, ea_checks, load_ea, load_h4_reference, median_spread_price,
)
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
    tolerance_verified: bool
    tolerance_source: str
    spread_structural_status: str
    spread_provenance_status: str
    spread_coverage_status: str
    spread_sample_count: int
    spread_sample_first_utc_ms: int | None
    spread_sample_last_utc_ms: int | None
    tick_inventory: dict[str, Any] | None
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
            tv_offset: float | None = None, synthetic: bool = False,
            spread_evidence_path: str | None = None, spread_evidence_source: str | None = None,
            spread_evidence_independent: bool = False,
            tick_inventory_path: str | None = None, ea_h4_reference_path: str | None = None) -> Analysis:
    if not CONFIG_RE.match(config_id):
        raise UsageError(f"CONFIG_ID '{config_id}' phai la V31-A-YYYYMMDD, V31-B-YYYYMMDD, V31-C-YYYYMMDD hoac CUSTOM")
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
        if config_id.startswith("V31-C-"):
            if ea_h4_reference_path:
                try:
                    spans = load_h4_reference(ea_h4_reference_path)
                except (OSError, InvalidData) as exc:
                    raise UsageError(f"H4 reference khong hop le: {exc}") from exc
                h4_count, h4_invalid, h4_pending = check_h4_reference(ea, spans, start_ms, end_ms)
                invalid += h4_invalid
                unverified += h4_pending
                h4_status = "INVALID" if h4_invalid else ("UNVERIFIED" if h4_pending else "OK")
                checks.append(CheckRow("EA", "H4 reference", h4_status,
                                       f"{h4_count} dong doi chieu, {len(h4_invalid)} dong sai"))
            else:
                reason = "chua co --ea-h4-reference de xac nhan H4 da dong gan nhat"
                checks.append(CheckRow("EA", "H4 reference", "UNVERIFIED", reason))
                unverified.append(reason)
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
    ea_median_price, ea_tol_status = median_spread_price(ea, start_ms, end_ms)
    tolerance_verified = False
    tolerance_source = "EA BAR spread_pts x mt5_point" if ea_median_price is not None else "N/A"
    median_price = ea_median_price
    tol_status = ea_tol_status
    ea_spread_timestamps = [bar["bar_close_utc_ms"] for bar in (ea.bars if ea else [])
                             if in_window(bar["bar_close_utc_ms"], start_ms, end_ms)]
    spread_sample_count = len(ea_spread_timestamps)
    spread_structural_status = (
        f"EA BAR parsed; {spread_sample_count} in-window BAR rows" if spread_sample_count
        else "NOT_ESTABLISHED: no usable in-window spread rows"
    )
    spread_provenance_status = "EA CSV origin is not authenticated by this tool"
    spread_coverage_status = "NOT_ESTABLISHED: export completeness and quote-window coverage are unverified"
    spread_sample_first_utc_ms = min(ea_spread_timestamps) if ea_spread_timestamps else None
    spread_sample_last_utc_ms = max(ea_spread_timestamps) if ea_spread_timestamps else None
    if spread_evidence_path:
        try:
            spread_samples = load_spread_samples(
                spread_evidence_path, spread_evidence_source, start_ms, end_ms)
            spread_sample_count = spread_samples.sample_count
            spread_sample_first_utc_ms = spread_samples.first_utc_ms
            spread_sample_last_utc_ms = spread_samples.last_utc_ms
            spread_structural_status = spread_samples.structural_status
            spread_provenance_status = (
                "OPERATOR_DECLARED_INDEPENDENT; source and attestation are not authenticated"
                if spread_evidence_independent else "NO_OPERATOR_INDEPENDENCE_ATTESTATION; source is not authenticated"
            )
            spread_coverage_status = "NOT_ESTABLISHED: sample count/span do not prove complete window coverage"
            if spread_samples.median is not None and spread_samples.median > 0:
                median_price = spread_samples.median
                tolerance_source = (spread_evidence_source or "").strip()
                tol_status = ("UNVERIFIED: spread samples passed structural checks only; provenance and coverage "
                              "are not authenticated; tolerance remains provisional")
            else:
                evidence_status = f"UNVERIFIED: {spread_samples.status}"
                tol_status = (f"{evidence_status}; EA BAR estimate retained as provisional diagnostic only"
                              if ea_median_price is not None else evidence_status)
                tolerance_source = ("EA BAR spread_pts x mt5_point (provisional diagnostic only)"
                                    if ea_median_price is not None else "UNVERIFIED source")
        except InvalidData:
            spread_structural_status = "FAIL: external spread CSV failed structural validation; details withheld"
            spread_provenance_status = "UNVERIFIED: invalid input cannot establish provenance"
            spread_coverage_status = "UNVERIFIED: invalid input cannot establish window coverage"
            tol_status = "UNVERIFIED: external spread evidence is invalid; any EA BAR value is provisional only"
            tolerance_source = ("EA BAR spread_pts x mt5_point (provisional diagnostic only)"
                                if ea_median_price is not None else "INVALID external spread evidence")
    elif spread_evidence_source:
        raise UsageError("--spread-evidence-source can chi dung cung --spread-evidence-csv")
    elif ea_median_price is not None:
        tol_status = ("UNVERIFIED: EA BAR estimate is provisional; independent evidence, provenance, and "
                      "window coverage are not established")
    else:
        spread_structural_status = ea_tol_status
    tol = None if median_price is None else 0.5 * median_price
    if tol is not None and (not math.isfinite(tol) or tol <= 0):
        tol = None
        tolerance_verified = False
        tol_status = "UNVERIFIED: derived price tolerance is zero or invalid"
    levels = level_stats(pairs, tol)
    price_missing = sum(v["missing_one"] + v["na_both"] for v in levels.values())
    price_exceed = sum(v["exceed"] or 0 for v in levels.values())

    if not tolerance_verified:
        unverified.append(f"spread verification UNVERIFIED ({tol_status}); diagnostic tolerance is provisional only")
    if price_missing:
        unverified.append(f"{price_missing} o gia bat buoc thieu o mot ben hoac ca hai ben")
    u = unresolved(cnt)
    if u:
        unverified.append(f"{u} ban ghi trung lap hoac mo ho chua giai quyet (DUPLICATE/AMBIGUOUS)")

    evidence = load_evidence(evidence_path)
    tick_inventory = load_tick_inventory_summary(tick_inventory_path, start_ms, end_ms) if tick_inventory_path else None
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
        tolerance=tol, tolerance_status=tol_status, tolerance_verified=tolerance_verified,
        tolerance_source=tolerance_source, spread_structural_status=spread_structural_status,
        spread_provenance_status=spread_provenance_status, spread_coverage_status=spread_coverage_status,
        spread_sample_count=spread_sample_count, spread_sample_first_utc_ms=spread_sample_first_utc_ms,
        spread_sample_last_utc_ms=spread_sample_last_utc_ms,
        tick_inventory=tick_inventory, levels=levels, price_missing=price_missing,
        price_exceed=price_exceed, evidence=evidence, verdict_code=code, verdict=VERDICT_TEXT[code],
    )


@dataclass
class SpreadSamples:
    median: float | None
    status: str
    structural_status: str
    sample_count: int
    first_utc_ms: int | None
    last_utc_ms: int | None


def load_spread_samples(path: str, source: str | None, start_ms: int, end_ms: int,
                        reservoir_size: int = 200_000) -> SpreadSamples:
    """Validate quote rows and calculate an exact or bounded-reservoir diagnostic median."""
    if not source or not source.strip():
        raise UsageError("--spread-evidence-csv can --spread-evidence-source de ghi ro nguon doc lap")
    if source.strip().casefold() in {"ea", "ea bar", "ea summary", "feed inspector median"}:
        raise UsageError("spread evidence source phai la mau doc lap khai bao ro; khong nhan median EA/Feed Inspector tu dong")
    try:
        with open(path, "r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh, strict=True)
            required = {"timestamp_utc_ms", "bid", "ask"}
            header = [h.strip() for h in reader.fieldnames or []]
            if len(header) != len(required) or len(set(header)) != len(header) or set(header) != required:
                raise InvalidData("spread evidence CSV schema: can cot timestamp_utc_ms,bid,ask")
            reader.fieldnames = header
            if reservoir_size < 1:
                raise InvalidData("spread reservoir size must be positive")
            spreads: list[float] = []
            sample_count = outside_count = total_rows = 0
            first_utc_ms = last_utc_ms = None
            rng = random.Random(0x5A5EED)
            for n, row in enumerate(reader, 2):
                total_rows += 1
                if None in row or any(value is None for value in row.values()):
                    raise InvalidData(f"spread evidence CSV dong {n} sai so cot")
                try:
                    ts_raw = (row.get("timestamp_utc_ms") or "").strip()
                    if not ts_raw.isdecimal():
                        raise InvalidData(f"timestamp_utc_ms sai tai dong {n}")
                    ts = int(ts_raw)
                    bid = float((row.get("bid") or "").strip())
                    ask = float((row.get("ask") or "").strip())
                    if not math.isfinite(bid) or not math.isfinite(ask) or bid <= 0 or ask <= 0 or ask < bid:
                        raise InvalidData(f"bid/ask invalid tai dong {n}")
                    if ts < start_ms or ts >= end_ms:
                        outside_count += 1
                        continue
                    sample_count += 1
                    first_utc_ms = ts if first_utc_ms is None else min(first_utc_ms, ts)
                    last_utc_ms = ts if last_utc_ms is None else max(last_utc_ms, ts)
                    spread = ask - bid
                    if len(spreads) < reservoir_size:
                        spreads.append(spread)
                    else:
                        index = rng.randrange(sample_count)
                        if index < reservoir_size:
                            spreads[index] = spread
                except (ValueError, TypeError) as exc:
                    raise InvalidData(f"spread evidence CSV dong {n} khong hop le") from exc
    except (OSError, csv.Error) as exc:
        raise InvalidData(f"khong doc duoc spread evidence CSV: {exc}") from exc
    median = statistics.median(spreads) if spreads else None
    if not sample_count:
        status = "no quote samples in audit window"
    elif median is not None and median <= 0:
        status = "median spread evidence is zero"
    else:
        status = "structurally valid quote samples"
    method = ("exact median" if sample_count <= reservoir_size else
              f"Algorithm-R reservoir median (capacity={reservoir_size}; approximate rank only)")
    structural = (f"PASS: {total_rows} structurally valid quote rows; {sample_count} in audit window; "
                  f"{outside_count} outside; {method}")
    return SpreadSamples(median, status, structural, sample_count, first_utc_ms, last_utc_ms)


def load_tick_inventory_summary(path: str, start_ms: int, end_ms: int) -> dict[str, Any]:
    """Read the bounded tick-inventory summary; its count is not an export-completeness proof."""
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            summary = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise InvalidData(f"tick inventory summary khong doc duoc: {exc}") from exc
    if not isinstance(summary, dict) or summary.get("schema_version") != 1:
        raise InvalidData("tick inventory summary schema_version phai la 1")
    window = summary.get("audit_window")
    if not isinstance(window, dict):
        raise InvalidData("tick inventory summary thieu audit_window")
    if window.get("from_utc_ms") != start_ms or window.get("to_utc_ms") != end_ms:
        raise InvalidData("tick inventory summary audit window khong khop parity window")
    count = summary.get("audit_tick_count")
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise InvalidData("tick inventory summary audit_tick_count khong hop le")
    return summary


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
              + ["tolerance_price", "tolerance_source", "tolerance_verification", "tolerance_status",
                 "spread_structural_validation", "spread_provenance", "spread_coverage", "spread_sample_count",
                 "spread_sample_first_utc_ms", "spread_sample_last_utc_ms"])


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
            "evidence": evid, "tolerance_price": tol_txt, "tolerance_source": ana.tolerance_source,
            "tolerance_verification": "PROVISIONAL_UNVERIFIED",
            "tolerance_status": ana.tolerance_status,
            "spread_structural_validation": ana.spread_structural_status,
            "spread_provenance": ana.spread_provenance_status,
            "spread_coverage": ana.spread_coverage_status,
            "spread_sample_count": ana.spread_sample_count,
            "spread_sample_first_utc_ms": ana.spread_sample_first_utc_ms,
            "spread_sample_last_utc_ms": ana.spread_sample_last_utc_ms,
        }
        for lv in LEVELS:
            if p.cls == MATCHED:
                status, d = level_result(lv, p, ana.tolerance)
                if not ana.tolerance_verified and status in ("WITHIN_TOL", "EXCEEDS"):
                    status += "_PROVISIONAL"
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
                     "tolerance_price": tol_txt, "tolerance_source": ana.tolerance_source,
                     "tolerance_verification": "PROVISIONAL_UNVERIFIED",
                     "tolerance_status": ana.tolerance_status,
                     "spread_structural_validation": ana.spread_structural_status,
                     "spread_provenance": ana.spread_provenance_status,
                     "spread_coverage": ana.spread_coverage_status,
                     "spread_sample_count": ana.spread_sample_count,
                     "spread_sample_first_utc_ms": ana.spread_sample_first_utc_ms,
                     "spread_sample_last_utc_ms": ana.spread_sample_last_utc_ms})
    return rows


def write_csv(ana: Analysis, path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore", lineterminator="\n")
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
    tol_qualifier = "PROVISIONAL / UNVERIFIED"
    tol_text = (f"{ana.tolerance:.6f} (0,5 x median spread {ana.median_spread:.6f}; {tol_qualifier})"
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
    a("Mau so bang 0 hien thi N/A (khong coi la 100%). Nguong 90% la de xuat cua Leader, PO chua phe duyet; khong phai ket luan Gate.")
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
    a("| Chi tieu | Giai doan | So sanh | Trung vi | Lon nhat | Vuot dung sai (provisional neu unverified) | Thieu 1 ben | NA ca hai (bat buoc) | Khong ap dung |")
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
    a(f"- Spread source: {ana.tolerance_source or 'N/A'}.")
    a(f"- Spread structural validation: {ana.spread_structural_status}.")
    a(f"- Spread provenance: {ana.spread_provenance_status}.")
    a(f"- Spread coverage: {ana.spread_coverage_status}.")
    a(f"- Spread samples: {ana.spread_sample_count}; in-window UTC range: "
      f"{ms_to_iso(ana.spread_sample_first_utc_ms) if ana.spread_sample_first_utc_ms is not None else 'N/A'} to "
      f"{ms_to_iso(ana.spread_sample_last_utc_ms) if ana.spread_sample_last_utc_ms is not None else 'N/A'}.")
    a(f"- Spread verification: {ana.tolerance_status}; formal tolerance remains UNVERIFIED and diagnostic tolerance is provisional.")
    if ana.tolerance is not None and not ana.tolerance_verified:
        a(f"- Diagnostic tolerance: {ana.tolerance:.6f}; source is provisional and cannot accept SL/TP parity.")
    a("- Pine v3.1 (neu co) khong co CONFIG_ID: ket qua la UNVERIFIED, khong duoc thay bang --config-id.")
    a("- Ket qua nay chi la so dem va chenh lech. Unit test PASS khong dong nghia du lieu thuc da duoc kiem chung.")
    a("- POSITION.TP1/runnerTP cuoi cua Pine khong co truong tuong duong trong EA 1.1; chua doi chieu.")
    a("")
    a("## 9. Ke hoach dieu tra")
    a("")
    a("Moi mismatch can bang chung rieng (vi du OHLC cua nen tu hai nguon, log ATR, log pivot). "
      "Ghi vao file `--evidence` voi cac cot: signal_close_utc_ms, dir, cause, status, evidence.")
    a("")
    a("## 10. Bang tong hop evidence cho Gate review")
    a("")
    a("**Gate 0: NOT CLAIMED.** Bao cao nay khong tu dong ket luan Gate PASS; nguong Jaccard 90% chua duoc PO phe duyet.")
    a("")
    a("| Evidence | Trang thai / gia tri |")
    a("|---|---|")
    a(f"| Precision | {fmt_ratio(ratio(m, ea_n))} |")
    a(f"| Recall | {fmt_ratio(ratio(m, tv_n))} |")
    a(f"| Jaccard | {fmt_ratio(jac)} |")
    a(f"| Matched / TV-only / EA-only | {m} / {c[TV_ONLY]} / {c[EA_ONLY]} |")
    price_summary = "; ".join(
        f"{lv.name}: median={_fmt(ana.levels[lv.name]['median'])}, max={_fmt(ana.levels[lv.name]['max'])}"
        for lv in LEVELS)
    a(f"| Absolute price differences | {price_summary} (calculated even if tolerance is unverified) |")
    a(f"| Spread structural validation | {ana.spread_structural_status} |")
    a(f"| Spread provenance | {ana.spread_provenance_status} |")
    a(f"| Spread coverage | {ana.spread_coverage_status}; samples={ana.spread_sample_count}; "
      f"first/last UTC ms={ana.spread_sample_first_utc_ms}/{ana.spread_sample_last_utc_ms} |")
    a(f"| Spread verification | UNVERIFIED: {ana.tolerance_status}; source={ana.tolerance_source or 'N/A'}; "
      "any tolerance is provisional and cannot establish formal price parity |")
    warmup = next((r for r in ana.checks if r.name == "META warmup/start-state evidence"), None)
    a(f"| Warmup | {warmup.status + ': ' + warmup.detail if warmup else 'UNVERIFIED: no EA warmup evidence'} |")
    pine_state = next((r for r in ana.checks if r.name == "Pine start state tai auditFrom"), None)
    a(f"| State synchronization | UNVERIFIED: Pine state snapshot unavailable; "
      f"{pine_state.detail if pine_state else 'no Pine state evidence'} |")
    export_checks = [r for r in ana.checks if r.name in ("Pine export completeness", "SUMMARY run_complete")]
    export_text = "; ".join(f"{r.scope} {r.status}: {r.detail}" for r in export_checks) or "UNVERIFIED: no completeness evidence"
    a(f"| Export completeness | {export_text} |")
    if ana.tick_inventory is None:
        tick_text = "UNVERIFIED: tick inventory summary not supplied"
    else:
        tick_text = (f"audit ticks={ana.tick_inventory['audit_tick_count']}; inventory only, "
                     "does not prove export completeness or market-session coverage")
    a(f"| Tick coverage | {tick_text} |")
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
    p.add_argument("--config-id", required=True, help="V31-A-20261127, V31-B-20261130, V31-C-20261202 hoac CUSTOM")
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
    p.add_argument("--spread-evidence-csv", help="explicit independent quotes CSV: timestamp_utc_ms,bid,ask")
    p.add_argument("--spread-evidence-source", help="declared source for --spread-evidence-csv; never inferred from filename")
    p.add_argument("--spread-evidence-independent", action="store_true",
                   help="PO/operator attests the samples are independent of the EA BAR spread estimate")
    p.add_argument("--ea-h4-reference", help="CSV H4 MT5 theo UTC, cot bar_open_utc_ms,bar_close_utc_ms (preset C)")
    p.add_argument("--tick-inventory-json", help="tick inventory summary JSON with the exact parity audit window")
    p.add_argument("--out-dir", default="reports", help="thu muc ket qua (mac dinh: reports)")
    p.add_argument("--synthetic", action="store_true", help="danh dau bao cao la du lieu SYNTHETIC")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        ana = analyse(
            config_id=args.config_id, pine_path=args.pine_log,
            ea_paths=discover_ea_files(args.ea_dir, args.ea_file, config_id=args.config_id), ea_run=args.ea_run_id,
            start=args.start, end=args.end, evidence_path=args.evidence,
            tv_trades_path=args.tv_trades, tv_offset=args.tv_trades_utc_offset, synthetic=args.synthetic,
            spread_evidence_path=args.spread_evidence_csv, spread_evidence_source=args.spread_evidence_source,
            spread_evidence_independent=args.spread_evidence_independent,
            tick_inventory_path=args.tick_inventory_json, ea_h4_reference_path=args.ea_h4_reference,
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
