"""Independent synthetic QA vectors. No terminal or broker connection is used."""
from __future__ import annotations

import csv
from contextlib import contextmanager
import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import r1_data_validator as val  # noqa: E402
import r1_mt5_data_export as exp  # noqa: E402

UTC = dt.timezone.utc
NY = ZoneInfo("America/New_York")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, obj: object) -> str:
    path.write_text(json.dumps(obj, sort_keys=True), encoding="utf-8")
    return digest(path)


@pytest.fixture(scope="module")
def independent_data(tmp_path_factory):
    root = tmp_path_factory.mktemp("r1-independent")
    data = root / "data"
    parts = data / "ticks"
    parts.mkdir(parents=True)
    partitions = {}
    day = dt.date(2024, 7, 1)
    end = dt.date(2026, 1, 1)
    header = "seq_idx,raw_ts_ms,utc_ts_ms,utc_iso,server_offset_h,bid,ask,last,volume,volume_real,flags\n"
    while day < end:
        nxt = day + dt.timedelta(days=1)
        rec = {"mode": "ticks", "start_utc": f"{day}T00:00:00Z", "end_utc": f"{nxt}T00:00:00Z"}
        rows = []
        for minute in range(0, 1440, 5 if day.year == 2025 else 15):
            instant = dt.datetime.combine(day, dt.time(), UTC) + dt.timedelta(minutes=minute)
            local = instant.astimezone(NY)
            # Independent session oracle: Sunday 18:00 to Friday 17:00, with daily 17:00–18:00 break.
            if local.weekday() == 5 or (local.weekday() == 6 and local.hour < 18):
                continue
            if local.weekday() < 5 and local.hour == 17:
                continue
            if local.weekday() == 4 and local.hour >= 17:
                continue
            ms = int(instant.timestamp()) * 1000
            bid = 2000 + (minute // 15 % 7) / 10
            rows.append(f"{len(rows)},{ms},{ms},{instant:%Y-%m-%dT%H:%M:%S}Z,0,{bid:.1f},{bid + .2:.1f},{bid:.1f},0,0,6\n")
        if rows:
            path = parts / f"{day}.csv"
            path.write_text(header + "".join(rows), encoding="utf-8", newline="")
            rec.update(status="VERIFIED", relative_path=f"ticks/{day}.csv", sha256=digest(path), row_count=len(rows))
        else:
            rec.update(status="EMPTY_HOLIDAY", row_count=0)
        partitions[str(day)] = rec
        day = nxt
    session_hash = write_json(data / "session.json", {"verified_holidays": []})
    session = {"source": "SYNTHETIC_QA", "evidence_path": "session.json", "sha256": session_hash, "verified_holidays": []}
    spec_fields = {"symbol": exp.EXPECTED_SYMBOL, "currency": exp.EXPECTED_CURRENCY, **exp.EXPECTED_SYMBOL_SPEC}
    spec_hash = write_json(data / "spec.json", spec_fields)
    common = {"period": "2025", "source": "SYNTHETIC_QA", "effective_from_utc": "2025-01-01T00:00:00Z", "effective_to_utc": "2026-01-01T00:00:00Z"}
    spec = {**common, **spec_fields, "evidence_path": "spec.json", "sha256": spec_hash}
    costs = {"commission_usd": 0, "fee_usd": 0, "swap_long": -1, "swap_short": 1}
    cost_hash = write_json(data / "cost.json", costs)
    cost = {**common, **costs, "evidence_path": "cost.json", "sha256": cost_hash, "verified": True}
    cal = data / "calendar.csv"
    with cal.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["utc_iso", "known_at_utc", "currency", "importance"])
        for i in range(365):
            t = dt.datetime(2025, 1, 1, 13, 30, tzinfo=UTC) + dt.timedelta(days=i)
            writer.writerow([t.isoformat(), (t - dt.timedelta(days=1)).isoformat(), "USD", "HIGH"])
    calendar = {"calendar_sha256": digest(cal), "source": "SYNTHETIC_QA", "pit_method": "SYNTHETIC_SCHEDULE", "point_in_time_verified": True, "known_at_utc": "2024-12-31T00:00:00Z", "verified_no_event_days": []}
    meta = {"dataset_id": exp.DATASET_ID, "mode": "ticks", "timestamp_basis": exp.TIMESTAMP_BASIS, "timezone_authority": exp.TIMEZONE_AUTHORITY, "tz_mapping_hash": exp.TZ_MAPPING_HASH, "requested_start_utc": "2024-07-01T00:00:00Z", "requested_end_utc": "2026-01-01T00:00:00Z", "symbol_spec": {"symbol": exp.EXPECTED_SYMBOL, "server": exp.EXPECTED_SERVER, "company": exp.EXPECTED_COMPANY, "currency": exp.EXPECTED_CURRENCY}, "authority_refs": {"session_sha256": session_hash, "calendar_sha256": digest(cal), "cost_sha256": cost_hash, "symbol_spec_sha256": spec_hash}}
    write_json(parts / "manifest.json", {"metadata": meta, "partitions": partitions})
    return data, {"calendar_csv": cal, "calendar_authority": calendar, "session_authority": session, "cost_authority": cost, "symbol_spec_authority": spec}


