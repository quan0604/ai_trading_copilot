"""Bounded HistData acquisition, QA-03 preflight, single-writer lock, and immutable manifests."""
from __future__ import annotations

import contextlib
import hashlib
import html as html_lib
import json
import os
import re
import shutil
import tempfile
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from .adapter import (
    PARSER_VERSION,
    SCHEMA_VERSION,
    ArchiveManifest,
    HistDataError,
    _check_path,
    _open_histdata,
    _storage_target,
    build_manifest,
    download_archive,
    parse_archive,
    validate_resume,
    write_manifest,
)

PILOT_MONTH = "2024-08"
ACQUISITION_MONTHS: tuple[str, ...] = tuple(
    f"{year:04d}-{month:02d}"
    for year, month in (
        [(2023, m) for m in range(7, 13)]
        + [(2024, m) for m in range(1, 13)]
        + [(2025, m) for m in range(1, 13)]
    )
)
DEFAULT_MIN_FREE_BYTES = 4 * 1024 * 1024 * 1024  # 4 GiB

_ACTIVE_LOCKS: set[Path] = set()


@dataclass(frozen=True)
class AcquisitionPreflight:
    external_storage_root: str
    free_bytes: int
    min_free_bytes: int
    temp_root: str
    temp_writable: bool
    hardlink_supported: bool
    qa03_single_writer_policy: str = "EXCLUSIVE_FILE_LOCK_REQUIRED"


@dataclass(frozen=True)
class MonthAcquisitionResult:
    source_month: str
    status: str  # ACQUIRED | RESUMED | BLOCKED_EVIDENCE
    attempts: int
    zip_path: str | None
    manifest_path: str | None
    archive_sha256: str | None
    row_count: int | None
    error: str | None = None


@dataclass(frozen=True)
class AcquisitionBatchReport:
    overall_status: str  # COMPLETE | DATA_PARTIAL | BLOCKED_EVIDENCE
    pilot_month: str
    requested_months: tuple[str, ...]
    acquired_count: int
    resumed_count: int
    blocked_count: int
    preflight: AcquisitionPreflight
    results: tuple[MonthAcquisitionResult, ...]


def _validate_month(month: str) -> tuple[int, int]:
    if not isinstance(month, str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month):
        raise HistDataError(f"invalid source_month: {month!r}")
    y, m = month.split("-")
    return int(y), int(m)


