"""Independent R7 adversarial review using synthetic files only."""
from __future__ import annotations

import datetime as dt
import json
import logging
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from test_r1_data_r6_independent_qa import independent_data, mutate_partition, digest, write_json  # noqa: F401
import r1_data_validator as val
import r1_mt5_data_export as exp


@pytest.mark.xfail(strict=True, reason="R7-QA-F01: early-close exemption skips preclose coverage")
def test_verified_early_close_still_requires_preclose_windows(independent_data):
    data, kwargs = independent_data
    day = "2025-01-02"
    session_file = data / "session.json"
    manifest_file = data / "ticks" / "manifest.json"
    old_session, old_manifest = session_file.read_bytes(), manifest_file.read_bytes()
    try:
        session = {**kwargs["session_authority"], "early_close_days": [day], "early_close_times": {day: "19:00"}}
        session["sha256"] = write_json(session_file, {"verified_holidays": [], "early_close_days": [day], "early_close_times": {day: "19:00"}})
        manifest = json.loads(old_manifest)
        manifest["metadata"]["authority_refs"]["session_sha256"] = session["sha256"]
        write_json(manifest_file, manifest)

        def omit_h2_and_exit(rows):
            return [r for r in rows if not (12 <= int(r["utc_iso"][11:13]) < 17 or int(r["utc_iso"][11:13]) >= 19)]

        with mutate_partition(data, day, omit_h2_and_exit):
            result = val.validate_dataset(data, "ticks", **{**kwargs, "session_authority": session}, validation_mode="synthetic")
    finally:
        session_file.write_bytes(old_session)
        manifest_file.write_bytes(old_manifest)
    assert result.verdict == "DATA_PARTIAL", (result.verdict, result.coverage_errors[:3])


@pytest.mark.xfail(strict=True, reason="R7-QA-F02: historical evidence may omit period and identity")
def test_historical_cost_evidence_requires_period_and_identity(independent_data, tmp_path):
    _, kwargs = independent_data
    cost = dict(kwargs["cost_authority"])
    evidence = {k: cost[k] for k in ("commission_usd", "fee_usd", "swap_long", "swap_short")}
    cost["sha256"] = write_json(tmp_path / "cost.json", evidence)
    ok, _, errors = val._verify_cost_authority(cost, "ticks", base_dir=tmp_path)
    assert not ok, errors


@pytest.mark.xfail(strict=True, reason="R7-QA-F02: contract evidence may omit specification fields")
def test_contract_evidence_requires_all_spec_fields(independent_data, tmp_path):
    _, kwargs = independent_data
    spec = dict(kwargs["symbol_spec_authority"])
    spec["sha256"] = write_json(tmp_path / "spec.json", {"symbol": exp.EXPECTED_SYMBOL, "period": "2025"})
    ok, errors = val._verify_symbol_spec_authority(spec, base_dir=tmp_path)
    assert not ok, errors


@pytest.mark.xfail(strict=True, reason="R7-QA-F03: missing fetch accounting accepted")
def test_missing_fetch_accounting_rejected(independent_data):
    data, kwargs = independent_data
    result = val.validate_dataset(data, "ticks", **kwargs, validation_mode="synthetic")
    # The independent fixture deliberately omits fetch and filter counts.
    assert result.verdict == "DATA_PARTIAL", result.verdict


@pytest.mark.xfail(strict=True, reason="R7-QA-F03: negative and unknown filter reasons accepted")
def test_invalid_filter_reasons_rejected(independent_data):
    data, kwargs = independent_data
    path = data / "ticks" / "manifest.json"
    old = path.read_bytes()
    try:
        manifest = json.loads(old)
        rec = manifest["partitions"]["2025-01-02"]
        rec.update(fetched_count=rec["row_count"] + 1, filtered_out_count=1,
                   filter_reasons={"invented_reason": 2, "out_of_bounds": -1})
        write_json(path, manifest)
        result = val.validate_dataset(data, "ticks", **kwargs, validation_mode="synthetic")
    finally:
        path.write_bytes(old)
    assert result.verdict == "DATA_PARTIAL", result.verdict


