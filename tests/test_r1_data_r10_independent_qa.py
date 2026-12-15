"""R10 focused closure vectors. Synthetic files and monkeypatched registries only."""
from __future__ import annotations

import datetime as dt
import statistics

import pytest

from test_r1_data_r9_independent_qa import registered_spread  # noqa: F401
from test_r1_data_r6_independent_qa import independent_data, write_json
import r1_data_validator as val


def verify(cost, data, root):
    return val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)


def save_table(cost, data, table):
    cost["spread_table_sha256"] = write_json(data / "spread.json", table)


def register_source(table, source, root, monkeypatch):
    sha = write_json(root / table["source_evidence_path"], source)
    table["source_evidence_sha256"] = sha
    monkeypatch.setattr(val, "REPO_APPROVED_SPREAD_SOURCE_SHA256S", frozenset({sha}))


@pytest.mark.parametrize("field,value", [
    ("utc", "2026-01-02T00:00:01Z"), ("bid", 2000.01), ("ask", 2000.26),
    ("bid", True), ("ask", "NaN"), ("source_sequence", ""),
])
def test_source_field_mismatch_rejected(registered_spread, field, value):
    cost, data, root, table, _ = registered_spread
    table["measurements"][0][field] = value
    save_table(cost, data, table)
    ok, spread_ok, errors = verify(cost, data, root)
    assert not ok and not spread_ok, errors
    assert any("source" in e.lower() or "measurement" in e.lower() for e in errors), errors


def test_hourly_counts_and_median_from_bound_quotes(registered_spread, monkeypatch):
    cost, data, root, table, source = registered_spread
    rows = [q for q in table["measurements"] if q["utc"][11:13] == "14"]
    assert len(rows) == 30
    source_by_seq = {q["source_sequence"]: q for q in source["measurements"]}
    for i, q in enumerate(rows):
        q["ask"] = 2000.25 if i < 15 else 2000.75
        source_by_seq[q["source_sequence"]]["ask"] = q["ask"]
    table["hourly_spread_medians"]["14"] = 0.5
    register_source(table, source, root, monkeypatch)
    save_table(cost, data, table)
    ok, spread_ok, errors = verify(cost, data, root)
    if not (ok and spread_ok):
        pytest.fail(f"Golden median control failed: {errors}")
    table["hourly_spread_medians"]["14"] = 0.25
    save_table(cost, data, table)
    ok, spread_ok, errors = verify(cost, data, root)
    assert not ok and not spread_ok
    assert any("median mismatch for hour 14" in e for e in errors), errors
    table["hourly_spread_medians"]["14"] = 0.5
    table["hourly_spread_samples"]["14"] = 31
    cost["hourly_spread_samples"] = dict(table["hourly_spread_samples"])
    save_table(cost, data, table)
    ok, spread_ok, errors = verify(cost, data, root)
    assert not ok and not spread_ok
    assert any("count or median mismatch for hour 14" in e for e in errors), errors


class UnexpectedSelectionAcceptance(AssertionError):
    """A table selected a favorable subset without an approved selection rule."""


@pytest.mark.parametrize("selection", ["full", "reordered", "unfavorable", "reused"])
def test_approved_source_sample_completeness(registered_spread, monkeypatch, selection):
    cost, data, root, table, source = registered_spread
    original = [dict(q) for q in table["measurements"]]
    high_rows = []
    for q in original:
        high = dict(q)
        high["quote_id"] += "-high"
        high["source_sequence"] += "-high"
        high["utc"] = (dt.datetime.fromisoformat(q["utc"].replace("Z", "+00:00"))
                       + dt.timedelta(seconds=1)).isoformat().replace("+00:00", "Z")
        high["ask"] = 2000.75
        high_rows.append(high)
        source["measurements"].append({k: high[k] for k in ("source_sequence", "utc", "bid", "ask")})
    table["measurements"] = sorted(original + high_rows, key=lambda q: q["utc"])
    register_source(table, source, root, monkeypatch)
    table["hourly_spread_samples"] = {h: 60 for h in table["hourly_spread_samples"]}
    table["hourly_spread_medians"] = {h: 0.5 for h in table["hourly_spread_medians"]}
    cost["hourly_spread_samples"] = dict(table["hourly_spread_samples"])
    save_table(cost, data, table)
    ok, spread_ok, errors = verify(cost, data, root)
    assert ok and spread_ok, errors

    if selection == "reordered":
        table["measurements"].reverse()
    elif selection == "unfavorable":
        table["measurements"] = high_rows
        table["hourly_spread_samples"] = {h: 30 for h in table["hourly_spread_samples"]}
        table["hourly_spread_medians"] = {h: 0.75 for h in table["hourly_spread_medians"]}
        cost["hourly_spread_samples"] = dict(table["hourly_spread_samples"])
    elif selection == "reused":
        duplicate = dict(table["measurements"][0])
        duplicate["quote_id"] += "-duplicate"
        table["measurements"].append(duplicate)
    save_table(cost, data, table)
    ok, spread_ok, errors = verify(cost, data, root)
    if selection in ("full", "reordered"):
        assert ok and spread_ok, errors
    else:
        assert not ok and not spread_ok, errors
        assert any("source sequence" in e.lower() for e in errors), errors


def test_source_subset_cannot_silently_change_hourly_median(registered_spread, monkeypatch):
    cost, data, root, table, source = registered_spread
    original = [dict(q) for q in table["measurements"]]
    for q in original:
        high = dict(q)
        high["quote_id"] += "-high"
        high["source_sequence"] += "-high"
        high["utc"] = (dt.datetime.fromisoformat(q["utc"].replace("Z", "+00:00"))
                       + dt.timedelta(seconds=1)).isoformat().replace("+00:00", "Z")
        high["ask"] = 2000.75
        table["measurements"].append(high)
        source["measurements"].append({k: high[k] for k in ("source_sequence", "utc", "bid", "ask")})
    table["measurements"].sort(key=lambda q: q["utc"])
    source["measurements"].sort(key=lambda q: q["utc"])
    register_source(table, source, root, monkeypatch)
    table["hourly_spread_samples"] = {h: 60 for h in table["hourly_spread_samples"]}
    table["hourly_spread_medians"] = {h: 0.5 for h in table["hourly_spread_medians"]}
    cost["hourly_spread_samples"] = dict(table["hourly_spread_samples"])
    save_table(cost, data, table)
    ok, spread_ok, errors = verify(cost, data, root)
    if not (ok and spread_ok):
        pytest.fail(f"Complete registered source control failed: {errors}")
    # Keep only the cheaper half of the same approved source. No source or approval changes.
    table["measurements"] = original
    table["hourly_spread_samples"] = {h: 30 for h in table["hourly_spread_samples"]}
    table["hourly_spread_medians"] = {h: 0.25 for h in table["hourly_spread_medians"]}
    cost["hourly_spread_samples"] = dict(table["hourly_spread_samples"])
    save_table(cost, data, table)
    hour = [q["ask"] - q["bid"] for q in source["measurements"] if q["utc"][11:13] == "14"]
    assert len(hour) == 60 and statistics.median(hour) == 0.5
    ok, spread_ok, errors = verify(cost, data, root)
    if ok or spread_ok:
        raise UnexpectedSelectionAcceptance((ok, spread_ok, errors))
    assert any("source" in e.lower() or "selection" in e.lower() for e in errors), errors
