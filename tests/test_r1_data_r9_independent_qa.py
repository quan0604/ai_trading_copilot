"""Focused independent R9 QA. Synthetic inputs only; never connects to MT5."""
from __future__ import annotations

import csv
import datetime as dt
import json

import pytest

from test_r1_data_r6_independent_qa import independent_data, mutate_partition, write_json, digest
from test_r1_data_r7_independent_qa import make_m1_cost
from test_r1_data_r8_independent_qa import early_close, export_authorities
import r1_data_validator as val
import r1_mt5_data_export as exp


@pytest.fixture
def registered_spread(independent_data, tmp_path, monkeypatch):
    _, kwargs = independent_data
    cost, data, root = make_m1_cost(kwargs, tmp_path)
    monkeypatch.setattr(val, "REPO_TRUSTED_AUTHORITY_ROOT", root)
    monkeypatch.setattr(val, "REPO_APPROVED_M1_DECISION_SHA256S", frozenset({cost["do_decision_sha256"]}))
    table = json.loads((data / "spread.json").read_text(encoding="utf-8"))
    for i, quote in enumerate(table["measurements"]):
        quote["source_sequence"] = f"seq-{i}"
    source = {"symbol": table["symbol"], "server": table["server"], "source": table["source"],
              "measurements": [{k: q[k] for k in ("source_sequence", "utc", "bid", "ask")}
                               for q in table["measurements"]]}
    source_path = root / "spread-source.json"
    sha = write_json(source_path, source)
    table.update(source_evidence_path=source_path.name, source_evidence_sha256=sha)
    monkeypatch.setattr(val, "REPO_APPROVED_SPREAD_SOURCE_SHA256S", frozenset({sha}))
    cost["spread_table_sha256"] = write_json(data / "spread.json", table)
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    if not (ok and spread_ok):
        pytest.fail(f"Complete positive M1/source control failed: {errors}")
    return cost, data, root, table, source


class UnexpectedSourceAcceptance(AssertionError):
    """Only the targeted false acceptance may be expected to fail."""


@pytest.mark.xfail(strict=True, raises=UnexpectedSourceAcceptance,
                   reason="R9-QA-F01: claimed source does not bind all measurements")
@pytest.mark.parametrize("mutation", ["different_price", "unknown_sequence", "reused_sequence",
                                      "unregistered_hash", "corrupt_source", "wrong_source_identity", "missing_source"])
def test_registered_spread_source_must_bind_every_claim(registered_spread, monkeypatch, mutation):
    cost, data, root, table, source = registered_spread
    quote = table["measurements"][0]
    if mutation == "different_price":
        # Unique timestamp and unchanged spread/median, but prices disagree with the approved source.
        quote["bid"] += 1
        quote["ask"] += 1
    elif mutation == "unknown_sequence":
        quote["source_sequence"] = "not-in-source"
    elif mutation == "reused_sequence":
        quote["source_sequence"] = table["measurements"][1]["source_sequence"]
    elif mutation == "unregistered_hash":
        monkeypatch.setattr(val, "REPO_APPROVED_SPREAD_SOURCE_SHA256S", frozenset())
    elif mutation == "corrupt_source":
        (root / table["source_evidence_path"]).write_text("{}", encoding="utf-8")
    elif mutation == "missing_source":
        table.pop("source_evidence_path")
        table.pop("source_evidence_sha256")
        for q in table["measurements"]:
            q.pop("source_sequence")
    elif mutation == "wrong_source_identity":
        source["symbol"] = "OTHER"
        sha = write_json(root / table["source_evidence_path"], source)
        table["source_evidence_sha256"] = sha
        monkeypatch.setattr(val, "REPO_APPROVED_SPREAD_SOURCE_SHA256S", frozenset({sha}))
    cost["spread_table_sha256"] = write_json(data / "spread.json", table)
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    if ok or spread_ok:
        raise UnexpectedSourceAcceptance((mutation, ok, spread_ok, errors))
    assert any("source" in e.lower() for e in errors), errors


@pytest.mark.parametrize("day,lo", [("2025-01-02", 8), ("2025-07-03", 7)])
def test_full_dataset_h1_w4_last_hour_dst(independent_data, day, lo):
    data, kwargs = independent_data
    good = val.validate_dataset(data, "ticks", **kwargs, validation_mode="synthetic")
    if good.verdict != "SYNTHETIC_VALIDATED_TICKS":
        pytest.fail(f"Positive dataset control failed: {good.coverage_errors[:3]}, {good.authority_errors[:3]}")
    def thin_last_hour(rows):
        return [r for r in rows if int(r["utc_iso"][11:13]) != lo + 3
                or int(r["utc_iso"][14:16]) % 15 == 0]
    with mutate_partition(data, day, thin_last_hour):
        bad = val.validate_dataset(data, "ticks", **kwargs, validation_mode="synthetic")
    assert bad.verdict == "DATA_PARTIAL"
    assert any(day in e and "H1 execution M5" in e for e in bad.coverage_errors), bad.coverage_errors[:5]
    assert not any(day in e and "H2" in e for e in bad.coverage_errors), bad.coverage_errors[:5]