def make_m1_cost(kwargs, tmp_path):
    data = tmp_path / "data"
    root = tmp_path / "producer-root"
    data.mkdir()
    root.mkdir()
    cost = dict(kwargs["cost_authority"])
    values = {k: cost[k] for k in ("commission_usd", "fee_usd", "swap_long", "swap_short")}
    cost["sha256"] = write_json(data / "cost.json", {**values, "period": "2025", "symbol": exp.EXPECTED_SYMBOL,
                                                    "effective_from_utc": "2025-01-01T00:00:00Z", "effective_to_utc": "2026-01-01T00:00:00Z"})
    decision = {"decision_id": "QA-FAKE", "authorized_by": "DECISION_OWNER", "status": "APPROVED",
                "symbol": exp.EXPECTED_SYMBOL, "dataset_id": exp.DATASET_ID, "m1_fallback_authorized": True}
    samples = {str(h): 30 for h in (*range(22), 23)}
    spread = {"symbol": exp.EXPECTED_SYMBOL, "unit": "points", "period": "2026", "hourly_spread_samples": samples}
    cost.update(m1_fallback_authorized=True, m1_authorization_ref="QA-FAKE", do_decision_path="decision.json",
                do_decision_sha256=write_json(root / "decision.json", decision), hourly_spread_samples=samples,
                spread_table_path="spread.json", spread_table_sha256=write_json(data / "spread.json", spread))
    return cost, data, root


@pytest.mark.xfail(strict=True, reason="R7-QA-F04: M1 decision accepts caller-controlled root")
def test_m1_decision_requires_repo_trust_boundary(independent_data, tmp_path):
    _, kwargs = independent_data
    cost, data, root = make_m1_cost(kwargs, tmp_path)
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    assert not (ok and spread_ok), errors


@pytest.mark.xfail(strict=True, reason="R7-QA-F05: arbitrary spread period accepted")
def test_spread_requires_2026_source_and_actual_samples(independent_data, tmp_path, monkeypatch):
    _, kwargs = independent_data
    cost, data, root = make_m1_cost(kwargs, tmp_path)
    # Isolate spread validation from the separate trust-root finding.
    monkeypatch.setattr(val, "REPO_TRUSTED_AUTHORITY_ROOT", root)
    spread = {"symbol": exp.EXPECTED_SYMBOL, "unit": "points", "period": "2024", "hourly_spread_samples": cost["hourly_spread_samples"]}
    cost["spread_table_sha256"] = write_json(data / "spread.json", spread)
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    assert not (ok and spread_ok), errors
    assert any("spread" in error.lower() for error in errors), errors


@pytest.mark.xfail(strict=True, reason="R7-QA-F05: spread counts alone are accepted")
def test_spread_counts_without_measurements_are_not_provenance(independent_data, tmp_path, monkeypatch):
    _, kwargs = independent_data
    cost, data, root = make_m1_cost(kwargs, tmp_path)
    monkeypatch.setattr(val, "REPO_TRUSTED_AUTHORITY_ROOT", root)
    # A year label and counts alone contain no spread values or underlying quote evidence.
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    assert not (ok and spread_ok), errors
    assert any("spread" in error.lower() for error in errors), errors


@pytest.mark.xfail(strict=True, reason="R7-QA-F06: exporter accepts unverified holiday and returns success")
def test_export_cli_rejects_unverified_holiday_before_writing(tmp_path, monkeypatch):
    class Fake:
        def initialize(self):
            return True

        def shutdown(self):
            pass

        def last_error(self):
            return (1, "OK")

        def copy_ticks_range(self, *args):
            return []

    auth = tmp_path / "session.json"
    write_json(auth, {"verified_holidays": ["2025-01-02"], "sha256": "a" * 64, "evidence_path": "missing.json"})
    out = tmp_path / "export"
    monkeypatch.setattr(exp, "verify_demo_environment", lambda *a, **k: {"symbol": exp.EXPECTED_SYMBOL})
    monkeypatch.setattr(logging, "basicConfig", lambda **k: [h.close() for h in k.get("handlers", [])])
    with patch.dict(sys.modules, {"MetaTrader5": Fake()}):
        code = exp.main(["--out-dir", str(out), "--start-utc", "2025-01-02T00:00:00Z", "--end-utc", "2025-01-03T00:00:00Z", "--session-authority-json", str(auth)])
    assert code != 0, json.loads((out / "ticks" / "manifest.json").read_text(encoding="utf-8"))