@pytest.mark.parametrize("day,first,last,count", [
    ("2025-01-06", "2025-01-05T23:00:00+00:00", "2025-01-06T22:00:00+00:00", 92),
    ("2025-07-07", "2025-07-06T22:00:00+00:00", "2025-07-07T21:00:00+00:00", 92),
    ("2025-03-10", "2025-03-09T22:00:00+00:00", "2025-03-10T21:00:00+00:00", 92),
])
def test_ny_session_golden(day, first, last, count):
    buckets, partial = val._expected_d1_m15_buckets(dt.date.fromisoformat(day))
    assert not partial
    assert len(buckets) == count
    assert min(buckets) * 900 == int(dt.datetime.fromisoformat(first).timestamp())
    assert (max(buckets) + 1) * 900 == int(dt.datetime.fromisoformat(last).timestamp())


def test_wilder_independent_vector():
    # Fifteen bars give fourteen TR=10; the next has TR=24.
    bars = [(100., 105., 95., 100.)] * 15 + [(100., 112., 88., 100.)]
    assert val._compute_wilder_atr_seed(bars) == pytest.approx(11.)
    assert val._compute_wilder_atr_seed(bars[:14]) is None


def test_timestamp_utc_no_double_offset():
    t = int(dt.datetime(2025, 7, 1, 12, tzinfo=UTC).timestamp()) * 1000
    row = {"raw_ts_ms": str(t), "utc_iso": "2025-07-01T12:00:00Z", "server_offset_h": "0"}
    assert val._row_timestamp_valid(row, "ticks", t)
    assert not val._row_timestamp_valid({**row, "raw_ts_ms": str(t + 10800000), "server_offset_h": "3"}, "ticks", t)


def test_independent_synthetic_positive(independent_data):
    data, kwargs = independent_data
    result = val.validate_dataset(data, "ticks", **kwargs, validation_mode="synthetic")
    assert result.verdict == "SYNTHETIC_VALIDATED_TICKS", (result.coverage_errors[:5], result.authority_errors[:5], result.manifest_errors[:5])


@pytest.mark.xfail(strict=True, reason="QA-F01: schedule fields are not bound to session evidence")
def test_session_schedule_must_match_evidence(independent_data):
    data, kwargs = independent_data
    forged = {**kwargs["session_authority"], "early_close_times": {"2024-07-02": "00:15"}, "sunday_open_ny_hour": 0}
    ok, errors = val._verify_session_authority(forged, base_dir=data)
    assert not ok, f"Unverified schedule accepted: {errors}"


