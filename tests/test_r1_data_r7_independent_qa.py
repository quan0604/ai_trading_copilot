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


def test_verified_early_close_still_requires_preclose_windows(independent_data, monkeypatch):
    data, kwargs = independent_data
    day = "2025-01-02"
    session_file = data / "session.json"
    manifest_file = data / "ticks" / "manifest.json"
    old_session, old_manifest = session_file.read_bytes(), manifest_file.read_bytes()
    try:
        session = {**kwargs["session_authority"], "early_close_days": [day], "early_close_times": {day: "19:00"}}
        session["sha256"] = write_json(session_file, {"source": session["source"], "symbol": exp.EXPECTED_SYMBOL,
            "server": exp.EXPECTED_SERVER, "verified_holidays": [], "early_close_days": [day], "early_close_times": {day: "19:00"}})
        monkeypatch.setattr(val, "REPO_APPROVED_SESSION_SHA256S", frozenset({session["sha256"]}))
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
    assert any("H2" in e and day in e for e in result.coverage_errors), result.coverage_errors[:5]


def test_historical_cost_evidence_requires_period_and_identity(independent_data, tmp_path):
    _, kwargs = independent_data
    cost = dict(kwargs["cost_authority"])
    evidence = {k: cost[k] for k in ("commission_usd", "fee_usd", "swap_long", "swap_short")}
    cost["sha256"] = write_json(tmp_path / "cost.json", evidence)
    ok, _, errors = val._verify_cost_authority(cost, "ticks", base_dir=tmp_path)
    assert not ok, errors
    assert any("evidence" in e and ("period" in e or "symbol" in e) for e in errors), errors


def test_contract_evidence_requires_all_spec_fields(independent_data, tmp_path):
    _, kwargs = independent_data
    spec = dict(kwargs["symbol_spec_authority"])
    spec["sha256"] = write_json(tmp_path / "spec.json", {"symbol": exp.EXPECTED_SYMBOL, "period": "2025"})
    ok, errors = val._verify_symbol_spec_authority(spec, base_dir=tmp_path)
    assert not ok, errors
    assert any("evidence" in e and ("currency" in e or "digits" in e) for e in errors), errors


def test_missing_fetch_accounting_rejected(independent_data):
    data, kwargs = independent_data
    path = data / "ticks" / "manifest.json"
    old = path.read_bytes()
    try:
        manifest = json.loads(old)
        rec = manifest["partitions"]["2025-01-02"]
        for key in ("fetched_count", "filtered_out_count", "filter_reasons"):
            rec.pop(key)
        write_json(path, manifest)
        result = val.validate_dataset(data, "ticks", **kwargs, validation_mode="synthetic")
    finally:
        path.write_bytes(old)
    assert result.verdict == "DATA_PARTIAL", result.verdict
    assert any("2025-01-02" in e and "accounting" in e for e in result.manifest_errors), result.manifest_errors[:5]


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
    assert any("filter_reasons" in e for e in result.manifest_errors), result.manifest_errors[:5]


