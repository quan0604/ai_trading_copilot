"""R8 independent QA. All inputs are synthetic; no MT5 or network access."""
from __future__ import annotations

import csv
import datetime as dt
import json
import shutil
from contextlib import contextmanager

import pytest

from test_r1_data_r6_independent_qa import independent_data, mutate_partition, digest, write_json
from test_r1_data_r7_independent_qa import make_m1_cost
import r1_data_validator as val
import r1_mt5_data_export as exp


@contextmanager
def early_close(data, kwargs, day="2025-01-02", close="19:00"):
    session_file = data / "session.json"
    manifest_file = data / "ticks" / "manifest.json"
    old_session, old_manifest = session_file.read_bytes(), manifest_file.read_bytes()
    try:
        evidence = {"verified_holidays": [], "early_close_days": [day], "early_close_times": {day: close}}
        session = {**kwargs["session_authority"], **evidence}
        session["sha256"] = write_json(session_file, evidence)
        manifest = json.loads(old_manifest)
        manifest["metadata"]["authority_refs"]["session_sha256"] = session["sha256"]
        write_json(manifest_file, manifest)
        yield {**kwargs, "session_authority": session}
    finally:
        session_file.write_bytes(old_session)
        manifest_file.write_bytes(old_manifest)


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="R8-QA-F01: H1 W=4 coverage stops at LO+3h")
def test_h1_four_hour_window_requires_last_hour_m5(independent_data):
    data, kwargs = independent_data
    day = "2025-01-02"  # London opens at 08:00Z, H1 W=4 ends at 12:00Z.
    def thin_last_hour(rows):
        # Preserve every H2 M15 bucket. Remove only the extra H1 W=4 M5 bars.
        return [r for r in rows if r["utc_iso"][11:13] != "11" or int(r["utc_iso"][14:16]) % 15 == 0]
    with mutate_partition(data, day, thin_last_hour):
        result = val.validate_dataset(data, "ticks", **kwargs, validation_mode="synthetic")
    assert result.verdict == "DATA_PARTIAL", (result.verdict, result.coverage_errors[:5])
    assert any(day in e and "H1 execution" in e for e in result.coverage_errors), result.coverage_errors[:5]


def test_early_close_requires_final_minute_and_accepts_valid_quote(independent_data):
    data, kwargs = independent_data
    day = "2025-01-02"
    def truncate(rows):
        return [r for r in rows if r["utc_iso"][11:16] < "19:00"]
    def with_final_quote(rows):
        rows = truncate(rows)
        last = dict(rows[-1])
        instant = dt.datetime(2025, 1, 2, 18, 59, tzinfo=dt.timezone.utc)
        ms = str(int(instant.timestamp()) * 1000)
        last.update(seq_idx=str(int(last["seq_idx"]) + 1), raw_ts_ms=ms, utc_ts_ms=ms,
                    utc_iso="2025-01-02T18:59:00Z")
        return rows + [last]
    with early_close(data, kwargs) as auth:
        with mutate_partition(data, day, with_final_quote):
            good = val.validate_dataset(data, "ticks", **auth, validation_mode="synthetic")
        assert good.verdict == "SYNTHETIC_VALIDATED_TICKS", (good.coverage_errors[:5], good.manifest_errors[:5])
        with mutate_partition(data, day, truncate):
            bad = val.validate_dataset(data, "ticks", **auth, validation_mode="synthetic")
    assert bad.verdict == "DATA_PARTIAL", bad.verdict
    assert any(day in e and "final minute" in e for e in bad.coverage_errors), bad.coverage_errors[:5]


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="R8-QA-F02: repeated timestamp and bid/ask count under different IDs")
def test_spread_duplicate_measurements_with_relabelled_ids(independent_data, tmp_path, monkeypatch):
    _, kwargs = independent_data
    cost, data, root = make_m1_cost(kwargs, tmp_path)
    monkeypatch.setattr(val, "REPO_TRUSTED_AUTHORITY_ROOT", root)
    monkeypatch.setattr(val, "REPO_APPROVED_M1_DECISION_SHA256S", frozenset({cost["do_decision_sha256"]}))
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    if not (ok and spread_ok):
        pytest.fail(f"Positive control failed: {errors}")
    table = json.loads((data / "spread.json").read_text(encoding="utf-8"))
    # The same timestamp and bid/ask are counted three times with different IDs.
    # No independently verifiable source sequence accompanies these relabelled rows.
    for q in table["measurements"]:
        q["utc"] = q["utc"][:14] + "00:00Z"
    cost["spread_table_sha256"] = write_json(data / "spread.json", table)
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    assert not ok and not spread_ok, (ok, spread_ok, errors)
    assert any("duplicate" in e.lower() for e in errors), errors