@pytest.mark.xfail(strict=True, reason="QA-F01: early-close claims lack evidence validation")
def test_early_close_exemption_requires_evidence(independent_data):
    data, kwargs = independent_data
    forged = {**kwargs["session_authority"], "early_close_days": ["2025-01-02"], "early_close_times": {"2025-01-02": "12:00"}}
    ok, errors = val._verify_session_authority(forged, base_dir=data)
    assert not ok, f"Unverified early close accepted: {errors}"


def test_m1_decision_cannot_be_self_authored_in_dataset(independent_data):
    data, kwargs = independent_data
    decision = {"decision_id": "QA-FAKE", "authorized_by": "DECISION_OWNER", "status": "APPROVED", "symbol": exp.EXPECTED_SYMBOL, "dataset_id": exp.DATASET_ID, "m1_fallback_authorized": True}
    # A root inside data must never qualify as an independent owner authority.
    root = data / "qa-untrusted"
    root.mkdir(exist_ok=True)
    sha = write_json(root / "decision.json", decision)
    cost = {**kwargs["cost_authority"], "m1_fallback_authorized": True, "m1_authorization_ref": "QA-FAKE", "do_decision_path": "decision.json", "do_decision_sha256": sha, "hourly_spread_samples": {str(h): 30 for h in (*range(22), 23)}}
    ok, _, errors = val._verify_cost_authority(cost, "m1", base_dir=data, trusted_authority_root=root)
    assert not ok, errors