def make_m1_cost(kwargs, tmp_path):
    data = tmp_path / "data"
    root = tmp_path / "producer-root"
    data.mkdir()
    root.mkdir()
    cost = dict(kwargs["cost_authority"])
    values = {k: cost[k] for k in ("commission_usd", "fee_usd", "swap_long", "swap_short")}
    cost["sha256"] = write_json(data / "cost.json", {**values, "period": "2025", "symbol": exp.EXPECTED_SYMBOL,
                                                    "effective_from_utc": "2025-01-01T00:00:00Z", "effective_to_utc": "2026-01-01T00:00:00Z", "currency": exp.EXPECTED_CURRENCY, "server": exp.EXPECTED_SERVER, "source": cost["source"]})
    decision = {"decision_id": "QA-FAKE", "authorized_by": "DECISION_OWNER", "status": "APPROVED",
                "symbol": exp.EXPECTED_SYMBOL, "dataset_id": exp.DATASET_ID, "m1_fallback_authorized": True}
    samples = {str(h): 30 for h in (*range(22), 23)}
    samples = {str(h): 30 for h in (*range(22), 23)}
    spread = {"symbol": exp.EXPECTED_SYMBOL, "server": exp.EXPECTED_SERVER,
              "source": "SYNTHETIC_QA", "unit": "USD", "period": "2026-01..2026-10",
              "hourly_spread_samples": samples, "hourly_spread_medians": {h: 0.25 for h in samples},
              "measurements": [
                  {"quote_id": f"{month}-{hour}-{n}", "utc": f"2026-{month:02d}-02T{int(hour):02d}:{n:02d}:00Z",
                   "bid": 2000.0, "ask": 2000.25}
                  for month in range(1, 11) for hour in samples for n in range(3)
              ]}
    cost.update(m1_fallback_authorized=True, m1_authorization_ref="QA-FAKE", do_decision_path="decision.json",
                do_decision_sha256=write_json(root / "decision.json", decision), hourly_spread_samples=samples,
                spread_table_path="spread.json", spread_table_sha256=write_json(data / "spread.json", spread))
    return cost, data, root


def bind_synthetic_spread(table, root, monkeypatch):
    """Build an independently registered synthetic source for positive controls."""
    for i, quote in enumerate(table["measurements"]):
        quote["source_sequence"] = f"seq-{i}"
    source = {"symbol": table["symbol"], "server": table["server"], "source": table["source"],
              "measurements": [{k: q[k] for k in ("source_sequence", "utc", "bid", "ask")}
                               for q in table["measurements"]]}
    sha = write_json(root / "spread-source.json", source)
    table.update(source_evidence_path="spread-source.json", source_evidence_sha256=sha)
    monkeypatch.setattr(val, "REPO_APPROVED_SPREAD_SOURCE_SHA256S", frozenset({sha}))


def approve_m1_spread(cost, data, root, monkeypatch):
    table = json.loads((data / cost["spread_table_path"]).read_text(encoding="utf8"))
    bind_synthetic_spread(table, root, monkeypatch)
    cost["spread_table_sha256"] = write_json(data / cost["spread_table_path"], table)


def test_m1_decision_requires_repo_trust_boundary(independent_data, tmp_path):
    _, kwargs = independent_data
    cost, data, root = make_m1_cost(kwargs, tmp_path)
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    assert not (ok and spread_ok), errors
    assert any("trust boundary" in e for e in errors), errors


def test_spread_requires_2026_source_and_actual_samples(independent_data, tmp_path, monkeypatch):
    _, kwargs = independent_data
    cost, data, root = make_m1_cost(kwargs, tmp_path)
    approve_m1_spread(cost, data, root, monkeypatch)
    # Isolate spread validation from the separate trust-root finding.
    monkeypatch.setattr(val, "REPO_TRUSTED_AUTHORITY_ROOT", root)
    monkeypatch.setattr(val, "REPO_APPROVED_M1_DECISION_SHA256S", frozenset({cost["do_decision_sha256"]}))
    spread = json.loads((data / "spread.json").read_text())
    spread["period"] = "2024"
    cost["spread_table_sha256"] = write_json(data / "spread.json", spread)
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    assert not (ok and spread_ok), errors
    assert any("spread" in error.lower() for error in errors), errors


def test_spread_counts_without_measurements_are_not_provenance(independent_data, tmp_path, monkeypatch):
    _, kwargs = independent_data
    cost, data, root = make_m1_cost(kwargs, tmp_path)
    approve_m1_spread(cost, data, root, monkeypatch)
    monkeypatch.setattr(val, "REPO_TRUSTED_AUTHORITY_ROOT", root)
    monkeypatch.setattr(val, "REPO_APPROVED_M1_DECISION_SHA256S", frozenset({cost["do_decision_sha256"]}))
    # Remove actual measurements from an otherwise valid spread artifact.
    spread = json.loads((data / "spread.json").read_text())
    del spread["measurements"]
    cost["spread_table_sha256"] = write_json(data / "spread.json", spread)
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    assert not (ok and spread_ok), errors
    assert any("spread" in error.lower() for error in errors), errors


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
    assert code != 0
    assert not out.exists(), "Exporter wrote output before authority validation"


