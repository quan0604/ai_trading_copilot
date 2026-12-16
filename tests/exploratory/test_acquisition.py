from __future__ import annotations

import json
import zipfile
from pathlib import Path
from unittest.mock import patch

import pytest

from src.exploratory.histdata.acquisition import (
    ACQUISITION_MONTHS,
    PILOT_MONTH,
    acquire_batch,
    acquire_month,
    exclusive_storage_lock,
    extract_histdata_form_data,
    run_preflight,
)
from src.exploratory.histdata.adapter import HistDataError, build_manifest, write_manifest


def _make_sample_zip(path: Path, month: str = "2024-08") -> bytes:
    ym = month.replace("-", "")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"DAT_ASCII_XAUUSD_T_{ym}.csv", f"{ym}01 000000100,2442.585,2443.042,0\n".encode("ascii"))
        zf.writestr("status.txt", b"ok\n")
    return path.read_bytes()


def test_acquisition_constants_and_preflight(tmp_path: Path) -> None:
    assert PILOT_MONTH == "2024-08"
    assert len(ACQUISITION_MONTHS) == 30
    assert ACQUISITION_MONTHS[0] == "2023-07"
    assert ACQUISITION_MONTHS[-1] == "2025-12"

    with pytest.raises(HistDataError):
        run_preflight(Path("."), min_free_bytes=1024)

    pf = run_preflight(tmp_path, min_free_bytes=1024)
    assert pf.hardlink_supported is True
    assert pf.temp_writable is True
    assert pf.free_bytes >= 1024


def test_exclusive_storage_lock_blocks_concurrent_writer(tmp_path: Path) -> None:
    with exclusive_storage_lock(tmp_path):
        with pytest.raises(HistDataError, match="lock"):
            with exclusive_storage_lock(tmp_path):
                pass


def test_extract_histdata_form_data() -> None:
    html = """
    <form id="file_down" action="/get.php" method="POST">
      <input type="hidden" name="tk" id="tk" value="abc123token" />
      <input type="hidden" name="date" value="2024" />
      <input type="hidden" name="datemonth" value="202408" />
      <input type="hidden" name="platform" value="ASCII" />
      <input type="hidden" name="timeframe" value="T" />
      <input type="hidden" name="fxpair" value="XAUUSD" />
    </form>
    """
    form = extract_histdata_form_data(html, "2024-08")
    assert form["tk"] == "abc123token"
    assert form["datemonth"] == "202408"
    assert form["fxpair"] == "XAUUSD"

    with pytest.raises(HistDataError, match="token"):
        extract_histdata_form_data("<form></form>", "2024-08")


def test_controlled_single_retry_then_blocked_evidence(tmp_path: Path) -> None:
    calls = 0

    def flaky(*args, **kwargs):
        nonlocal calls
        calls += 1
        raise HistDataError("transient HTTP failure")

    with patch("src.exploratory.histdata.acquisition._fetch_month_page_and_download", side_effect=flaky):
        res = acquire_month("2024-08", tmp_path, authority_refs=("R1-DO-045",), max_retries=1)

    assert calls == 2
    assert res.status == "BLOCKED_EVIDENCE"
    assert res.attempts == 2


def test_acquire_month_resume_verification_and_tamper_rejection(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    manifest_dir = tmp_path / "manifests"
    raw_dir.mkdir()
    manifest_dir.mkdir()
    zip_path = raw_dir / "HISTDATA_COM_ASCII_XAUUSD_T202408.zip"
    _make_sample_zip(zip_path, "2024-08")
    import hashlib

    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    from src.exploratory.histdata.adapter import parse_archive

    _, meta = parse_archive(zip_path, expected_source_month="2024-08")
    dl = {
        "source_url": "https://www.histdata.com/get.php",
        "final_url": "https://www.histdata.com/get.php",
        "redirect_urls": ("https://www.histdata.com/get.php",),
        "authority_refs": ("R1-DO-045",),
        "http_status": 200,
        "content_type": "application/zip",
        **meta,
        "archive_sha256": digest,
    }
    manifest = build_manifest(zip_path, dl, "2026-12-16T01:00:00Z", expected_source_month="2024-08")
    write_manifest(manifest, manifest_dir / "2024-08.manifest.json", external_storage_root=tmp_path)

    res = acquire_month("2024-08", tmp_path, authority_refs=("R1-DO-045",))
    assert res.status == "RESUMED"
    assert res.archive_sha256 == digest

    # Tamper manifest on disk -> resume must fail closed as BLOCKED_EVIDENCE / tamper error
    m_path = manifest_dir / "2024-08.manifest.json"
    data = json.loads(m_path.read_text(encoding="utf-8"))
    data["archive_sha256"] = "0" * 64
    m_path.write_text(json.dumps(data), encoding="utf-8")
    bad = acquire_month("2024-08", tmp_path, authority_refs=("R1-DO-045",))
    assert bad.status == "BLOCKED_EVIDENCE"


def test_acquire_batch_stops_expansion_if_pilot_fails(tmp_path: Path) -> None:
    def fail_pilot(month, *args, **kwargs):
        raise HistDataError("blocked")

    with patch("src.exploratory.histdata.acquisition._fetch_month_page_and_download", side_effect=fail_pilot):
        report = acquire_batch(ACQUISITION_MONTHS[:3], tmp_path, authority_refs=("R1-DO-045",), pilot_first=True)
    assert report.overall_status == "BLOCKED_EVIDENCE"
    assert [r.source_month for r in report.results] == ["2024-08"]