@contextmanager
def mutate_partition(data, day, edit):
    manifest_path = data / "ticks" / "manifest.json"
    original_manifest = manifest_path.read_bytes()
    manifest = json.loads(original_manifest)
    rec = manifest["partitions"][day]
    path = data / rec["relative_path"]
    original = path.read_bytes()
    try:
        with path.open(encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            fields, rows = reader.fieldnames, list(reader)
        rows = edit(rows)
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        rec.update(sha256=digest(path), row_count=len(rows))
        write_json(manifest_path, manifest)
        yield
    finally:
        path.write_bytes(original)
        manifest_path.write_bytes(original_manifest)


@pytest.mark.xfail(strict=True, reason="QA-F01: unproven early close bypasses DEV coverage")
def test_unproven_early_close_cannot_bypass_dev_coverage(independent_data):
    data, kwargs = independent_data
    day = "2025-01-02"
    session = {**kwargs["session_authority"], "early_close_days": [day]}

    def remove_required_rows(rows):
        return [r for r in rows if not (12 <= int(r["utc_iso"][11:13]) < 17 or int(r["utc_iso"][11:13]) == 20)]

    with mutate_partition(data, day, remove_required_rows):
        result = val.validate_dataset(data, "ticks", **{**kwargs, "session_authority": session}, validation_mode="synthetic")
    assert result.verdict == "DATA_PARTIAL", (result.verdict, result.coverage_errors[:3], result.authority_errors[:3])


@pytest.mark.xfail(strict=True, reason="QA-F02: break ticks contaminate D1 ATR")
def test_outside_session_tick_cannot_change_warmup_atr(independent_data):
    data, kwargs = independent_data
    baseline = val.validate_dataset(data, "ticks", **kwargs, validation_mode="synthetic")

    def insert_break_tick(rows):
        # 17:30 New York is in the daily break. A price there cannot enter the next D1.
        instant = dt.datetime(2024, 12, 30, 17, 30, tzinfo=NY).astimezone(UTC)
        ms = str(int(instant.timestamp()) * 1000)
        rows.append({**rows[0], "raw_ts_ms": ms, "utc_ts_ms": ms, "utc_iso": instant.strftime("%Y-%m-%dT%H:%M:%S") + "Z", "bid": "9000", "ask": "9001", "last": "9000"})
        rows.sort(key=lambda r: int(r["utc_ts_ms"]))
        for i, row in enumerate(rows):
            row["seq_idx"] = str(i)
        return rows

    with mutate_partition(data, "2024-12-30", insert_break_tick):
        result = val.validate_dataset(data, "ticks", **kwargs, validation_mode="synthetic")
    assert result.verdict == "DATA_PARTIAL" or result.warmup_atr_d1_seed == pytest.approx(baseline.warmup_atr_d1_seed), (result.verdict, result.warmup_atr_d1_seed, baseline.warmup_atr_d1_seed)


@pytest.mark.xfail(strict=True, reason="QA-F03: cost evidence period is not checked")
def test_cost_evidence_must_cover_claimed_historical_period(independent_data, tmp_path):
    _, kwargs = independent_data
    cost = dict(kwargs["cost_authority"])
    evidence = {k: cost[k] for k in ("commission_usd", "fee_usd", "swap_long", "swap_short")}
    evidence.update(period="2026", effective_from_utc="2026-01-01T00:00:00Z", effective_to_utc="2027-01-01T00:00:00Z")
    cost["sha256"] = write_json(tmp_path / "cost.json", evidence)
    ok, _, errors = val._verify_cost_authority(cost, "ticks", base_dir=tmp_path)
    assert not ok, errors


@pytest.mark.xfail(strict=True, reason="QA-F04: fetch accounting is not checked by validator")
def test_manifest_fetch_accounting_must_reconcile(independent_data):
    data, kwargs = independent_data
    path = data / "ticks" / "manifest.json"
    original = path.read_bytes()
    try:
        manifest = json.loads(original)
        rec = manifest["partitions"]["2025-01-02"]
        rec.update(fetched_count=1, filtered_out_count=0, filter_reasons={})
        write_json(path, manifest)
        result = val.validate_dataset(data, "ticks", **kwargs, validation_mode="synthetic")
    finally:
        path.write_bytes(original)
    assert result.verdict == "DATA_PARTIAL", result.verdict


@pytest.mark.xfail(strict=True, reason="QA-F05: caller-controlled root can impersonate trusted authority")
def test_caller_supplied_root_cannot_authenticate_fabricated_broker_probe(independent_data, tmp_path):
    data, kwargs = independent_data
    manifest_path = data / "ticks" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    # A data producer can create a second directory and label it trusted.
    root = tmp_path / "producer-controlled-root"
    root.mkdir()
    probe = {"account_trade_mode": 0, "server": exp.EXPECTED_SERVER, "company": exp.EXPECTED_COMPANY,
             "currency": exp.EXPECTED_CURRENCY, "symbol": exp.EXPECTED_SYMBOL, "dataset_id": exp.DATASET_ID,
             "mode": "ticks", "acquisition_start_utc": "2024-07-01T00:00:00Z",
             "acquisition_end_utc": "2026-01-01T00:00:00Z", "manifest_sha256": digest(manifest_path),
             "partition_hashes": {k: v["sha256"] for k, v in manifest["partitions"].items() if v["status"] == "VERIFIED"}}
    sha = write_json(root / "probe.json", probe)
    result = val.validate_dataset(data, "ticks", **kwargs, trusted_authority_root=root,
                                  broker_probe_evidence={"probe_path": "probe.json", "sha256": sha})
    assert result.verdict == "DATA_PARTIAL", (result.verdict, result.readiness_scope)


@pytest.mark.xfail(strict=True, reason="QA-F06: M1 spread counts have no source evidence")
def test_m1_spread_requires_source_evidence_not_just_counts(independent_data, tmp_path):
    _, kwargs = independent_data
    data_root = tmp_path / "data"
    data_root.mkdir()
    cost = dict(kwargs["cost_authority"])
    costs = {k: cost[k] for k in ("commission_usd", "fee_usd", "swap_long", "swap_short")}
    cost["sha256"] = write_json(data_root / "cost.json", costs)
    root = tmp_path / "owner"
    root.mkdir()
    decision = {"decision_id": "QA-ONLY", "authorized_by": "DECISION_OWNER", "status": "APPROVED",
                "symbol": exp.EXPECTED_SYMBOL, "dataset_id": exp.DATASET_ID, "m1_fallback_authorized": True}
    cost.update(m1_fallback_authorized=True, m1_authorization_ref="QA-ONLY", do_decision_path="decision.json",
                do_decision_sha256=write_json(root / "decision.json", decision),
                hourly_spread_samples={str(h): 30 for h in (*range(22), 23)})
    ok, spread_ok, errors = val._verify_cost_authority(cost, "m1", base_dir=data_root, trusted_authority_root=root)
    assert not (ok and spread_ok), errors


def test_cli_synthetic_and_broker_without_probe(independent_data, tmp_path):
    data, kwargs = independent_data
    args = [sys.executable, "-B", str(Path(val.__file__)), "--data-dir", str(data), "--mode", "ticks",
            "--calendar-csv", str(kwargs["calendar_csv"])]
    for key in ("calendar_authority", "session_authority", "cost_authority", "symbol_spec_authority"):
        path = tmp_path / f"{key}.json"
        write_json(path, kwargs[key])
        args.extend(["--" + key.replace("_", "-") + "-json", str(path)])
    for mode, code, verdict in (("synthetic", 0, "SYNTHETIC_VALIDATED_TICKS"), ("broker", 1, "DATA_PARTIAL")):
        proc = subprocess.run(args + ["--validation-mode", mode], capture_output=True, text=True, check=False)
        assert proc.returncode == code, proc.stderr
        assert json.loads(proc.stdout)["verdict"] == verdict


def test_resume_conflict_preserves_snapshot(tmp_path, monkeypatch):
    class Client:
        def initialize(self):
            return True

        def shutdown(self):
            pass

    monkeypatch.setattr(exp, "verify_demo_environment", lambda *a, **kw: {"symbol": exp.EXPECTED_SYMBOL})
    folder = tmp_path / "ticks"
    folder.mkdir()
    manifest = folder / "manifest.json"
    before = b'{"metadata":{"dataset_id":"DIFFERENT"},"partitions":{}}'
    manifest.write_bytes(before)
    start = dt.datetime(2025, 1, 1, tzinfo=UTC)
    with pytest.raises(exp.ManifestIdentityError):
        exp.run_export(Client(), symbol=exp.EXPECTED_SYMBOL, mode="ticks", start_utc=start,
                       end_utc=start + dt.timedelta(days=1), out_dir=tmp_path)
    assert manifest.read_bytes() == before


@pytest.mark.parametrize("scheduled,known,expected", [
    ("2025-01-02T12:00:00Z", "2025-01-02T08:00:00Z", "VERIFIED"),
    ("2025-01-02T12:00:00Z", "2025-01-02T08:00:01Z", "BLOCKED_DATA_AUTHORITY"),
    ("2025-01-02T17:30:00Z", "2025-01-02T17:00:00Z", "VERIFIED"),
    ("2025-01-02T17:30:00Z", "2025-01-02T17:00:01Z", "BLOCKED_DATA_AUTHORITY"),
])
def test_pit_closed_decision_boundaries(independent_data, scheduled, known, expected):
    data, kwargs = independent_data
    calendar = kwargs["calendar_csv"]
    manifest = data / "ticks" / "manifest.json"
    old_cal, old_manifest = calendar.read_bytes(), manifest.read_bytes()
    try:
        with calendar.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        rows.append([scheduled, known, "USD", "HIGH"])
        with calendar.open("w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(rows)
        obj = json.loads(old_manifest)
        obj["metadata"]["authority_refs"]["calendar_sha256"] = digest(calendar)
        write_json(manifest, obj)
        authority = {**kwargs["calendar_authority"], "calendar_sha256": digest(calendar)}
        result = val.validate_dataset(data, "ticks", **{**kwargs, "calendar_authority": authority}, validation_mode="synthetic")
    finally:
        calendar.write_bytes(old_cal)
        manifest.write_bytes(old_manifest)
    assert result.calendar_status == expected