def export_authorities(data, kwargs, root):
    root.mkdir()
    for key in ("session_authority", "cost_authority", "symbol_spec_authority"):
        obj = kwargs[key]
        shutil.copyfile(data / obj["evidence_path"], root / obj["evidence_path"])
    shutil.copyfile(kwargs["calendar_csv"], root / "calendar.csv")
    paths = {"session": root / "session_auth.json", "cost": root / "cost_auth.json",
             "symbol_spec": root / "spec_auth.json", "calendar": root / "calendar_auth.json",
             "calendar_csv": root / "calendar.csv"}
    for name, key in (("session", "session_authority"), ("cost", "cost_authority"),
                      ("symbol_spec", "symbol_spec_authority"), ("calendar", "calendar_authority")):
        write_json(paths[name], kwargs[key])
    return paths


@pytest.mark.xfail(strict=True, raises=pytest.fail.Exception, reason="R8-QA-F03: exporter misses decision cutoff PIT violation")
def test_exporter_rejects_same_pit_violation_as_validator(independent_data, tmp_path):
    data, kwargs = independent_data
    paths = export_authorities(data, kwargs, tmp_path / "authority")
    holidays, refs = exp._verify_export_authorities(paths, "ticks")
    assert holidays == set() and refs["calendar_sha256"] == digest(paths["calendar_csv"])
    cal_path = paths["calendar_csv"]
    with cal_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fields, rows = reader.fieldnames, list(reader)
    row = next(r for r in rows if r["utc_iso"].startswith("2025-01-02"))
    # Known before release, but after the H2 decision cutoff (13:00Z).
    row["known_at_utc"] = "2025-01-02T13:15:00Z"
    with cal_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    calendar = {**kwargs["calendar_authority"], "calendar_sha256": digest(cal_path)}
    write_json(paths["calendar"], calendar)
    manifest_path = data / "ticks" / "manifest.json"
    original = manifest_path.read_bytes()
    try:
        manifest = json.loads(original)
        manifest["metadata"]["authority_refs"]["calendar_sha256"] = digest(cal_path)
        write_json(manifest_path, manifest)
        result = val.validate_dataset(data, "ticks", **{**kwargs, "calendar_csv": cal_path,
                                      "calendar_authority": calendar}, validation_mode="synthetic")
    finally:
        manifest_path.write_bytes(original)
    assert result.calendar_status == "BLOCKED_DATA_AUTHORITY"
    assert any("Decision window PIT violation" in e for e in result.manifest_errors), result.manifest_errors[:5]
    with pytest.raises(ValueError, match="(?i)PIT|cutoff|decision"):
        exp._verify_export_authorities(paths, "ticks")

@pytest.mark.xfail(strict=True, raises=AssertionError, reason="R8-QA-F04: caller-authored session echo can grant early-close exemption")
def test_unverified_session_echo_cannot_create_early_close(independent_data):
    data, kwargs = independent_data
    day = "2025-01-02"
    def truncate_and_add_last_minute(rows):
        kept = [r for r in rows if r["utc_iso"][11:16] < "12:00"]
        last = dict(kept[-1])
        instant = dt.datetime(2025, 1, 2, 11, 59, tzinfo=dt.timezone.utc)
        ms = str(int(instant.timestamp()) * 1000)
        last.update(seq_idx=str(int(last["seq_idx"]) + 1), raw_ts_ms=ms, utc_ts_ms=ms,
                    utc_iso="2025-01-02T11:59:00Z")
        return kept + [last]
    # An arbitrary caller writes a matching echo with no broker identity or source evidence.
    with early_close(data, kwargs, day, "12:00") as auth:
        with mutate_partition(data, day, truncate_and_add_last_minute):
            result = val.validate_dataset(data, "ticks", **auth, validation_mode="synthetic")
    assert result.verdict == "DATA_PARTIAL", (result.verdict, result.coverage_errors[:5])
    assert not result.session_authority_ok, result.authority_errors[:5]


@pytest.mark.parametrize("kind,field", [
    ("cost", "server"), ("cost", "source"), ("cost", "effective_to_utc"),
    ("spec", "symbol"), ("spec", "contract_size"), ("spec", "period"),
])
def test_historical_evidence_identity_isolated(independent_data, tmp_path, kind, field):
    data, kwargs = independent_data
    key = "cost_authority" if kind == "cost" else "symbol_spec_authority"
    auth = dict(kwargs[key])
    evidence = json.loads((data / auth["evidence_path"]).read_text(encoding="utf-8"))
    if kind == "cost":
        check = lambda a, root: val._verify_cost_authority(a, "ticks", base_dir=root)[0:3:2]
    else:
        check = lambda a, root: val._verify_symbol_spec_authority(a, base_dir=root)
    ok, errors = check(auth, data)
    assert ok, errors
    evidence.pop(field)
    auth["sha256"] = write_json(tmp_path / auth["evidence_path"], evidence)
    ok, errors = check(auth, tmp_path)
    assert not ok, errors
    assert any("evidence content" in e and (field in e or "effective period" in e) for e in errors), errors