def test_duplicate_source_sequences_bound_to_full_cost(registered_spread, monkeypatch):
    cost, data, root, table, source = registered_spread
    a, b = table["measurements"][:2]
    b["utc"] = a["utc"]
    source["measurements"][1]["utc"] = a["utc"]
    sha = write_json(root / table["source_evidence_path"], source)
    table["source_evidence_sha256"] = sha
    monkeypatch.setattr(val, "REPO_APPROVED_SPREAD_SOURCE_SHA256S", frozenset({sha}))
    cost["spread_table_sha256"] = write_json(data / "spread.json", table)
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    assert ok and spread_ok, errors
    b["source_sequence"] = a["source_sequence"]
    cost["spread_table_sha256"] = write_json(data / "spread.json", table)
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    assert not ok and not spread_ok
    assert any("duplicate" in e.lower() for e in errors), errors


def test_registered_early_close_full_dataset_and_unregistered_rejection(independent_data, monkeypatch):
    data, kwargs = independent_data
    day = "2025-01-02"
    def close_rows(rows, missing=False):
        kept = [r for r in rows if r["utc_iso"][11:16] < "10:30"
                and (not missing or r["utc_iso"][11:16] != "10:20")]
        last = dict(kept[-1])
        instant = dt.datetime(2025, 1, 2, 10, 29, tzinfo=dt.timezone.utc)
        ms = str(int(instant.timestamp()) * 1000)
        last.update(seq_idx=str(int(last["seq_idx"]) + 1), raw_ts_ms=ms, utc_ts_ms=ms,
                    utc_iso="2025-01-02T10:29:00Z")
        return kept + [last]
    with early_close(data, kwargs, day, "10:30", monkeypatch) as auth:
        with mutate_partition(data, day, close_rows):
            good = val.validate_dataset(data, "ticks", **auth, validation_mode="synthetic")
            assert good.verdict == "SYNTHETIC_VALIDATED_TICKS", (good.coverage_errors[:3], good.authority_errors[:3])
            assert good.session_authority_ok
            monkeypatch.setattr(val, "REPO_APPROVED_SESSION_SHA256S", frozenset())
            blocked = val.validate_dataset(data, "ticks", **auth, validation_mode="synthetic")
            assert blocked.verdict == "DATA_PARTIAL" and not blocked.session_authority_ok
            assert any("not registered" in e for e in blocked.authority_errors)
            sha = auth["session_authority"]["sha256"]
            monkeypatch.setattr(val, "REPO_APPROVED_SESSION_SHA256S", frozenset({sha}))
        with mutate_partition(data, day, lambda rows: close_rows(rows, missing=True)):
            missing = val.validate_dataset(data, "ticks", **auth, validation_mode="synthetic")
            assert missing.session_authority_ok
            assert any(day in e and "H1 execution M5" in e for e in missing.coverage_errors)
            assert not any(day in e and "H2" in e for e in missing.coverage_errors)


@pytest.mark.parametrize("day,stamp,cutoff,valid", [
    ("2025-01-02", "13:30:00", "13:00:00", True),
    ("2025-01-02", "13:30:00", "13:00:01", False),
    ("2025-07-03", "08:30:00", "07:00:00", True),
    ("2025-07-03", "08:30:00", "07:00:01", False),
])
def test_calendar_export_validator_same_boundary(independent_data, tmp_path, day, stamp, cutoff, valid):
    data, kwargs = independent_data
    paths = export_authorities(data, kwargs, tmp_path / "authority")
    exp._verify_export_authorities(paths, "ticks")
    cal = paths["calendar_csv"]
    with cal.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fields, rows = reader.fieldnames, list(reader)
    row = next(r for r in rows if r["utc_iso"].startswith(day))
    row.update(utc_iso=f"{day}T{stamp}Z", known_at_utc=f"{day}T{cutoff}Z")
    with cal.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    calendar = {**kwargs["calendar_authority"], "calendar_sha256": digest(cal)}
    write_json(paths["calendar"], calendar)
    manifest_path = data / "ticks" / "manifest.json"
    original = manifest_path.read_bytes()
    try:
        manifest = json.loads(original)
        manifest["metadata"]["authority_refs"]["calendar_sha256"] = digest(cal)
        write_json(manifest_path, manifest)
        result = val.validate_dataset(data, "ticks", **{**kwargs, "calendar_csv": cal,
                                      "calendar_authority": calendar}, validation_mode="synthetic")
    finally:
        manifest_path.write_bytes(original)
    if valid:
        assert result.verdict == "SYNTHETIC_VALIDATED_TICKS", (result.manifest_errors[:3], result.coverage_errors[:3])
        exp._verify_export_authorities(paths, "ticks")
    else:
        assert result.calendar_status == "BLOCKED_DATA_AUTHORITY"
        assert any("Decision window PIT violation" in e for e in result.manifest_errors)
        with pytest.raises(ValueError, match="Decision window PIT violation"):
            exp._verify_export_authorities(paths, "ticks")

def test_exporter_session_registry_requires_approved_evidence(independent_data, tmp_path, monkeypatch):
    data, kwargs = independent_data
    with early_close(data, kwargs, "2025-01-02", "10:30", monkeypatch) as auth:
        paths = export_authorities(data, auth, tmp_path / "authority")
        holidays, refs = exp._verify_export_authorities(paths, "ticks")
        assert holidays == set() and refs["session_sha256"] == auth["session_authority"]["sha256"]
        monkeypatch.setattr(val, "REPO_APPROVED_SESSION_SHA256S", frozenset())
        with pytest.raises(ValueError, match="session_authority.*not registered"):
            exp._verify_export_authorities(paths, "ticks")