def test_synthetic_m1_contract_positive_and_tampered_median(independent_data, tmp_path, monkeypatch):
    _, kwargs = independent_data
    cost, data, root = make_m1_cost(kwargs, tmp_path)
    approve_m1_spread(cost, data, root, monkeypatch)
    monkeypatch.setattr(val, "REPO_TRUSTED_AUTHORITY_ROOT", root)
    monkeypatch.setattr(val, "REPO_APPROVED_M1_DECISION_SHA256S", frozenset({cost["do_decision_sha256"]}))
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    assert ok and spread_ok, errors
    spread = json.loads((data / "spread.json").read_text())
    spread["hourly_spread_medians"]["14"] = 0.5
    cost["spread_table_sha256"] = write_json(data / "spread.json", spread)
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    assert not ok and not spread_ok
    assert any("median mismatch for hour 14" in e for e in errors), errors


def test_export_valid_authority_and_reject_tampered_resume(independent_data, tmp_path, monkeypatch):
    data, kwargs = independent_data
    class Fake:
        def initialize(self):
            return True
        def shutdown(self):
            pass
        def last_error(self):
            return (1, "OK")
        def copy_ticks_range(self, *args):
            return []
    monkeypatch.setattr(exp, "verify_demo_environment", lambda *a, **k: {"symbol": exp.EXPECTED_SYMBOL})
    session = dict(kwargs["session_authority"])
    session["verified_holidays"] = ["2025-01-02"]
    session["evidence_path"] = "qa_session_evidence.json"
    session["sha256"] = write_json(data / session["evidence_path"], {"source": session["source"],
        "symbol": exp.EXPECTED_SYMBOL, "server": exp.EXPECTED_SERVER, "verified_holidays": ["2025-01-02"]})
    monkeypatch.setattr(val, "REPO_APPROVED_SESSION_SHA256S", frozenset({session["sha256"]}))
    paths = {"session": data / "qa_session.json", "calendar": data / "qa_calendar.json",
             "cost": data / "qa_cost.json", "symbol_spec": data / "qa_spec.json",
             "calendar_csv": kwargs["calendar_csv"]}
    for key, obj in (("session", session), ("calendar", kwargs["calendar_authority"]),
                     ("cost", kwargs["cost_authority"]), ("symbol_spec", kwargs["symbol_spec_authority"])):
        write_json(paths[key], obj)
    out = tmp_path / "export"
    start = dt.datetime(2025, 1, 2, tzinfo=dt.timezone.utc)
    options = dict(symbol=exp.EXPECTED_SYMBOL, mode="ticks", start_utc=start,
                   end_utc=start + dt.timedelta(days=1), out_dir=out, authority_paths=paths, min_free_bytes=0)
    manifest = exp.run_export(Fake(), **options)
    assert manifest["partitions"]["2025-01-02"]["status"] == "EMPTY_HOLIDAY"
    manifest_path = out / "ticks" / "manifest.json"
    before = manifest_path.read_bytes()
    (data / session["evidence_path"]).write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="session_authority"):
        exp.run_export(Fake(), **options)
    assert manifest_path.read_bytes() == before


def test_partition_entrypoint_rejects_missing_authority_before_io(tmp_path):
    out = tmp_path / "unverified"
    with pytest.raises(ValueError, match="requires"):
        exp.export_partition(object(), mode="ticks", out_dir=out)
    assert not out.exists()


def test_m1_requires_registered_decision_even_at_repository_root(independent_data, tmp_path, monkeypatch):
    _, kwargs = independent_data
    cost, data, root = make_m1_cost(kwargs, tmp_path)
    approve_m1_spread(cost, data, root, monkeypatch)
    monkeypatch.setattr(val, "REPO_TRUSTED_AUTHORITY_ROOT", root)
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    assert not ok and not spread_ok
    assert any("not registered" in e for e in errors), errors