@pytest.mark.parametrize("record,actual,valid", [
    ({"fetched_count": 5, "filtered_out_count": 2, "filter_reasons": {"out_of_bounds": 2}}, 3, True),
    ({"fetched_count": 5, "filtered_out_count": 2, "filter_reasons": {"out_of_bounds": 1}}, 3, False),
    ({"fetched_count": True, "filtered_out_count": 0, "filter_reasons": {}}, 1, False),
    ({"fetched_count": 1, "filtered_out_count": 0, "filter_reasons": {"out_of_bounds": -1, "other": 1}}, 1, False),
    ({"fetched_count": 0, "filtered_out_count": 0, "filter_reasons": {}}, 0, True),
])
def test_fetch_accounting_golden(record, actual, valid):
    assert (not val._partition_accounting_errors(record, actual, "2025-01-02")) is valid


def test_break_quote_does_not_change_atr(independent_data):
    data, kwargs = independent_data
    baseline = val.validate_dataset(data, "ticks", **kwargs, validation_mode="synthetic")
    assert baseline.verdict == "SYNTHETIC_VALIDATED_TICKS"
    def inject(rows):
        instant = dt.datetime(2024, 12, 30, 22, 30, tzinfo=dt.timezone.utc)
        ms = str(int(instant.timestamp()) * 1000)
        rows.append({**rows[0], "raw_ts_ms": ms, "utc_ts_ms": ms,
                     "utc_iso": "2024-12-30T22:30:00Z", "bid": "9000", "ask": "9001", "last": "9000"})
        rows.sort(key=lambda r: int(r["utc_ts_ms"]))
        for i, row in enumerate(rows):
            row["seq_idx"] = str(i)
        return rows
    with mutate_partition(data, "2024-12-30", inject):
        result = val.validate_dataset(data, "ticks", **kwargs, validation_mode="synthetic")
    assert result.verdict == "DATA_PARTIAL"
    assert result.out_of_session_rows == 1
    assert result.warmup_atr_d1_seed == pytest.approx(baseline.warmup_atr_d1_seed)
    assert result.warmup_atr_m15_seed == pytest.approx(baseline.warmup_atr_m15_seed)


@pytest.mark.parametrize("broken", ["session", "calendar", "cost", "symbol_spec"])
def test_export_cli_rejects_only_target_evidence(independent_data, tmp_path, monkeypatch, capsys, broken):
    import sys
    data, kwargs = independent_data
    paths = export_authorities(data, kwargs, tmp_path / "authority")
    # Verify a complete, unmodified authority set before changing the target.
    exp._verify_export_authorities(paths, "ticks")
    class Fake:
        def initialize(self):
            return True
        def shutdown(self):
            pass
        def last_error(self):
            return (1, "OK")
        def copy_ticks_range(self, *args):
            return []
    monkeypatch.setitem(sys.modules, "MetaTrader5", Fake())
    monkeypatch.setattr(exp, "verify_demo_environment", lambda *a, **k: {"symbol": exp.EXPECTED_SYMBOL})
    args = ["--mode", "ticks", "--start-utc", "2025-01-04T00:00:00Z", "--end-utc", "2025-01-05T00:00:00Z",
            "--out-dir", str(tmp_path / "output")]
    for key in ("session", "calendar", "cost", "symbol_spec"):
        args.extend(["--" + key.replace("_", "-") + "-authority-json", str(paths[key])])
    args.extend(["--calendar-csv", str(paths["calendar_csv"])])
    assert exp.main(args) == 0
    manifest_path = tmp_path / "output" / "ticks" / "manifest.json"
    before = manifest_path.read_bytes()
    if broken == "calendar":
        evidence_path = paths["calendar_csv"]
    else:
        obj = json.loads(paths[broken].read_text(encoding="utf-8"))
        evidence_path = paths[broken].parent / obj["evidence_path"]
    evidence_path.write_text("{}", encoding="utf-8")
    assert exp.main(args) == 2
    assert manifest_path.read_bytes() == before
    assert "Authority validation failed" in capsys.readouterr().out


