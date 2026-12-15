"""Independent R11 closure vectors. All authorities are synthetic and temporary."""
from __future__ import annotations

import copy
import datetime as dt
import random
import statistics
from collections import defaultdict

import pytest

from test_r1_data_r6_independent_qa import independent_data, write_json
from test_r1_data_r9_independent_qa import registered_spread
import r1_data_validator as val


def verify_and_save(cost, data, root, table):
    cost["spread_table_sha256"] = write_json(data / "spread.json", table)
    return val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)


def set_statistics(cost, table):
    """Compute the expected statistics independently from the selected rows."""
    hours = defaultdict(list)
    for row in table["measurements"]:
        hours[str(int(row["utc"][11:13]))].append(row["ask"] - row["bid"])
    table["hourly_spread_samples"] = {hour: len(values) for hour, values in hours.items()}
    table["hourly_spread_medians"] = {hour: statistics.median(values) for hour, values in hours.items()}
    cost["hourly_spread_samples"] = dict(table["hourly_spread_samples"])


def register_source(table, source, root, monkeypatch):
    sha = write_json(root / table["source_evidence_path"], source)
    table["source_evidence_sha256"] = sha
    monkeypatch.setattr(val, "REPO_APPROVED_SPREAD_SOURCE_SHA256S", frozenset({sha}))


@pytest.fixture
def mixed_source(registered_spread, monkeypatch):
    cost, data, root, table, source = registered_spread
    lows = copy.deepcopy(table["measurements"])
    highs = []
    for row in lows:
        high = dict(row)
        high["quote_id"] += "-high"
        high["source_sequence"] += "-high"
        high["utc"] = (dt.datetime.fromisoformat(row["utc"].replace("Z", "+00:00"))
                       + dt.timedelta(seconds=1)).isoformat().replace("+00:00", "Z")
        high["ask"] = high["bid"] + 0.75
        highs.append(high)
        source["measurements"].append({key: high[key] for key in ("source_sequence", "utc", "bid", "ask")})
    table["measurements"] = lows + highs
    register_source(table, source, root, monkeypatch)
    set_statistics(cost, table)
    assert set(table["hourly_spread_samples"].values()) == {60}
    assert set(table["hourly_spread_medians"].values()) == {0.5}
    ok, spread_ok, errors = verify_and_save(cost, data, root, table)
    if not (ok and spread_ok):
        pytest.fail(f"Complete mixed-source positive control failed: {errors}")
    return cost, data, root, table, source, lows, highs


@pytest.mark.parametrize("selection,expected_median", [
    ("low", 0.25), ("high", 0.75), ("mixed", None), ("one_missing", None),
])
def test_incomplete_source_rejected_even_with_correct_statistics(mixed_source, selection, expected_median):
    cost, data, root, table, source, lows, highs = mixed_source
    if selection == "low":
        chosen = lows
    elif selection == "high":
        chosen = highs
    elif selection == "mixed":
        chosen = lows + highs[::2]
    else:
        chosen = (lows + highs)[:-1]
    table["measurements"] = chosen
    set_statistics(cost, table)
    assert min(table["hourly_spread_samples"].values()) >= 30
    if expected_median is not None:
        assert set(table["hourly_spread_medians"].values()) == {expected_median}
    assert len(chosen) < len(source["measurements"])
    ok, spread_ok, errors = verify_and_save(cost, data, root, table)
    assert not ok and not spread_ok, errors
    assert any("source sequence set mismatch" in error for error in errors), errors


@pytest.mark.parametrize("mutation", ["extra_unknown", "repeated_sequence", "replace_with_unknown",
                                      "duplicate_source_sequence"])
def test_sequence_integrity_rejected(mixed_source, monkeypatch, mutation):
    cost, data, root, table, source, lows, highs = mixed_source
    if mutation == "extra_unknown":
        row = dict(lows[0], quote_id="new-id", source_sequence="unregistered")
        table["measurements"].append(row)
    elif mutation == "repeated_sequence":
        row = dict(lows[0], quote_id="new-id")
        table["measurements"].append(row)
    elif mutation == "replace_with_unknown":
        table["measurements"][0] = dict(lows[0], source_sequence="unregistered")
    else:
        source["measurements"].append(dict(source["measurements"][0]))
        register_source(table, source, root, monkeypatch)
    set_statistics(cost, table)
    ok, spread_ok, errors = verify_and_save(cost, data, root, table)
    assert not ok and not spread_ok, errors
    assert any("source sequence" in error for error in errors), errors


@pytest.mark.parametrize("source_order,table_order", [
    ("reverse", "original"), ("original", "shuffle"), ("shuffle", "reverse"), ("reverse", "reverse"),
])
def test_complete_set_is_order_independent(mixed_source, monkeypatch, source_order, table_order):
    cost, data, root, table, source, _, _ = mixed_source
    def reorder(rows, order, seed):
        if order == "reverse":
            rows.reverse()
        elif order == "shuffle":
            random.Random(seed).shuffle(rows)
    reorder(source["measurements"], source_order, 811)
    reorder(table["measurements"], table_order, 912)
    register_source(table, source, root, monkeypatch)
    ok, spread_ok, errors = verify_and_save(cost, data, root, table)
    assert ok and spread_ok, errors
    assert set(table["hourly_spread_samples"].values()) == {60}
    assert set(table["hourly_spread_medians"].values()) == {0.5}