@contextlib.contextmanager
def exclusive_storage_lock(external_storage_root: str | Path) -> Iterator[Path]:
    """Acquire an exclusive OS single-writer lock inside external_storage_root."""
    root = Path(external_storage_root)
    _check_path(root)
    if not root.is_dir():
        raise HistDataError("external storage root must exist")
    resolved = root.resolve(strict=True)
    _storage_target(resolved / "raw" / ".lock-check.zip", resolved, ".zip")
    lock_file = resolved / ".histdata_writer.lock"
    _check_path(lock_file)
    if lock_file in _ACTIVE_LOCKS:
        raise HistDataError("exclusive storage writer lock already held in process")

    fd = os.open(lock_file, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        os.lseek(fd, 0, os.SEEK_SET)
        if os.fstat(fd).st_size == 0:
            os.write(fd, b"0")
            os.lseek(fd, 0, os.SEEK_SET)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise HistDataError("exclusive storage writer lock unavailable") from exc
        _ACTIVE_LOCKS.add(lock_file)
        try:
            yield resolved
        finally:
            _ACTIVE_LOCKS.discard(lock_file)
            os.lseek(fd, 0, os.SEEK_SET)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def run_preflight(
    external_storage_root: str | Path,
    *,
    min_free_bytes: int = DEFAULT_MIN_FREE_BYTES,
) -> AcquisitionPreflight:
    """Verify external root containment, disk space, temp storage, and hard-link support (QA-03)."""
    root = Path(external_storage_root)
    resolved_root, _ = _storage_target(root / "raw" / "probe.zip", root, ".zip")
    free_bytes = shutil.disk_usage(resolved_root).free
    if free_bytes < min_free_bytes:
        raise HistDataError(f"insufficient disk space: {free_bytes} < {min_free_bytes}")

    temp_root = Path(tempfile.gettempdir()).resolve()
    fd_tmp, tmp_path = tempfile.mkstemp(prefix=".histdata-tmp-check-", dir=temp_root)
    try:
        os.write(fd_tmp, b"ok")
    finally:
        os.close(fd_tmp)
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

    probe_a = probe_b = None
    hardlink_ok = False
    try:
        fd_a, probe_a = tempfile.mkstemp(prefix=".histdata-hl-a-", dir=resolved_root)
        os.write(fd_a, b"hl")
        os.close(fd_a)
        probe_b = f"{probe_a}.link"
        os.link(probe_a, probe_b)
        hardlink_ok = os.path.exists(probe_b)
    except OSError as exc:
        raise HistDataError("filesystem does not support hard-links in external storage") from exc
    finally:
        for p in (probe_b, probe_a):
            if p and os.path.exists(p):
                os.unlink(p)

    return AcquisitionPreflight(
        external_storage_root=str(resolved_root),
        free_bytes=free_bytes,
        min_free_bytes=min_free_bytes,
        temp_root=str(temp_root),
        temp_writable=True,
        hardlink_supported=hardlink_ok,
    )


def extract_histdata_form_data(html: str, month: str) -> dict[str, str]:
    """Parse free-download POST form parameters from a HistData month page."""
    year, month_num = _validate_month(month)
    expected_ym = f"{year:04d}{month_num:02d}"
    inputs: dict[str, str] = {}
    for tag in re.finditer(r"<input\b[^>]*>", html, flags=re.IGNORECASE):
        attrs = dict(
            (m.group(1).lower(), html_lib.unescape(m.group(2)))
            for m in re.finditer(r'([a-zA-Z0-9_-]+)\s*=\s*"([^"]*)"', tag.group(0))
        )
        name = attrs.get("name") or attrs.get("id")
        if name and "value" in attrs:
            inputs[name] = attrs["value"]
    token = inputs.get("tk", "").strip()
    if not token:
        raise HistDataError("missing form token in HistData page")
    return {
        "tk": token,
        "date": inputs.get("date") or f"{year:04d}",
        "datemonth": inputs.get("datemonth") or expected_ym,
        "platform": inputs.get("platform") or "ASCII",
        "timeframe": inputs.get("timeframe") or "T",
        "fxpair": inputs.get("fxpair") or "XAUUSD",
    }


def _fetch_month_page_and_download(
    month: str,
    zip_dest: Path,
    external_storage_root: Path,
    authority_refs: tuple[str, ...],
    timeout: float = 60.0,
) -> dict:
    year, month_num = _validate_month(month)
    page_url = f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/tick-data-quotes/xauusd/{year:04d}/{month_num}"
    req = urllib.request.Request(page_url, headers={"User-Agent": "EXP-020 research adapter"})
    response, _ = _open_histdata(req, timeout)
    with response as resp:
        if resp.status != 200:
            raise HistDataError(f"HistData page HTTP {resp.status}")
        page_html = resp.read(2 * 1024 * 1024).decode("utf-8", errors="replace")
    form_data = extract_histdata_form_data(page_html, month)
    return download_archive(
        "https://www.histdata.com/get.php",
        zip_dest,
        external_storage_root=external_storage_root,
        expected_source_month=month,
        authority_refs=authority_refs,
        timeout=timeout,
        form_data=form_data,
    )


def _month_paths(root: Path, month: str) -> tuple[Path, Path]:
    ym = month.replace("-", "")
    return (
        root / "raw" / f"HISTDATA_COM_ASCII_XAUUSD_T{ym}.zip",
        root / "manifests" / f"{month}.manifest.json",
    )


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _verify_existing_month(month: str, zip_path: Path, manifest_path: Path) -> MonthAcquisitionResult:
    try:
        previous = json.loads(manifest_path.read_text(encoding="utf-8"))
        ticks, meta = parse_archive(zip_path, expected_source_month=month)
        count = 0
        first = last = None
        for tick in ticks:
            count += 1
            if first is None:
                first = tick.source_timestamp_text
            last = tick.source_timestamp_text
        current = {
            **previous,
            "parser_version": PARSER_VERSION,
            "schema_version": SCHEMA_VERSION,
            "source_month": meta["source_month"],
            "byte_count": meta["byte_count"],
            "archive_sha256": meta["archive_sha256"],
            "csv_member": meta["csv_member"],
            "csv_sha256": meta["csv_sha256"],
            "csv_uncompressed_bytes": meta["csv_uncompressed_bytes"],
            "status_member": meta["status_member"],
            "status_sha256": meta["status_sha256"],
            "status_uncompressed_bytes": meta["status_uncompressed_bytes"],
            "row_count": count,
            "first_raw_timestamp": first,
            "last_raw_timestamp": last,
            "invalid_rows": 0,
            "duplicate_rows": 0,
            "out_of_order_rows": 0,
        }
        validate_resume(previous, current)
        return MonthAcquisitionResult(
            source_month=month,
            status="RESUMED",
            attempts=0,
            zip_path=str(zip_path),
            manifest_path=str(manifest_path),
            archive_sha256=meta["archive_sha256"],
            row_count=count,
        )
    except Exception as exc:
        return MonthAcquisitionResult(
            source_month=month,
            status="BLOCKED_EVIDENCE",
            attempts=0,
            zip_path=str(zip_path),
            manifest_path=str(manifest_path),
            archive_sha256=None,
            row_count=None,
            error=f"resume verification failed: {exc}",
        )


def _acquire_month_unlocked(
    month: str,
    root: Path,
    *,
    authority_refs: tuple[str, ...],
    max_retries: int,
    timeout: float,
) -> MonthAcquisitionResult:
    _validate_month(month)
    zip_path, manifest_path = _month_paths(root, month)
    if zip_path.exists() and manifest_path.exists():
        return _verify_existing_month(month, zip_path, manifest_path)
    if zip_path.exists() != manifest_path.exists():
        return MonthAcquisitionResult(
            source_month=month,
            status="BLOCKED_EVIDENCE",
            attempts=0,
            zip_path=str(zip_path) if zip_path.exists() else None,
            manifest_path=str(manifest_path) if manifest_path.exists() else None,
            archive_sha256=None,
            row_count=None,
            error="orphan archive or manifest without matching pair",
        )

    last_error = "unknown error"
    attempts = 0
    for attempt in range(max_retries + 1):
        attempts = attempt + 1
        try:
            dl = _fetch_month_page_and_download(
                month, zip_path, root, tuple(authority_refs), timeout=timeout
            )
            disk_hash = _sha256_file(zip_path)
            if disk_hash != dl["archive_sha256"]:
                raise HistDataError("post-publication SHA-256 mismatch")
            retrieved_utc = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            manifest = build_manifest(zip_path, dl, retrieved_utc, expected_source_month=month)
            write_manifest(manifest, manifest_path, external_storage_root=root)
            return MonthAcquisitionResult(
                source_month=month,
                status="ACQUIRED",
                attempts=attempts,
                zip_path=str(zip_path),
                manifest_path=str(manifest_path),
                archive_sha256=manifest.archive_sha256,
                row_count=manifest.row_count,
            )
        except HistDataError as exc:
            last_error = str(exc)
    return MonthAcquisitionResult(
        source_month=month,
        status="BLOCKED_EVIDENCE",
        attempts=attempts,
        zip_path=None,
        manifest_path=None,
        archive_sha256=None,
        row_count=None,
        error=last_error,
    )


def acquire_month(
    month: str,
    external_storage_root: str | Path,
    *,
    authority_refs: tuple[str, ...] = ("R1-DO-045", "RESEARCH_PROTOCOL:v1.1"),
    max_retries: int = 1,
    timeout: float = 60.0,
) -> MonthAcquisitionResult:
    """Acquire or resume a single HistData source month under an exclusive writer lock."""
    with exclusive_storage_lock(external_storage_root) as root:
        return _acquire_month_unlocked(
            month, root, authority_refs=authority_refs, max_retries=max_retries, timeout=timeout
        )


def _write_batch_report(external_root: Path, report: AcquisitionBatchReport) -> None:
    inv_path = external_root / "manifests" / "acquisition_batch_report.json"
    _, safe_inv = _storage_target(inv_path, external_root, ".json")
    safe_inv.parent.mkdir(parents=True, exist_ok=True)
    safe_inv.write_text(json.dumps(asdict(report), indent=2, sort_keys=True) + "\n", encoding="utf-8")


def acquire_batch(
    months: tuple[str, ...] | list[str],
    external_storage_root: str | Path,
    *,
    authority_refs: tuple[str, ...] = ("R1-DO-045", "RESEARCH_PROTOCOL:v1.1"),
    max_retries: int = 1,
    timeout: float = 60.0,
    min_free_bytes: int = DEFAULT_MIN_FREE_BYTES,
    pilot_first: bool = True,
) -> AcquisitionBatchReport:
    """Run preflight, pilot 2024-08 check, and bounded acquisition across target source months."""
    ordered = tuple(months)
    preflight = run_preflight(external_storage_root, min_free_bytes=min_free_bytes)
    results: list[MonthAcquisitionResult] = []
    with exclusive_storage_lock(external_storage_root) as root:
        if pilot_first:
            pilot_res = _acquire_month_unlocked(
                PILOT_MONTH, root, authority_refs=authority_refs, max_retries=max_retries, timeout=timeout
            )
            results.append(pilot_res)
            if pilot_res.status == "BLOCKED_EVIDENCE":
                report = AcquisitionBatchReport(
                    overall_status="BLOCKED_EVIDENCE",
                    pilot_month=PILOT_MONTH,
                    requested_months=ordered,
                    acquired_count=0,
                    resumed_count=0,
                    blocked_count=1,
                    preflight=preflight,
                    results=tuple(results),
                )
                _write_batch_report(root, report)
                return report
        for month in ordered:
            if pilot_first and month == PILOT_MONTH:
                continue
            results.append(
                _acquire_month_unlocked(
                    month, root, authority_refs=authority_refs, max_retries=max_retries, timeout=timeout
                )
            )
    acquired = sum(1 for r in results if r.status == "ACQUIRED")
    resumed = sum(1 for r in results if r.status == "RESUMED")
    blocked = sum(1 for r in results if r.status == "BLOCKED_EVIDENCE")
    if blocked == 0:
        overall = "COMPLETE"
    elif acquired + resumed > 0:
        overall = "DATA_PARTIAL"
    else:
        overall = "BLOCKED_EVIDENCE"
    report = AcquisitionBatchReport(
        overall_status=overall,
        pilot_month=PILOT_MONTH,
        requested_months=ordered,
        acquired_count=acquired,
        resumed_count=resumed,
        blocked_count=blocked,
        preflight=preflight,
        results=tuple(results),
    )
    _write_batch_report(Path(preflight.external_storage_root), report)
    return report