def test_broker_registry_checks_registered_hash_and_manifest(independent_data, tmp_path, monkeypatch):
    data, _ = independent_data
    root = tmp_path / "simulated-owner"
    root.mkdir()
    manifest_path = data / "ticks" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    probe = {"account_trade_mode": 0, "server": exp.EXPECTED_SERVER, "company": exp.EXPECTED_COMPANY,
             "currency": exp.EXPECTED_CURRENCY, "symbol": exp.EXPECTED_SYMBOL, "dataset_id": exp.DATASET_ID,
             "mode": "ticks", "acquisition_start_utc": "2024-07-01T00:00:00Z",
             "acquisition_end_utc": "2026-01-01T00:00:00Z", "manifest_sha256": digest(manifest_path),
             "partition_hashes": {k: v["sha256"] for k, v in manifest["partitions"].items() if v["status"] == "VERIFIED"}}
    sha = write_json(root / "probe.json", probe)
    monkeypatch.setattr(val, "REPO_TRUSTED_AUTHORITY_ROOT", root)
    monkeypatch.setattr(val, "REPO_APPROVED_BROKER_PROBE_SHA256S", frozenset())
    def check():
        return val._verify_broker_probe_evidence({"probe_path": "probe.json", "sha256": sha},
                trusted_authority_root=root, data_dir=data, manifest_path=manifest_path,
                partitions=manifest["partitions"], mode="ticks")
    ok, errors = check()
    assert not ok and any("not registered" in e for e in errors), errors
    monkeypatch.setattr(val, "REPO_APPROVED_BROKER_PROBE_SHA256S", frozenset({sha}))
    ok, errors = check()
    assert ok, errors
    changed = dict(probe, manifest_sha256="0" * 64)
    sha = write_json(root / "probe.json", changed)
    monkeypatch.setattr(val, "REPO_APPROVED_BROKER_PROBE_SHA256S", frozenset({sha}))
    ok, errors = check()
    assert not ok and any("manifest_sha256 mismatch" in e for e in errors), errors


def test_m1_registry_checks_only_registered_decision(independent_data, tmp_path, monkeypatch):
    _, kwargs = independent_data
    cost, data, root = make_m1_cost(kwargs, tmp_path)
    monkeypatch.setattr(val, "REPO_TRUSTED_AUTHORITY_ROOT", root)
    monkeypatch.setattr(val, "REPO_APPROVED_M1_DECISION_SHA256S", frozenset())
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    assert not ok and not spread_ok and any("not registered" in e for e in errors), errors
    monkeypatch.setattr(val, "REPO_APPROVED_M1_DECISION_SHA256S", frozenset({cost["do_decision_sha256"]}))
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    assert ok and spread_ok, errors

def test_spread_golden_median_and_duplicate_id(independent_data, tmp_path):
    _, kwargs = independent_data
    cost, data, _ = make_m1_cost(kwargs, tmp_path)
    table = json.loads((data / "spread.json").read_text(encoding="utf-8"))
    hour = [q for q in table["measurements"] if q["utc"][11:13] == "14"]
    assert len(hour) == 30
    for i, q in enumerate(hour):
        q["bid"] = 2000.0
        q["ask"] = 2000.25 if i < 15 else 2000.75
    table["hourly_spread_medians"]["14"] = 0.5
    assert val._verify_spread_measurements(table, cost) == []
    table["hourly_spread_medians"]["14"] = 0.25
    assert any("median mismatch for hour 14" in e for e in val._verify_spread_measurements(table, cost))
    table["hourly_spread_medians"]["14"] = 0.5
    hour[1]["quote_id"] = hour[0]["quote_id"]
    assert any("duplicate" in e for e in val._verify_spread_measurements(table, cost))

def test_export_cli_rejects_self_declared_holiday_with_complete_inputs(independent_data, tmp_path, monkeypatch, capsys):
    import sys
    data, kwargs = independent_data
    paths = export_authorities(data, kwargs, tmp_path / "authority")
    exp._verify_export_authorities(paths, "ticks")
    # All other inputs and the evidence hash remain valid. Only the claim differs.
    session = json.loads(paths["session"].read_text(encoding="utf-8"))
    session["verified_holidays"] = ["2025-01-02"]
    write_json(paths["session"], session)
    class NeverConnect:
        def initialize(self):
            raise AssertionError("Authority must be checked before initializing MT5")
    monkeypatch.setitem(sys.modules, "MetaTrader5", NeverConnect())
    out = tmp_path / "export"
    args = ["--mode", "ticks", "--start-utc", "2025-01-02T00:00:00Z",
            "--end-utc", "2025-01-03T00:00:00Z", "--out-dir", str(out)]
    for key in ("session", "calendar", "cost", "symbol_spec"):
        args.extend(["--" + key.replace("_", "-") + "-authority-json", str(paths[key])])
    args.extend(["--calendar-csv", str(paths["calendar_csv"])])
    assert exp.main(args) == 2
    assert "session_authority evidence content mismatch for verified_holidays" in capsys.readouterr().out
    assert not out.exists()
