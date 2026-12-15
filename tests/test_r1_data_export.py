from __future__ import annotations

import csv
import datetime as dt
import gzip
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

TOOLS_DIR = Path(__file__).resolve().parents[1] / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import r1_data_validator as val  # noqa: E402
import r1_mt5_data_export as exp  # noqa: E402

UTC = dt.timezone.utc


def _run_io_test_export(*args, **kwargs):
    # Isolate partition/resume I/O tests from the separately tested authority gate.
    from unittest.mock import patch
    refs = kwargs.get("authority_refs") or {}
    holidays = kwargs.get("verified_holidays") or set()
    with patch.object(exp, "_verify_export_authorities", return_value=(holidays, refs)):
        return exp.run_export(*args, **kwargs)


class FakeMT5:
    def __init__(
        self,
        *,
        trade_mode: int = 0,
        server: str = exp.EXPECTED_SERVER,
        company: str = exp.EXPECTED_COMPANY,
        currency: str = "USD",
        symbol_overrides: dict[str, Any] | None = None,
        tick_batches: list[Any] | None = None,
        rate_batches: list[Any] | None = None,
    ) -> None:
        self._trade_mode = trade_mode
        self._server = server
        self._company = company
        self._currency = currency
        self._symbol_overrides = dict(symbol_overrides or {})
        self._tick_batches = list(tick_batches or [])
        self._rate_batches = list(rate_batches or [])
        self.tick_calls: list[tuple[str, dt.datetime, dt.datetime, int]] = []
        self.rate_calls: list[tuple[str, int, dt.datetime, dt.datetime]] = []
        self._last_error = (1, "Success")

    def initialize(self) -> bool:
        return True

    def shutdown(self) -> None:
        return None

    def last_error(self) -> tuple[int, str]:
        return self._last_error

    def account_info(self):
        return SimpleNamespace(
            trade_mode=self._trade_mode,
            server=self._server,
            company=self._company,
            currency=self._currency,
        )

    def terminal_info(self):
        return SimpleNamespace(build=6380, connected=True, maxbars=0)

    def symbol_select(self, symbol: str, enable: bool) -> bool:
        return symbol == exp.EXPECTED_SYMBOL

    def symbol_info(self, symbol: str):
        attrs = {
            "name": symbol,
            "digits": 3,
            "point": 0.001,
            "trade_contract_size": 100.0,
            "volume_min": 0.001,
            "volume_step": 0.001,
            "volume_max": 30.0,
            "trade_stops_level": 35,
            "trade_calc_mode": 0,
            "swap_long": -6.51,
            "swap_short": 2.98,
        }
        attrs.update(self._symbol_overrides)
        return SimpleNamespace(**attrs)

    def copy_ticks_range(self, symbol: str, date_from: dt.datetime, date_to: dt.datetime, flags: int):
        self.tick_calls.append((symbol, date_from, date_to, flags))
        if not self._tick_batches:
            self._last_error = (1, "Success")
            return []
        nxt = self._tick_batches.pop(0)
        if nxt is None:
            self._last_error = (-1, "Terminal: Call failed")
            return None
        self._last_error = (1, "Success")
        return nxt

    def copy_rates_range(self, symbol: str, timeframe: int, date_from: dt.datetime, date_to: dt.datetime):
        self.rate_calls.append((symbol, timeframe, date_from, date_to))
        if not self._rate_batches:
            self._last_error = (1, "Success")
            return []
        nxt = self._rate_batches.pop(0)
        if nxt is None:
            self._last_error = (-1, "Terminal: Call failed")
            return None
        self._last_error = (1, "Success")
        return nxt


def _tick(utc_dt: dt.datetime, bid: float = 2650.10, ask: float = 2650.40, flags: int = 6) -> dict:
    utc_ms = exp.datetime_to_utc_ms(utc_dt)
    return {
        "time": utc_ms // 1000,
        "time_msc": utc_ms,
        "bid": bid,
        "ask": ask,
        "last": bid,
        "volume": 0,
        "volume_real": 0.0,
        "flags": flags,
    }


def _m1(utc_dt: dt.datetime, o: float = 2650.0, h: float = 2651.0, l: float = 2649.5, c: float = 2650.5) -> dict:
    utc_ms = exp.datetime_to_utc_ms(utc_dt)
    return {
        "time": utc_ms // 1000,
        "open": o,
        "high": h,
        "low": l,
        "close": c,
        "tick_volume": 42,
        "spread": 320,
        "real_volume": 0,
    }


def test_demo_only_guard_rejects_real_and_wrong_server():
    with pytest.raises(exp.DemoGuardError, match="non-DEMO"):
        exp.verify_demo_environment(FakeMT5(trade_mode=2))
    with pytest.raises(exp.DemoGuardError, match="Unexpected server"):
        exp.verify_demo_environment(FakeMT5(server="OANDA_Global-Live-1"))


def test_timestamp_conversion_winter_summer_and_november_fold():
    # Winter (Jan 15, 2025): UTC+2
    w_utc = dt.datetime(2025, 1, 15, 12, 0, tzinfo=UTC)
    w_utc_ms = int(w_utc.timestamp() * 1000)
    w_srv_ms = exp.utc_ms_to_server_epoch_ms(w_utc_ms)
    assert w_srv_ms - w_utc_ms == 2 * 3_600_000
    assert exp.server_epoch_ms_to_utc_ms(w_srv_ms) == (w_utc_ms, 2)

    # Summer (Jun 15, 2025): UTC+3
    s_utc = dt.datetime(2025, 6, 15, 12, 0, tzinfo=UTC)
    s_utc_ms = int(s_utc.timestamp() * 1000)
    s_srv_ms = exp.utc_ms_to_server_epoch_ms(s_utc_ms)
    assert s_srv_ms - s_utc_ms == 3 * 3_600_000
    assert exp.server_epoch_ms_to_utc_ms(s_srv_ms) == (s_utc_ms, 3)

    # November 2, 2025 DST fallback: 05:30Z (UTC+3 -> 08:30 srv) and 06:30Z (UTC+2 -> 08:30 srv)
    f1_utc = dt.datetime(2025, 11, 2, 5, 30, tzinfo=UTC)
    f2_utc = dt.datetime(2025, 11, 2, 6, 30, tzinfo=UTC)
    f1_ms = int(f1_utc.timestamp() * 1000)
    f2_ms = int(f2_utc.timestamp() * 1000)
    srv_fold = exp.utc_ms_to_server_epoch_ms(f1_ms)
    assert srv_fold == exp.utc_ms_to_server_epoch_ms(f2_ms)
    assert exp.server_epoch_ms_to_utc_ms(srv_fold, is_dst_fold=False) == (f1_ms, 3)
    assert exp.server_epoch_ms_to_utc_ms(srv_fold, is_dst_fold=True) == (f2_ms, 2)


def test_chunk_boundaries_half_open_and_duplicate_timestamps(tmp_path: Path):
    d0 = dt.datetime(2025, 1, 2, 0, 0, tzinfo=UTC)
    d1 = dt.datetime(2025, 1, 3, 0, 0, tzinfo=UTC)
    # Include an out-of-range tick at d1 (must be excluded by [d0, d1))
    # and two ticks with identical millisecond timestamp (both must be preserved).
    t_dup = dt.datetime(2025, 1, 2, 8, 0, 0, 123000, tzinfo=UTC)
    batch = [
        _tick(dt.datetime(2025, 1, 1, 23, 59, 59, tzinfo=UTC)),  # before start -> excluded
        _tick(t_dup, bid=2650.10, ask=2650.40),
        _tick(t_dup, bid=2650.15, ask=2650.45),
        _tick(d1),  # exact end -> excluded
    ]
    client = FakeMT5(tick_batches=[batch])
    manifest = _run_io_test_export(
        client,
        symbol=exp.EXPECTED_SYMBOL,
        mode="ticks",
        start_utc=d0,
        end_utc=d1,
        out_dir=tmp_path,
        min_free_bytes=1,
    )
    rec = manifest["partitions"]["2025-01-02"]
    assert rec["status"] == "VERIFIED"
    assert rec["row_count"] == 2
    fpath = tmp_path / rec["relative_path"]
    with gzip.open(fpath, "rt", encoding="utf-8") as f:
        lines = f.read().strip().splitlines()
    assert len(lines) == 3  # header + 2 duplicate-ts ticks


def test_retry_empty_resume_and_no_overwrite(tmp_path: Path):
    d0 = dt.datetime(2025, 1, 1, 0, 0, tzinfo=UTC)
    d2 = dt.datetime(2025, 1, 3, 0, 0, tzinfo=UTC)
    # Day 1 (2025-01-01): empty holiday ([])
    # Day 2 (2025-01-02): fails once (None), then succeeds on retry
    t_day2 = [_tick(dt.datetime(2025, 1, 2, 10, 0, tzinfo=UTC))]
    client = FakeMT5(tick_batches=[[], None, t_day2])
    manifest = _run_io_test_export(
        client,
        symbol=exp.EXPECTED_SYMBOL,
        mode="ticks",
        start_utc=d0,
        end_utc=d2,
        out_dir=tmp_path,
        max_retries=2,
        backoff_sec=0.0,
        min_free_bytes=1,
    )
    assert manifest["partitions"]["2025-01-01"]["status"] == "EMPTY_UNVERIFIED"
    assert manifest["partitions"]["2025-01-02"]["status"] == "VERIFIED"

    # Resume should skip already VERIFIED 2025-01-02 without calling copy_ticks_range for it.
    client2 = FakeMT5(tick_batches=[[]])
    _run_io_test_export(
        client2,
        symbol=exp.EXPECTED_SYMBOL,
        mode="ticks",
        start_utc=d0,
        end_utc=d2,
        out_dir=tmp_path,
        backoff_sec=0.0,
        min_free_bytes=1,
    )
    assert len(client2.tick_calls) == 1  # only 2025-01-01 (EMPTY_UNVERIFIED) re-checked

    # Tampering with verified file triggers PartitionOverwriteError on resume.
    fpath = tmp_path / manifest["partitions"]["2025-01-02"]["relative_path"]
    fpath.write_bytes(b"corrupted")
    with pytest.raises(exp.PartitionOverwriteError):
        _run_io_test_export(
            FakeMT5(),
            symbol=exp.EXPECTED_SYMBOL,
            mode="ticks",
            start_utc=d0,
            end_utc=d2,
            out_dir=tmp_path,
            backoff_sec=0.0,
            min_free_bytes=1,
        )


def test_retry_exhaustion_marks_failed(tmp_path: Path):
    d0 = dt.datetime(2025, 1, 2, 0, 0, tzinfo=UTC)
    d1 = dt.datetime(2025, 1, 3, 0, 0, tzinfo=UTC)
    client = FakeMT5(tick_batches=[None, None])
    manifest = _run_io_test_export(
        client,
        symbol=exp.EXPECTED_SYMBOL,
        mode="ticks",
        start_utc=d0,
        end_utc=d1,
        out_dir=tmp_path,
        max_retries=2,
        backoff_sec=0.0,
        min_free_bytes=1,
    )
    assert manifest["partitions"]["2025-01-02"]["status"] == "FAILED"


def test_validator_warmup_coverage_and_calendar_authority(tmp_path: Path):
    # Export 2 M1 bars in 2025-01-02 and check validator reports DATA_PARTIAL (missing warmup & 12 months)
    d0 = dt.datetime(2025, 1, 2, 0, 0, tzinfo=UTC)
    d1 = dt.datetime(2025, 1, 3, 0, 0, tzinfo=UTC)
    bars = [
        _m1(dt.datetime(2025, 1, 2, 7, 0, tzinfo=UTC)),
        _m1(dt.datetime(2025, 1, 2, 20, 0, tzinfo=UTC)),
    ]
    client = FakeMT5(rate_batches=[bars])
    _run_io_test_export(
        client,
        symbol=exp.EXPECTED_SYMBOL,
        mode="m1",
        start_utc=d0,
        end_utc=d1,
        out_dir=tmp_path,
        backoff_sec=0.0,
        min_free_bytes=1,
    )
    cal_csv = tmp_path / "cal.csv"
    cal_csv.write_text(
        "event_id,occurrence_id,event_name,currency,importance,utc_iso\n"
        "1,10,NFP,USD,HIGH,2025-01-10T13:30:00Z\n",
        encoding="utf-8",
    )
    rep = val.validate_dataset(tmp_path, "m1", calendar_csv=cal_csv, calendar_authority=None)
    assert rep.manifest_ok is True
    assert rep.total_rows == 2
    assert rep.dev_months_covered == 1
    assert rep.h2_window_days == 1
    assert rep.exit_20z_days == 1
    assert rep.calendar_status == "BLOCKED_DATA_AUTHORITY"
    assert rep.calendar_high_impact_usd == 1
    assert rep.verdict == "DATA_PARTIAL"


def test_f08_spring_forward_gap_rejected_and_validator_detects_double_offset(tmp_path: Path):
    assert exp.TIMESTAMP_BASIS == "PYTHON_MT5_UTC_EPOCH"
    assert exp.MQL5_SERVER_TIMESTAMP_BASIS == "MT5_SERVER_EPOCH_GD0_TZ_NY_CLOSE"

    # 2025-03-09 09:30 server time is inside US spring-forward gap (09:00-09:59 server on 2nd Sun Mar)
    gap_srv_ms = exp.datetime_to_utc_ms(dt.datetime(2025, 3, 9, 9, 30, tzinfo=UTC))
    assert exp.is_spring_forward_gap_server_ms(gap_srv_ms) is True
    with pytest.raises(ValueError, match="spring-forward"):
        exp.server_epoch_ms_to_utc_ms(gap_srv_ms)

    # Normal winter timestamp is not a gap
    normal_srv_ms = exp.datetime_to_utc_ms(dt.datetime(2025, 1, 2, 12, 0, tzinfo=UTC))
    assert exp.is_spring_forward_gap_server_ms(normal_srv_ms) is False

    # Export valid partition and check timestamp_basis in manifest metadata
    d0 = dt.datetime(2025, 1, 2, 0, 0, tzinfo=UTC)
    d1 = dt.datetime(2025, 1, 3, 0, 0, tzinfo=UTC)
    bars = [_m1(dt.datetime(2025, 1, 2, 10, 0, tzinfo=UTC))]
    manifest = _run_io_test_export(
        FakeMT5(rate_batches=[bars]),
        symbol=exp.EXPECTED_SYMBOL,
        mode="m1",
        start_utc=d0,
        end_utc=d1,
        out_dir=tmp_path,
        backoff_sec=0.0,
        min_free_bytes=1,
        compress=False,
    )
    assert manifest["metadata"]["timestamp_basis"] == exp.TIMESTAMP_BASIS
    rep_ok = val.validate_dataset(tmp_path, "m1")
    assert rep_ok.manifest_ok is True
    assert rep_ok.timestamp_errors == 0

    # Wrong/missing timestamp_basis in manifest["metadata"] -> manifest_ok is False
    manifest_path = tmp_path / "m1" / "manifest.json"
    bad_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    bad_manifest["metadata"]["timestamp_basis"] = "WRONG_BASIS"
    manifest_path.write_text(json.dumps(bad_manifest), encoding="utf-8")
    rep_bad_basis = val.validate_dataset(tmp_path, "m1")
    assert rep_bad_basis.manifest_ok is False
    assert any("timestamp_basis" in err for err in rep_bad_basis.manifest_errors)

    # Restore valid timestamp_basis, then introduce a double-offset row in CSV
    bad_manifest["metadata"]["timestamp_basis"] = exp.TIMESTAMP_BASIS
    csv_path = tmp_path / bad_manifest["partitions"]["2025-01-02"]["relative_path"]
    rows = csv_path.read_text(encoding="utf-8").splitlines()
    header, data_row = rows[0], rows[1].split(",")
    # Double-offset: shift utc_ts_ms by -2 hours while keeping raw_ts_s unchanged
    data_row[2] = str(int(data_row[2]) - 2 * 3_600_000)
    csv_path.write_text("\n".join([header, ",".join(data_row)]) + "\n", encoding="utf-8")
    bad_manifest["partitions"]["2025-01-02"]["sha256"] = exp.sha256_file(csv_path)
    manifest_path.write_text(json.dumps(bad_manifest), encoding="utf-8")

    rep_dbl = val.validate_dataset(tmp_path, "m1")
    assert rep_dbl.manifest_ok is True
    assert rep_dbl.timestamp_errors > 0
    assert rep_dbl.verdict == "DATA_PARTIAL"


def test_f08_november_fold_sparse_and_utc_iso_mismatch(tmp_path: Path):
    # Sparse November fold MQL5 server wall-time conversion: 06:30Z (offset=2) at 08:30 server time
    d0 = dt.datetime(2025, 11, 2, 0, 0, tzinfo=UTC)
    d1 = dt.datetime(2025, 11, 3, 0, 0, tzinfo=UTC)
    f2_utc = dt.datetime(2025, 11, 2, 6, 30, tzinfo=UTC)
    f2_ms = exp.datetime_to_utc_ms(f2_utc)
    srv_ms = exp.utc_ms_to_server_epoch_ms(f2_ms)
    assert exp.server_epoch_ms_to_utc_ms(srv_ms, is_dst_fold=True) == (f2_ms, 2)

    # Export a Python MT5 UTC-epoch tick, then verify valid UTC row passes and utc_iso mismatch fails
    _run_io_test_export(
        FakeMT5(tick_batches=[[_tick(dt.datetime(2025, 11, 2, 4, 0, tzinfo=UTC))]]),
        symbol=exp.EXPECTED_SYMBOL,
        mode="ticks",
        start_utc=d0,
        end_utc=d1,
        out_dir=tmp_path,
        backoff_sec=0.0,
        min_free_bytes=1,
        compress=False,
    )
    manifest_path = tmp_path / "ticks" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    csv_path = tmp_path / manifest["partitions"]["2025-11-02"]["relative_path"]

    # Valid Python MT5 UTC-epoch row (raw_ts_ms == utc_ts_ms, server_offset_h == 0)
    csv_path.write_text(
        "seq_idx,raw_ts_ms,utc_ts_ms,utc_iso,server_offset_h,bid,ask,last,volume,volume_real,flags\n"
        f"0,{f2_ms},{f2_ms},2025-11-02T06:30:00.000Z,0,2650.10,2650.40,2650.10,0,0.0,6\n",
        encoding="utf-8",
    )
    manifest["partitions"]["2025-11-02"]["sha256"] = exp.sha256_file(csv_path)
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    rep_fold = val.validate_dataset(tmp_path, "ticks")
    assert rep_fold.manifest_ok is True
    assert rep_fold.timestamp_errors == 0

    # Now corrupt utc_iso while keeping utc_ts_ms -> timestamp_errors > 0
    csv_path.write_text(
        "seq_idx,raw_ts_ms,utc_ts_ms,utc_iso,server_offset_h,bid,ask,last,volume,volume_real,flags\n"
        f"0,{f2_ms},{f2_ms},2025-11-02T05:30:00.000Z,0,2650.10,2650.40,2650.10,0,0.0,6\n",
        encoding="utf-8",
    )
    manifest["partitions"]["2025-11-02"]["sha256"] = exp.sha256_file(csv_path)
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    rep_iso_bad = val.validate_dataset(tmp_path, "ticks")
    assert rep_iso_bad.timestamp_errors > 0


def test_f09_api_error_empty_unverified_and_holiday_authority(tmp_path: Path, monkeypatch):
    class EmptyWithErrorMT5(FakeMT5):
        def copy_ticks_range(self, symbol: str, date_from: dt.datetime, date_to: dt.datetime, flags: int):
            self.tick_calls.append((symbol, date_from, date_to, flags))
            self._last_error = (-1, "Terminal: Call failed")
            return []

    # 1. Empty array [] with last_error != (1, "Success") must retry and mark FAILED
    err_dir = tmp_path / "err_empty"
    err_client = EmptyWithErrorMT5()
    manifest_err = _run_io_test_export(
        err_client,
        symbol=exp.EXPECTED_SYMBOL,
        mode="ticks",
        start_utc=dt.datetime(2025, 1, 2, 0, 0, tzinfo=UTC),
        end_utc=dt.datetime(2025, 1, 3, 0, 0, tzinfo=UTC),
        out_dir=err_dir,
        max_retries=2,
        backoff_sec=0.0,
        min_free_bytes=1,
    )
    assert len(err_client.tick_calls) == 2
    assert manifest_err["partitions"]["2025-01-02"]["status"] == "FAILED"

    # 2. Empty array [] with (1, "Success") on weekday without verified_holidays -> EMPTY_UNVERIFIED
    unver_dir = tmp_path / "unver_empty"
    manifest_unver = _run_io_test_export(
        FakeMT5(tick_batches=[[]]),
        symbol=exp.EXPECTED_SYMBOL,
        mode="ticks",
        start_utc=dt.datetime(2025, 1, 2, 0, 0, tzinfo=UTC),
        end_utc=dt.datetime(2025, 1, 3, 0, 0, tzinfo=UTC),
        out_dir=unver_dir,
        backoff_sec=0.0,
        min_free_bytes=1,
    )
    rec_unver = manifest_unver["partitions"]["2025-01-02"]
    assert rec_unver["status"] == "EMPTY_UNVERIFIED"
    assert rec_unver["error"] == "no_rows_without_holiday_authority"

    rep_unver = val.validate_dataset(unver_dir, "ticks")
    assert rep_unver.manifest_ok is False
    assert rep_unver.unverified_empty_partitions == 1
    assert not rep_unver.verdict.startswith("DATA_READY")

    # 3. Filtered-to-zero rows (fetched > 0, all outside [start_ms, end_ms)) -> EMPTY_UNVERIFIED
    oob_dir = tmp_path / "oob_empty"
    d_start = dt.datetime(2025, 1, 2, 0, 0, tzinfo=UTC)
    d_end = dt.datetime(2025, 1, 3, 0, 0, tzinfo=UTC)
    manifest_oob = _run_io_test_export(
        FakeMT5(tick_batches=[[_tick(d_end)]]),
        symbol=exp.EXPECTED_SYMBOL,
        mode="ticks",
        start_utc=d_start,
        end_utc=d_end,
        out_dir=oob_dir,
        backoff_sec=0.0,
        min_free_bytes=1,
    )
    rec_oob = manifest_oob["partitions"]["2025-01-02"]
    assert rec_oob["status"] == "EMPTY_UNVERIFIED"
    assert rec_oob["error"] == "all_fetched_rows_out_of_bounds"

    # 4. Weekday EMPTY_HOLIDAY requires session_authority["verified_holidays"] in validator
    hol_dir = tmp_path / "hol_auth"
    manifest_hol = _run_io_test_export(
        FakeMT5(tick_batches=[[]]),
        symbol=exp.EXPECTED_SYMBOL,
        mode="ticks",
        start_utc=dt.datetime(2025, 1, 1, 0, 0, tzinfo=UTC),
        end_utc=dt.datetime(2025, 1, 2, 0, 0, tzinfo=UTC),
        out_dir=hol_dir,
        backoff_sec=0.0,
        min_free_bytes=1,
        verified_holidays={"2025-01-01"},
    )
    assert manifest_hol["partitions"]["2025-01-01"]["status"] == "EMPTY_HOLIDAY"

    rep_no_auth = val.validate_dataset(hol_dir, "ticks")
    assert rep_no_auth.manifest_ok is False
    assert rep_no_auth.unverified_empty_partitions == 1

    sess_ev = hol_dir / "sess_ev.json"
    sess_ev.write_text(json.dumps({"source": "OANDA_SPEC", "symbol": exp.EXPECTED_SYMBOL,
        "server": exp.EXPECTED_SERVER, "verified_holidays": ["2025-01-01"]}), encoding="utf-8")
    monkeypatch.setattr(val, "REPO_APPROVED_SESSION_SHA256S", frozenset({exp.sha256_file(sess_ev)}))
    rep_with_auth = val.validate_dataset(
        hol_dir,
        "ticks",
        session_authority={
            "source": "OANDA_SPEC",
            "evidence_path": "sess_ev.json",
            "sha256": exp.sha256_file(sess_ev),
            "verified_holidays": ["2025-01-01"],
        },
    )
    assert rep_with_auth.manifest_ok is True
    assert rep_with_auth.unverified_empty_partitions == 0


def _write_ready_dataset(tmp_path: Path, mode: str, final_row_values: tuple[str, ...]) -> Path:
    """Create a minimal dataset where all conditions except the final row are DATA_READY."""
    part_dir = tmp_path / mode
    part_dir.mkdir(parents=True, exist_ok=True)
    csv_path = part_dir / "2024-09-15.csv"

    rows: list[str] = []
    if mode == "ticks":
        rows.append("seq_idx,raw_ts_ms,utc_ts_ms,utc_iso,server_offset_h,bid,ask,last,volume,volume_real,flags")
    else:
        rows.append("seq_idx,raw_ts_s,utc_ts_ms,utc_iso,server_offset_h,open,high,low,close,tick_volume,spread,real_volume")

    def _fmt_row(seq: int, utc_dt: dt.datetime, vals: tuple[str, ...]) -> str:
        utc_ms = exp.datetime_to_utc_ms(utc_dt)
        srv_ms = exp.utc_ms_to_server_epoch_ms(utc_ms)
        _, offset_h = exp.server_epoch_ms_to_utc_ms(srv_ms)
        utc_iso = utc_dt.strftime("%Y-%m-%dT%H:%M:%S.000Z")
        if mode == "ticks":
            bid_s, ask_s = vals
            return f"{seq},{srv_ms},{utc_ms},{utc_iso},{offset_h},{bid_s},{ask_s},{bid_s},0,0.0,6"
        o_s, h_s, l_s, c_s = vals
        return f"{seq},{srv_ms // 1000},{utc_ms},{utc_iso},{offset_h},{o_s},{h_s},{l_s},{c_s},42,320,0"

    good_vals = ("2650.10", "2650.40") if mode == "ticks" else ("2650.0", "2651.0", "2649.5", "2650.5")
    seq = 0
    # 102 days in late 2024, 2 rows/day (00:00Z & 00:15Z) -> >=101 D1 days and >=201 M15 buckets
    base_2024 = dt.datetime(2024, 9, 15, 0, 0, tzinfo=UTC)
    for d_idx in range(102):
        day_dt = base_2024 + dt.timedelta(days=d_idx)
        for m_off in (0, 15):
            rows.append(_fmt_row(seq, day_dt + dt.timedelta(minutes=m_off), good_vals))
            seq += 1

    # 12 months in 2025
    for month in range(1, 13):
        rows.append(_fmt_row(seq, dt.datetime(2025, month, 1, 12, 0, tzinfo=UTC), good_vals))
        seq += 1

    # Final target row under test
    rows.append(_fmt_row(seq, dt.datetime(2025, 12, 15, 12, 0, tzinfo=UTC), final_row_values))
    csv_path.write_text("\n".join(rows) + "\n", encoding="utf-8")

    manifest = {
        "metadata": {"timestamp_basis": exp.TIMESTAMP_BASIS},
        "partitions": {
            "2024-09-15": {
                "status": "VERIFIED",
                "relative_path": f"{mode}/2024-09-15.csv",
                "sha256": exp.sha256_file(csv_path),
                "start_utc": "2024-09-15T00:00:00Z",
                "end_utc": "2026-01-01T00:00:00Z",
            }
        },
    }
    (part_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    cal_csv = tmp_path / "cal.csv"
    cal_lines = ["event_id,occurrence_id,event_name,currency,importance,utc_iso"]
    cal_start = dt.datetime(2025, 1, 2, 13, 30, tzinfo=UTC)
    for i in range(260):
        c_dt = cal_start + dt.timedelta(days=i)
        cal_lines.append(f"{i},{i},Evt,USD,HIGH,{c_dt.strftime('%Y-%m-%dT%H:%M:%SZ')}")
    cal_csv.write_text("\n".join(cal_lines) + "\n", encoding="utf-8")
    return cal_csv


@pytest.mark.parametrize(
    "bid,ask,kind",
    [
        ("nan", "2650.40", "invalid"),
        ("2650.10", "nan", "invalid"),
        ("inf", "2650.40", "invalid"),
        ("-inf", "2650.40", "invalid"),
        ("0.0", "2650.40", "invalid"),
        ("-1.0", "2650.40", "invalid"),
        ("2650.10", "0.0", "invalid"),
        ("2650.10", "-1.0", "invalid"),
        ("bad", "2650.40", "invalid"),
        ("2650.10", "bad", "invalid"),
        ("2.0", "1.0", "neg_spread"),
    ],
)
def test_f10_blocks_nonfinite_nonpositive_and_negative_spread_quotes(
    tmp_path: Path, bid: str, ask: str, kind: str
):
    cal_csv = _write_ready_dataset(tmp_path, "ticks", (bid, ask))
    rep = val.validate_dataset(
        tmp_path,
        "ticks",
        calendar_csv=cal_csv,
        calendar_authority=_make_calendar_authority(cal_csv),
        cost_authority=_make_cost_authority(),
        symbol_spec_authority=_make_symbol_spec_authority(),
    )
    if kind == "invalid":
        assert rep.invalid_quotes > 0
    else:
        assert rep.negative_spreads > 0
    assert rep.verdict != "DATA_READY_REAL_TICKS"


@pytest.mark.parametrize(
    "ohlc",
    [
        ("nan", "2651.0", "2649.5", "2650.5"),
        ("2650.0", "inf", "2649.5", "2650.5"),
        ("2650.0", "2651.0", "-inf", "2650.5"),
        ("2650.0", "2651.0", "2649.5", "bad"),
        ("0.0", "2651.0", "2649.5", "2650.5"),
        ("2650.0", "2651.0", "-1.0", "2650.5"),
        ("2650.0", "2650.2", "2649.5", "2650.5"),
        ("2650.0", "2651.0", "2650.2", "2650.5"),
    ],
)
def test_f10_m1_blocks_nonfinite_nonpositive_and_invalid_ohlc(tmp_path: Path, ohlc: tuple[str, str, str, str]):
    cal_csv = _write_ready_dataset(tmp_path, "m1", ohlc)
    rep = val.validate_dataset(
        tmp_path,
        "m1",
        calendar_csv=cal_csv,
        calendar_authority=_make_calendar_authority(cal_csv),
        cost_authority=_make_cost_authority(),
        symbol_spec_authority=_make_symbol_spec_authority(),
    )
    assert rep.invalid_quotes > 0
    assert rep.verdict != "DATA_READY_M1_FALLBACK"


def _write_250d_usd_calendar(cal_csv: Path) -> Path:
    cal_lines = ["event_id,occurrence_id,event_name,currency,importance,utc_iso,known_at_utc"]
    cal_start = dt.datetime(2025, 1, 1, 13, 30, tzinfo=UTC)
    for i in range(365):
        c_dt = cal_start + dt.timedelta(days=i)
        ka_dt = c_dt - dt.timedelta(days=1)
        cal_lines.append(
            f"{i},{i},Evt,USD,HIGH,{c_dt.strftime('%Y-%m-%dT%H:%M:%SZ')},{ka_dt.strftime('%Y-%m-%dT%H:%M:%SZ')}"
        )
    cal_csv.write_text("\n".join(cal_lines) + "\n", encoding="utf-8")
    return cal_csv


def _format_csv_row(mode: str, seq: int, utc_dt: dt.datetime) -> str:
    utc_ms = exp.datetime_to_utc_ms(utc_dt)
    utc_iso = utc_dt.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    bid = 2650.10 + (0.50 if seq % 2 else 0.0)
    ask = bid + 0.30
    if mode == "ticks":
        return f"{seq},{utc_ms},{utc_ms},{utc_iso},0,{bid:.2f},{ask:.2f},{bid:.2f},0,0.0,6"
    return f"{seq},{utc_ms // 1000},{utc_ms},{utc_iso},0,2650.0,2651.0,2649.5,2650.5,42,320,0"


def _make_session_authority(root: Path | None = None, **overrides: Any) -> dict[str, Any]:
    sha = "b" * 64
    ev_path = "session_evidence.json"
    if root is not None:
        ev_file = root / ev_path
        ev_file.write_text(json.dumps({"source": "OANDA_Global-Demo-1_SPEC", "verified_holidays": []}), encoding="utf-8")
        sha = exp.sha256_file(ev_file)
    sess: dict[str, Any] = {
        "source": "OANDA_Global-Demo-1_SPEC",
        "evidence_path": ev_path,
        "sha256": sha,
        "verified_holidays": [],
    }
    sess.update(overrides)
    return sess


def _write_full_synthetic_dataset(
    root: Path,
    mode: str,
    *,
    drop_h2_on: dt.date | None = None,
    step_override: int | None = None,
) -> tuple[Path, Path]:
    """Generate complete [2024-07-01, 2026-01-01) partitions with real closed bars for positive/outage tests."""
    part_dir = root / mode
    part_dir.mkdir(parents=True, exist_ok=True)
    header = (
        "seq_idx,raw_ts_ms,utc_ts_ms,utc_iso,server_offset_h,bid,ask,last,volume,volume_real,flags"
        if mode == "ticks"
        else "seq_idx,raw_ts_s,utc_ts_ms,utc_iso,server_offset_h,open,high,low,close,tick_volume,spread,real_volume"
    )
    # Cover full 24/5 OANDA NY-close schedule:
    # - Saturday (weekday==5): EMPTY_HOLIDAY
    # - Sunday (weekday==6): opens 18:00 America/New_York (22:00Z EDT / 23:00Z EST)
    # - Mon..Thu: 00:00Z..23:59Z excluding [17:00 NY, 18:00 NY) rollover
    # - Friday: 00:00Z..17:00 NY close (21:00Z EDT / 22:00Z EST)
    step = step_override if step_override is not None else (1 if mode == "m1" else 5)
    partitions: dict[str, dict] = {}
    cur = dt.date(2024, 7, 1)
    end = dt.date(2026, 1, 1)
    while cur < end:
        part_id = cur.isoformat()
        next_day = cur + dt.timedelta(days=1)
        start_utc = f"{part_id}T00:00:00Z"
        end_utc = f"{next_day.isoformat()}T00:00:00Z"
        if cur.weekday() == 5:
            partitions[part_id] = {
                "mode": mode,
                "status": "EMPTY_HOLIDAY",
                "start_utc": start_utc,
                "end_utc": end_utc,
                "row_count": 0, "fetched_count": 0, "filtered_out_count": 0, "filter_reasons": {},
            }
        else:
            csv_path = part_dir / f"{part_id}.csv"
            rows = [header]
            seq = 0
            day_base = dt.datetime(cur.year, cur.month, cur.day, 0, 0, tzinfo=UTC)
            rollover_start_utc = dt.datetime.combine(cur, dt.time(17, 0), tzinfo=val.NY_TZ).astimezone(UTC)
            rollover_end_utc = dt.datetime.combine(cur, dt.time(18, 0), tzinfo=val.NY_TZ).astimezone(UTC)
            for mins in range(0, 24 * 60, step):
                row_dt = day_base + dt.timedelta(minutes=mins)
                if cur.weekday() == 6:
                    if row_dt < rollover_end_utc:
                        continue
                elif cur.weekday() == 4:
                    if row_dt >= rollover_start_utc:
                        continue
                else:
                    if rollover_start_utc <= row_dt < rollover_end_utc:
                        continue
                if drop_h2_on == cur and 7 <= row_dt.hour < 17:
                    continue
                rows.append(_format_csv_row(mode, seq, row_dt))
                seq += 1
            csv_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
            partitions[part_id] = {
                "mode": mode,
                "status": "VERIFIED",
                "relative_path": f"{mode}/{part_id}.csv",
                "sha256": exp.sha256_file(csv_path),
                "start_utc": start_utc,
                "end_utc": end_utc,
                "row_count": seq, "fetched_count": seq, "filtered_out_count": 0, "filter_reasons": {},
            }
        cur = next_day

    manifest = {
        "metadata": {
            "dataset_id": exp.DATASET_ID,
            "mode": mode,
            "requested_start_utc": "2024-07-01T00:00:00Z",
            "requested_end_utc": "2026-01-01T00:00:00Z",
            "timestamp_basis": exp.TIMESTAMP_BASIS,
            "timezone_authority": exp.TIMEZONE_AUTHORITY,
            "tz_mapping_hash": exp.TZ_MAPPING_HASH,
            "symbol_spec": {
                "symbol": exp.EXPECTED_SYMBOL,
                "server": exp.EXPECTED_SERVER,
                "company": exp.EXPECTED_COMPANY,
                "currency": exp.EXPECTED_CURRENCY,
            },
        },
        "partitions": partitions,
    }
    cal_csv = _write_250d_usd_calendar(root / "cal.csv")
    sess_a = _make_session_authority(root)
    spec_a = _make_symbol_spec_authority(root)
    cost_a = _make_cost_authority(root, trusted_root=root.parent / f"{root.name}_trusted")
    manifest["metadata"]["authority_refs"] = {
        "session_sha256": sess_a["sha256"],
        "calendar_sha256": exp.sha256_file(cal_csv),
        "cost_sha256": cost_a["sha256"],
        "symbol_spec_sha256": spec_a["sha256"],
    }
    (part_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return root, cal_csv


def test_f11_rejects_sparse_12_month_and_sparse_warmup_mocks(tmp_path: Path):
    # 1. 222-row combined false-positive mock:
    #    210 12h-spaced rows in 2024-H2 + 12 monthly 00:00Z rows in 2025 + missing partitions.
    sparse_dir = tmp_path / "sparse"
    part_dir = sparse_dir / "ticks"
    part_dir.mkdir(parents=True, exist_ok=True)
    csv_path = part_dir / "2024-09-15.csv"
    rows = ["seq_idx,raw_ts_ms,utc_ts_ms,utc_iso,server_offset_h,bid,ask,last,volume,volume_real,flags"]
    seq = 0
    base_2024 = dt.datetime(2024, 9, 15, 0, 0, tzinfo=UTC)
    for d_idx in range(105):
        day_dt = base_2024 + dt.timedelta(days=d_idx)
        for hr in (0, 12):
            rows.append(_format_csv_row("ticks", seq, day_dt + dt.timedelta(hours=hr)))
            seq += 1
    for month in range(1, 13):
        rows.append(_format_csv_row("ticks", seq, dt.datetime(2025, month, 1, 0, 0, tzinfo=UTC)))
        seq += 1
    assert seq == 222
    csv_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    manifest = {
        "metadata": {"timestamp_basis": exp.TIMESTAMP_BASIS},
        "partitions": {
            "2024-09-15": {
                "status": "VERIFIED",
                "relative_path": "ticks/2024-09-15.csv",
                "sha256": exp.sha256_file(csv_path),
                "start_utc": "2024-09-15T00:00:00Z",
                "end_utc": "2026-01-01T00:00:00Z",
            }
        },
    }
    (part_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    cal_csv = _write_250d_usd_calendar(sparse_dir / "cal.csv")

    rep_sparse = val.validate_dataset(
        sparse_dir,
        "ticks",
        calendar_csv=cal_csv,
        calendar_authority=_make_calendar_authority(cal_csv),
    )
    assert rep_sparse.verdict != "DATA_READY_REAL_TICKS"
    assert rep_sparse.missing_partitions > 0
    assert len(rep_sparse.coverage_errors) > 0
    assert rep_sparse.prev_close_ready is False
    assert rep_sparse.atr_d1_seed_ready is False

    # 2. Mid-session outage: drop H2 window on a trading weekday (2025-06-03)
    outage_dir, outage_cal = _write_full_synthetic_dataset(
        tmp_path / "outage",
        "ticks",
        drop_h2_on=dt.date(2025, 6, 3),
    )
    rep_outage = val.validate_dataset(
        outage_dir,
        "ticks",
        calendar_csv=outage_cal,
        calendar_authority=_make_calendar_authority(outage_cal),
    )
    assert len(rep_outage.coverage_errors) > 0
    assert not rep_outage.verdict.startswith("DATA_READY")


@pytest.mark.parametrize(
    "mode,expected_verdict",
    [
        ("ticks", "SYNTHETIC_VALIDATED_TICKS"),
        ("m1", "SYNTHETIC_VALIDATED_M1"),
    ],
)
def test_f11_positive_controls_full_synthetic_ticks_and_m1(tmp_path: Path, mode: str, expected_verdict: str, monkeypatch):
    data_dir, cal_csv = _write_full_synthetic_dataset(tmp_path / mode, mode)
    trusted_root = tmp_path / f"{mode}_trusted"
    cost = _make_cost_authority(data_dir, trusted_root=trusted_root)
    _approve_test_spread(cost, data_dir, trusted_root, monkeypatch)
    monkeypatch.setattr(val, "REPO_TRUSTED_AUTHORITY_ROOT", trusted_root)
    monkeypatch.setattr(val, "REPO_APPROVED_M1_DECISION_SHA256S", frozenset({cost["do_decision_sha256"]}))
    rep = val.validate_dataset(
        data_dir,
        mode,
        calendar_csv=cal_csv,
        calendar_authority=_make_calendar_authority(cal_csv),
        session_authority=_make_session_authority(data_dir),
        cost_authority=cost,
        symbol_spec_authority=_make_symbol_spec_authority(data_dir),
        trusted_authority_root=trusted_root,
        validation_mode="synthetic",
    )
    assert rep.missing_partitions == 0
    assert rep.extra_partitions == 0
    assert rep.coverage_errors == []
    assert rep.prev_close_ready is True
    assert rep.atr_d1_seed_ready is True
    assert rep.atr_m15_seed_ready is True
    assert rep.warmup_prev_close is not None and rep.warmup_prev_close > 0
    assert rep.warmup_atr_d1_seed is not None and rep.warmup_atr_d1_seed > 0
    assert rep.warmup_atr_m15_seed is not None and rep.warmup_atr_m15_seed > 0
    assert rep.warmup_ok is True
    assert rep.readiness_scope == "SYNTHETIC_ONLY"
    assert rep.verdict == expected_verdict


def _make_calendar_authority(
    cal_csv: Path,
    *,
    point_in_time_verified: Any = True,
    pit_method: str | None = "PRE_RELEASE_SCHEDULE",
    source: str | None = "mt5_calendar_pit_export",
    known_at_utc: str | None = "2024-12-31T23:59:59Z",
    verified_no_event_days: list[str] | int = (),
    sha_override: str | None = None,
) -> dict[str, Any]:
    manifest: dict[str, Any] = {
        "calendar_sha256": sha_override if sha_override is not None else exp.sha256_file(cal_csv),
        "point_in_time_verified": point_in_time_verified,
        "verified_no_event_days": list(verified_no_event_days)
        if isinstance(verified_no_event_days, (list, tuple, set))
        else verified_no_event_days,
    }
    if pit_method is not None:
        manifest["pit_method"] = pit_method
    if source is not None:
        manifest["source"] = source
    if known_at_utc is not None:
        manifest["known_at_utc"] = known_at_utc
    return manifest


def test_f12_calendar_pit_authority_rejects_eur_low_and_hash_mismatch(tmp_path: Path):
    # Base dataset (minimal M1 bar)
    d0 = dt.datetime(2025, 1, 2, 0, 0, tzinfo=UTC)
    d1 = dt.datetime(2025, 1, 3, 0, 0, tzinfo=UTC)
    bars = [_m1(dt.datetime(2025, 1, 2, 7, 0, tzinfo=UTC))]
    client = FakeMT5(rate_batches=[bars])
    _run_io_test_export(
        client,
        symbol=exp.EXPECTED_SYMBOL,
        mode="m1",
        start_utc=d0,
        end_utc=d1,
        out_dir=tmp_path,
        backoff_sec=0.0,
        min_free_bytes=1,
    )

    # 1. 250 days of EUR LOW events with valid calendar_authority MUST NOT yield VERIFIED
    eur_cal = tmp_path / "eur_low.csv"
    eur_lines = ["event_id,occurrence_id,event_name,currency,importance,utc_iso"]
    cal_start = dt.datetime(2025, 1, 2, 10, 0, tzinfo=UTC)
    for i in range(250):
        c_dt = cal_start + dt.timedelta(days=i)
        eur_lines.append(f"{i},{i},EurEvt,EUR,LOW,{c_dt.strftime('%Y-%m-%dT%H:%M:%SZ')}")
    eur_cal.write_text("\n".join(eur_lines) + "\n", encoding="utf-8")

    rep_eur = val.validate_dataset(
        tmp_path,
        "m1",
        calendar_csv=eur_cal,
        calendar_authority=_make_calendar_authority(eur_cal),
    )
    assert rep_eur.calendar_days_covered == 0
    assert rep_eur.calendar_high_impact_usd == 0
    assert rep_eur.calendar_status == "BLOCKED_DATA_AUTHORITY"

    # 2. Valid 250d USD calendar with invalid/missing calendar_authority variants MUST remain BLOCKED
    usd_cal = _write_250d_usd_calendar(tmp_path / "usd_250d.csv")

    # 2a. Missing calendar_authority
    rep_no_auth = val.validate_dataset(tmp_path, "m1", calendar_csv=usd_cal, calendar_authority=None)
    assert rep_no_auth.calendar_status == "BLOCKED_DATA_AUTHORITY"

    # 2b. Mismatched calendar_sha256
    rep_bad_sha = val.validate_dataset(
        tmp_path,
        "m1",
        calendar_csv=usd_cal,
        calendar_authority=_make_calendar_authority(usd_cal, sha_override="0" * 64),
    )
    assert rep_bad_sha.calendar_status == "BLOCKED_DATA_AUTHORITY"
    assert len(rep_bad_sha.manifest_errors) > 0

    # 2c. point_in_time_verified != True
    rep_not_pit = val.validate_dataset(
        tmp_path,
        "m1",
        calendar_csv=usd_cal,
        calendar_authority=_make_calendar_authority(usd_cal, point_in_time_verified=False),
    )
    assert rep_not_pit.calendar_status == "BLOCKED_DATA_AUTHORITY"

    # 2d. Missing known_at_utc
    rep_no_known = val.validate_dataset(
        tmp_path,
        "m1",
        calendar_csv=usd_cal,
        calendar_authority=_make_calendar_authority(usd_cal, known_at_utc=None),
    )
    assert rep_no_known.calendar_status == "BLOCKED_DATA_AUTHORITY"

    # 2e. Missing source
    rep_no_src = val.validate_dataset(
        tmp_path,
        "m1",
        calendar_csv=usd_cal,
        calendar_authority=_make_calendar_authority(usd_cal, source=""),
    )
    assert rep_no_src.calendar_status == "BLOCKED_DATA_AUTHORITY"

    # 3. Valid USD calendar + matching calendar_authority + verified_no_event_days -> VERIFIED (365 days)
    # Use 363 USD event days + 3 verified_no_event_days (1 overlapping, 2 new => 365 total)
    usd_363 = tmp_path / "usd_363d.csv"
    lines_363 = ["event_id,occurrence_id,event_name,currency,importance,utc_iso,known_at_utc"]
    cal_jan1 = dt.datetime(2025, 1, 1, 13, 30, tzinfo=UTC)
    for i in range(363):
        c_dt = cal_jan1 + dt.timedelta(days=i)
        ka_dt = c_dt - dt.timedelta(days=1)
        lines_363.append(
            f"{i},{i},Evt,USD,HIGH,{c_dt.strftime('%Y-%m-%dT%H:%M:%SZ')},{ka_dt.strftime('%Y-%m-%dT%H:%M:%SZ')}"
        )
    usd_363.write_text("\n".join(lines_363) + "\n", encoding="utf-8")

    no_ev_file = tmp_path / "no_event_ev.json"
    no_ev_file.write_text(json.dumps({"verified_no_event_days": ["2025-01-01", "2025-12-30", "2025-12-31"]}), encoding="utf-8")
    auth_ok = _make_calendar_authority(
        usd_363,
        verified_no_event_days=["2025-01-01", "2025-12-30", "2025-12-31"],
    )
    auth_ok["no_event_evidence_path"] = "no_event_ev.json"
    auth_ok["no_event_evidence_sha256"] = exp.sha256_file(no_ev_file)
    rep_ok = val.validate_dataset(
        tmp_path,
        "m1",
        calendar_csv=usd_363,
        calendar_authority=auth_ok,
    )
    assert rep_ok.calendar_days_covered == 365
    assert rep_ok.calendar_high_impact_usd == 363
    assert rep_ok.calendar_status == "VERIFIED"


def _make_symbol_spec_authority(root: Path | None = None, **overrides: Any) -> dict[str, Any]:
    sha = "c" * 64
    ev_path = "symbol_spec_evidence.json"
    if root is not None:
        ev_file = root / ev_path
        ev_file.write_text(json.dumps({"symbol": exp.EXPECTED_SYMBOL, "currency": exp.EXPECTED_CURRENCY,
            "server": exp.EXPECTED_SERVER, "period": "2025", "source": "OANDA_Global-Demo-1_SPEC_2025",
            "effective_from_utc": "2025-01-01T00:00:00Z", "effective_to_utc": "2026-01-01T00:00:00Z",
            **exp.EXPECTED_SYMBOL_SPEC}), encoding="utf-8")
        sha = exp.sha256_file(ev_file)
    spec: dict[str, Any] = {
        "period": "2025",
        "source": "OANDA_Global-Demo-1_SPEC_2025",
        "evidence_path": ev_path,
        "sha256": sha,
        "effective_from_utc": "2025-01-01T00:00:00Z",
        "effective_to_utc": "2026-01-01T00:00:00Z",
        "symbol": exp.EXPECTED_SYMBOL,
        "currency": "USD",
        "digits": 3,
        "point": 0.001,
        "contract_size": 100.0,
        "volume_min": 0.001,
        "volume_step": 0.001,
        "stops_level": 35,
        "calc_mode": 0,
    }
    spec.update(overrides)
    return spec


def _approve_test_spread(cost, data, root, monkeypatch):
    from test_r1_data_r7_independent_qa import bind_synthetic_spread
    path = data / cost["spread_table_path"]
    table = json.loads(path.read_text(encoding="utf8"))
    bind_synthetic_spread(table, root, monkeypatch)
    path.write_text(json.dumps(table, sort_keys=True), encoding="utf8")
    cost["spread_table_sha256"] = exp.sha256_file(path)


def _make_cost_authority(root: Path | None = None, *, trusted_root: Path | None = None, **overrides: Any) -> dict[str, Any]:
    sha = "d" * 64
    ev_path = "cost_evidence.json"
    do_sha = "e" * 64
    do_path = "do_m1_decision.json"
    sp_sha = "f" * 64
    sp_path = "spread_table.json"
    hourly_samples = overrides.get("hourly_spread_samples", {str(h): 30 for h in (*range(0, 22), 23)})
    if root is not None:
        ev_file = root / ev_path
        ev_file.write_text(json.dumps({"period": "2025", "symbol": exp.EXPECTED_SYMBOL, "currency": exp.EXPECTED_CURRENCY,
            "server": exp.EXPECTED_SERVER, "source": "OANDA_Global-Demo-1_COST_2025",
            "effective_from_utc": "2025-01-01T00:00:00Z", "effective_to_utc": "2026-01-01T00:00:00Z",
            "commission_usd": 0.0, "fee_usd": 0.0, "swap_long": -6.51, "swap_short": 2.98}), encoding="utf-8")
        sha = exp.sha256_file(ev_file)
        sp_file = root / sp_path
        spread = {"symbol": exp.EXPECTED_SYMBOL, "server": exp.EXPECTED_SERVER,
                  "source": "SYNTHETIC_TEST", "unit": "USD", "period": "2026-01..2026-10",
                  "hourly_spread_samples": hourly_samples,
                  "hourly_spread_medians": {h: 0.25 for h in hourly_samples},
                  "measurements": [
                      {"quote_id": f"{m}-{h}-{n}", "utc": f"2026-{m:02d}-02T{int(h):02d}:{n:02d}:00Z",
                       "bid": 2000.0, "ask": 2000.25}
                      for m in range(1, 11) for h, count in hourly_samples.items()
                      for n in range(count // 10)
                  ]}
        sp_file.write_text(json.dumps(spread), encoding="utf-8")
        sp_sha = exp.sha256_file(sp_file)
    if trusted_root is not None:
        trusted_root.mkdir(parents=True, exist_ok=True)
        do_file = trusted_root / do_path
        do_file.write_text(
            json.dumps({
                "decision_id": "R1-DO-M1-TEST",
                "authorized_by": "DECISION_OWNER",
                "status": "APPROVED",
                "dataset_id": exp.DATASET_ID,
                "m1_fallback_authorized": True,
                "symbol": exp.EXPECTED_SYMBOL,
            }),
            encoding="utf-8",
        )
        do_sha = exp.sha256_file(do_file)
    cost: dict[str, Any] = {
        "period": "2025",
        "source": "OANDA_Global-Demo-1_COST_2025",
        "evidence_path": ev_path,
        "sha256": sha,
        "effective_from_utc": "2025-01-01T00:00:00Z",
        "effective_to_utc": "2026-01-01T00:00:00Z",
        "commission_usd": 0.0,
        "fee_usd": 0.0,
        "swap_long": -6.51,
        "swap_short": 2.98,
        "commission_verified": True,
        "fee_verified": True,
        "swap_verified": True,
        "m1_fallback_authorized": True,
        "m1_authorization_ref": "R1-DO-M1-TEST",
        "do_decision_path": do_path,
        "do_decision_sha256": do_sha,
        "spread_table_path": sp_path,
        "spread_table_sha256": sp_sha,
        "hourly_spread_samples": hourly_samples,
    }
    cost.update(overrides)
    return cost


def test_f13_and_plan_f03_reject_wrong_currency_missing_cost_authority_and_insufficient_m1_spread(
    tmp_path: Path, monkeypatch,
):
    # 1. verify_demo_environment rejects currency != "USD" and mismatched symbol specs
    with pytest.raises(exp.DemoGuardError):
        exp.verify_demo_environment(FakeMT5(currency="EUR"))

    for field_name, bad_val in [
        ("trade_contract_size", 10.0),
        ("digits", 2),
        ("point", 0.01),
        ("trade_stops_level", 50),
        ("trade_calc_mode", 4),
    ]:
        with pytest.raises(exp.DemoGuardError):
            exp.verify_demo_environment(FakeMT5(symbol_overrides={field_name: bad_val}))

    # 2. validate_dataset blocks DATA_READY when cost_authority or symbol_spec_authority is missing/mismatched
    data_dir, cal_csv = _write_full_synthetic_dataset(tmp_path / "m1_full", "m1")
    cal_auth = _make_calendar_authority(cal_csv)

    rep_missing_auth = val.validate_dataset(
        data_dir,
        "m1",
        calendar_csv=cal_csv,
        calendar_authority=cal_auth,
    )
    assert rep_missing_auth.cost_authority_ok is False
    assert rep_missing_auth.symbol_spec_ok is False
    assert rep_missing_auth.verdict != "DATA_READY_M1_FALLBACK"

    rep_wrong_period = val.validate_dataset(
        data_dir,
        "m1",
        calendar_csv=cal_csv,
        calendar_authority=cal_auth,
        cost_authority=_make_cost_authority(period="2026"),
        symbol_spec_authority=_make_symbol_spec_authority(period="2026"),
    )
    assert rep_wrong_period.cost_authority_ok is False
    assert rep_wrong_period.symbol_spec_ok is False
    assert rep_wrong_period.verdict != "DATA_READY_M1_FALLBACK"

    # 3. M1 spread sufficiency: any active UTC hour (0..21, 23) with < 30 samples blocks DATA_READY_M1_FALLBACK
    insufficient_samples = {str(h): 30 for h in (*range(0, 22), 23)}
    insufficient_samples["14"] = 29
    low_root = tmp_path / "low_trusted"
    low_cost = _make_cost_authority(data_dir, trusted_root=low_root, hourly_spread_samples=insufficient_samples)
    _approve_test_spread(low_cost, data_dir, low_root, monkeypatch)
    monkeypatch.setattr(val, "REPO_TRUSTED_AUTHORITY_ROOT", low_root)
    monkeypatch.setattr(val, "REPO_APPROVED_M1_DECISION_SHA256S", frozenset({low_cost["do_decision_sha256"]}))
    rep_low_spread = val.validate_dataset(
        data_dir,
        "m1",
        calendar_csv=cal_csv,
        calendar_authority=cal_auth,
        cost_authority=low_cost,
        symbol_spec_authority=_make_symbol_spec_authority(),
    )
    assert rep_low_spread.m1_spread_ok is False
    assert "SPREAD_DATA_INSUFFICIENT" in rep_low_spread.authority_errors
    assert rep_low_spread.verdict != "DATA_READY_M1_FALLBACK"

    # 4. >= 30 samples on all active hours (0..21, 23) passes synthetic validation
    trusted_root = tmp_path / "m1_full_trusted"
    cost = _make_cost_authority(data_dir, trusted_root=trusted_root)
    _approve_test_spread(cost, data_dir, trusted_root, monkeypatch)
    monkeypatch.setattr(val, "REPO_TRUSTED_AUTHORITY_ROOT", trusted_root)
    monkeypatch.setattr(val, "REPO_APPROVED_M1_DECISION_SHA256S", frozenset({cost["do_decision_sha256"]}))
    rep_ok = val.validate_dataset(
        data_dir,
        "m1",
        calendar_csv=cal_csv,
        calendar_authority=cal_auth,
        session_authority=_make_session_authority(data_dir),
        cost_authority=cost,
        symbol_spec_authority=_make_symbol_spec_authority(data_dir),
        trusted_authority_root=trusted_root,
        validation_mode="synthetic",
    )
    assert rep_ok.cost_authority_ok is True
    assert rep_ok.symbol_spec_ok is True
    assert rep_ok.m1_spread_ok is True
    assert rep_ok.authority_errors == []
    assert rep_ok.verdict == "SYNTHETIC_VALIDATED_M1"


def test_f14_row_count_mismatch_rejected_even_with_valid_sha(tmp_path: Path):
    # 1. Validator rejects row_count mismatch even when SHA-256 matches
    data_dir, cal_csv = _write_full_synthetic_dataset(tmp_path / "ticks_full", "ticks")
    manifest_path = data_dir / "ticks" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    pid = "2024-07-01"
    csv_path = data_dir / manifest["partitions"][pid]["relative_path"]
    lines = csv_path.read_text(encoding="utf-8").splitlines()
    # Keep header + exactly 2 data rows on disk, update SHA-256 to match, but set row_count=1
    csv_path.write_text("\n".join(lines[:3]) + "\n", encoding="utf-8")
    manifest["partitions"][pid]["sha256"] = exp.sha256_file(csv_path)
    manifest["partitions"][pid]["row_count"] = 1
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    rep = val.validate_dataset(
        data_dir,
        "ticks",
        calendar_csv=cal_csv,
        calendar_authority=_make_calendar_authority(cal_csv),
        cost_authority=_make_cost_authority(),
        symbol_spec_authority=_make_symbol_spec_authority(),
    )
    assert rep.manifest_ok is False
    assert any("row_count mismatch" in err and pid in err for err in rep.manifest_errors)
    assert rep.verdict != "DATA_READY_REAL_TICKS"

    # 2. export_partition tracks fetched_count == filtered_out_count + row_count and readback
    c_start = dt.datetime(2025, 1, 2, 0, 0, tzinfo=UTC)
    c_end = dt.datetime(2025, 1, 3, 0, 0, tzinfo=UTC)
    out_of_bounds_tick = _tick(c_start - dt.timedelta(seconds=1))
    in_bounds_1 = _tick(c_start + dt.timedelta(hours=1))
    in_bounds_2 = _tick(c_start + dt.timedelta(hours=2))
    client = FakeMT5(tick_batches=[[out_of_bounds_tick, in_bounds_1, in_bounds_2]])
    exp_dir = tmp_path / "exp_f14"
    exp_manifest: dict = {"partitions": {}, "metadata": {}}

    rec = exp._export_partition(
        client,
        symbol=exp.EXPECTED_SYMBOL,
        mode="ticks",
        chunk_start=c_start,
        chunk_end=c_end,
        out_dir=exp_dir,
        manifest=exp_manifest,
        backoff_sec=0.0,
        min_free_bytes=0,
        compress=False,
    )
    assert rec.status == "VERIFIED"
    assert rec.row_count == 2
    assert rec.fetched_count == 3
    assert rec.filtered_out_count == 1
    assert rec.filter_reasons == {"out_of_bounds": 1}
    assert rec.fetched_count == rec.filtered_out_count + rec.row_count

    # Backward-compatible resume when legacy manifest entry lacks new optional fields
    for legacy_key in ("fetched_count", "filtered_out_count", "filter_reasons"):
        exp_manifest["partitions"][rec.partition_id].pop(legacy_key, None)
    resumed = exp._export_partition(
        client,
        symbol=exp.EXPECTED_SYMBOL,
        mode="ticks",
        chunk_start=c_start,
        chunk_end=c_end,
        out_dir=exp_dir,
        manifest=exp_manifest,
        backoff_sec=0.0,
        min_free_bytes=0,
        compress=False,
    )
    assert resumed.status == "VERIFIED"
    assert resumed.row_count == 2


def test_f15_resume_identity_conflict_does_not_mutate_manifest(tmp_path: Path):
    c_start = dt.datetime(2025, 1, 2, 0, 0, tzinfo=UTC)
    c_end = dt.datetime(2025, 1, 3, 0, 0, tzinfo=UTC)
    out_dir = tmp_path / "exp_f15"

    client = FakeMT5(tick_batches=[[_tick(c_start + dt.timedelta(hours=1))]])
    _run_io_test_export(
        client,
        symbol=exp.EXPECTED_SYMBOL,
        mode="ticks",
        start_utc=c_start,
        end_utc=c_end,
        out_dir=out_dir,
        backoff_sec=0.0,
        min_free_bytes=0,
        compress=False,
    )

    manifest_path = out_dir / "ticks" / "manifest.json"
    original_bytes = manifest_path.read_bytes()

    # 1. Conflicting requested_end_utc
    with pytest.raises(exp.ManifestIdentityError):
        _run_io_test_export(
            FakeMT5(),
            symbol=exp.EXPECTED_SYMBOL,
            mode="ticks",
            start_utc=c_start,
            end_utc=c_end + dt.timedelta(days=1),
            out_dir=out_dir,
            backoff_sec=0.0,
            min_free_bytes=0,
            compress=False,
        )
    assert manifest_path.read_bytes() == original_bytes

    # 2. Conflicting requested_start_utc
    with pytest.raises(exp.ManifestIdentityError):
        _run_io_test_export(
            FakeMT5(),
            symbol=exp.EXPECTED_SYMBOL,
            mode="ticks",
            start_utc=c_start - dt.timedelta(days=1),
            end_utc=c_end,
            out_dir=out_dir,
            backoff_sec=0.0,
            min_free_bytes=0,
            compress=False,
        )
    assert manifest_path.read_bytes() == original_bytes

    # 3. Conflicting symbol_spec (e.g. swap_long changed)
    with pytest.raises(exp.ManifestIdentityError):
        _run_io_test_export(
            FakeMT5(symbol_overrides={"swap_long": -9.99}),
            symbol=exp.EXPECTED_SYMBOL,
            mode="ticks",
            start_utc=c_start,
            end_utc=c_end,
            out_dir=out_dir,
            backoff_sec=0.0,
            min_free_bytes=0,
            compress=False,
        )
    assert manifest_path.read_bytes() == original_bytes

    # 4. Conflicting timezone_authority in existing manifest
    tampered = json.loads(original_bytes.decode("utf-8"))
    tampered["metadata"]["timezone_authority"] = "UTC_NAIVE"
    manifest_path.write_text(json.dumps(tampered), encoding="utf-8")
    tampered_bytes = manifest_path.read_bytes()
    with pytest.raises(exp.ManifestIdentityError):
        _run_io_test_export(
            FakeMT5(),
            symbol=exp.EXPECTED_SYMBOL,
            mode="ticks",
            start_utc=c_start,
            end_utc=c_end,
            out_dir=out_dir,
            backoff_sec=0.0,
            min_free_bytes=0,
            compress=False,
        )
    assert manifest_path.read_bytes() == tampered_bytes


def test_f16_and_plan_f01_f02_f04_hygiene(tmp_path: Path):
    repo_root = Path(__file__).resolve().parents[1]

    # 1. Static checks on tools/mql5/R1_ExportEconomicCalendar.mq5 (F16, PLAN-F01, PLAN-F02)
    mq5_path = repo_root / "tools" / "mql5" / "R1_ExportEconomicCalendar.mq5"
    mq5_text = mq5_path.read_text(encoding="utf-8")

    # raw_iso_server must NOT use FormatIsoUtc(srv_ts) (no 'Z' on server wall time)
    assert "FormatIsoUtc(srv_ts)" not in mq5_text
    assert "ServerOffsetHours(" in mq5_text
    assert "FormatIsoServer(" in mq5_text
    assert "FormatIsoServer(srv_ts" in mq5_text
    assert '"server_offset_h"' in mq5_text

    # Error & filter counters + FileWrite return check + reconciliation + INCOMPLETE guard
    for token in (
        "event_lookup_errors",
        "country_lookup_errors",
        "filtered_currency",
        "write_errors",
        "INCOMPLETE",
    ):
        assert token in mq5_text

    assert "FileWrite(handle," in mq5_text
    assert "== 0" in mq5_text or "<= 0" in mq5_text
    assert "written + filtered_currency + event_lookup_errors + country_lookup_errors + write_errors" in mq5_text

    # 2. .gitignore checks (PLAN-F04)
    res_gz = subprocess.run(
        ["git", "check-ignore", "-q", "example.csv.gz"],
        cwd=repo_root,
        check=False,
    )
    assert res_gz.returncode == 0

    for fixture_rel in ("tests/fixtures/sample.csv", "tests/fixtures/sample.csv.gz"):
        res_fix = subprocess.run(
            ["git", "check-ignore", "-q", fixture_rel],
            cwd=repo_root,
            check=False,
        )
        assert res_fix.returncode != 0

    # 3. Path traversal / safety checks (PLAN-F04)
    base_dir = tmp_path / "base"
    base_dir.mkdir(parents=True, exist_ok=True)
    for bad_rel in (
        "",
        "../escape.csv",
        "ticks/../../escape.csv",
        "/abs/path.csv",
        "C:/abs/path.csv",
        "C:\\abs\\path.csv",
    ):
        with pytest.raises(ValueError):
            exp.validate_safe_relative_path(bad_rel, base_dir)

    safe_p = exp.validate_safe_relative_path("ticks/2025-01-02.csv.gz", base_dir)
    assert safe_p == (base_dir.resolve() / "ticks" / "2025-01-02.csv.gz")

    # Validator rejects manifest relative_path with '..' traversal
    part_dir = tmp_path / "trav" / "ticks"
    part_dir.mkdir(parents=True, exist_ok=True)
    escape_csv = tmp_path / "escape.csv"
    escape_csv.write_text("seq_idx,raw_ts_ms,utc_ts_ms,utc_iso,server_offset_h,bid,ask,last,volume,volume_real,flags\n", encoding="utf-8")
    trav_manifest = {
        "metadata": {"timestamp_basis": exp.TIMESTAMP_BASIS},
        "partitions": {
            "2025-01-02": {
                "status": "VERIFIED",
                "relative_path": "../../escape.csv",
                "sha256": exp.sha256_file(escape_csv),
                "start_utc": "2025-01-02T00:00:00Z",
                "end_utc": "2025-01-03T00:00:00Z",
                "row_count": 0,
            }
        },
    }
    (part_dir / "manifest.json").write_text(json.dumps(trav_manifest), encoding="utf-8")
    rep_trav = val.validate_dataset(tmp_path / "trav", "ticks")
    assert rep_trav.manifest_ok is False
    assert any("2025-01-02" in err for err in rep_trav.manifest_errors)


def test_r2_f01_python_mt5_uses_true_utc_without_server_offset(tmp_path: Path):
    # Python MetaTrader5 API accepts and returns true UTC epochs; no +2h/+3h shift should occur.
    d0 = dt.datetime(2025, 1, 2, 0, 0, tzinfo=UTC)
    d1 = dt.datetime(2025, 1, 3, 0, 0, tzinfo=UTC)
    t_utc = dt.datetime(2025, 1, 2, 8, 30, 0, 250000, tzinfo=UTC)
    t_utc_ms = exp.datetime_to_utc_ms(t_utc)
    utc_tick = {
        "time": t_utc_ms // 1000,
        "time_msc": t_utc_ms,
        "bid": 2650.10,
        "ask": 2650.40,
        "last": 2650.10,
        "volume": 0,
        "volume_real": 0.0,
        "flags": 6,
    }
    client = FakeMT5(tick_batches=[[utc_tick]])
    manifest = _run_io_test_export(
        client,
        symbol=exp.EXPECTED_SYMBOL,
        mode="ticks",
        start_utc=d0,
        end_utc=d1,
        out_dir=tmp_path,
        backoff_sec=0.0,
        min_free_bytes=1,
    )
    assert client.tick_calls[0][1] == d0
    assert client.tick_calls[0][2] == d1
    assert manifest["metadata"]["timestamp_basis"] == "PYTHON_MT5_UTC_EPOCH"
    fpath = tmp_path / manifest["partitions"]["2025-01-02"]["relative_path"]
    with gzip.open(fpath, "rt", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1
    assert int(rows[0]["raw_ts_ms"]) == t_utc_ms
    assert int(rows[0]["utc_ts_ms"]) == t_utc_ms
    assert int(rows[0]["server_offset_h"]) == 0
    assert rows[0]["utc_iso"] == "2025-01-02T08:30:00.250Z"


def test_r2_f06_exporter_locks_symbol_to_xauusd_sml():
    with pytest.raises(exp.DemoGuardError, match="XAUUSD.sml"):
        exp.verify_demo_environment(FakeMT5(), expected_symbol="EURUSD")


def test_r2_f07_exporter_cli_returns_nonzero_on_empty_unverified(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    fake_mt5 = FakeMT5(tick_batches=[[]])
    monkeypatch.setitem(sys.modules, "MetaTrader5", fake_mt5)
    monkeypatch.setattr(exp, "DEFAULT_MIN_FREE_BYTES", 1)
    rc = exp.main([
        "--mode", "ticks",
        "--start-utc", "2025-01-02T00:00:00Z",
        "--end-utc", "2025-01-03T00:00:00Z",
        "--out-dir", str(tmp_path),
        "--backoff-sec", "0",
    ])
    assert rc == 2


def test_r2_f08_immutable_dataset_identity_mapping_hash_and_authority_refs_on_resume(tmp_path: Path):
    d0 = dt.datetime(2025, 1, 2, 0, 0, tzinfo=UTC)
    d1 = dt.datetime(2025, 1, 3, 0, 0, tzinfo=UTC)
    t_utc_ms = exp.datetime_to_utc_ms(dt.datetime(2025, 1, 2, 10, 0, tzinfo=UTC))
    tick = {"time": t_utc_ms // 1000, "time_msc": t_utc_ms, "bid": 2650.1, "ask": 2650.4, "last": 2650.1, "volume": 0, "volume_real": 0.0, "flags": 6}
    auth_refs = {"calendar_sha256": "abc123", "session_sha256": "def456"}
    manifest = _run_io_test_export(
        FakeMT5(tick_batches=[[tick]]),
        symbol=exp.EXPECTED_SYMBOL,
        mode="ticks",
        start_utc=d0,
        end_utc=d1,
        out_dir=tmp_path,
        backoff_sec=0.0,
        min_free_bytes=1,
        authority_refs=auth_refs,
    )
    meta = manifest["metadata"]
    assert meta["dataset_id"] == exp.DATASET_ID
    assert isinstance(meta["tz_mapping_hash"], str) and len(meta["tz_mapping_hash"]) == 64
    assert meta["authority_refs"] == auth_refs

    manifest_path = tmp_path / "ticks" / "manifest.json"
    before_bytes = manifest_path.read_bytes()

    with pytest.raises(exp.ManifestIdentityError, match="authority_refs"):
        _run_io_test_export(
            FakeMT5(),
            symbol=exp.EXPECTED_SYMBOL,
            mode="ticks",
            start_utc=d0,
            end_utc=d1,
            out_dir=tmp_path,
            backoff_sec=0.0,
            min_free_bytes=1,
            authority_refs={"calendar_sha256": "CHANGED", "session_sha256": "def456"},
        )
    assert manifest_path.read_bytes() == before_bytes


def test_r2_f05_rejects_identity_mismatch_partition_mode_overlap_and_extra_partitions(tmp_path: Path):
    # 1. Wrong metadata identity (symbol/server/mode/dataset_id/tz_mapping_hash) -> manifest_ok=False
    d = tmp_path / "id_bad"
    (d / "ticks").mkdir(parents=True, exist_ok=True)
    bad_meta = {
        "metadata": {
            "dataset_id": "WRONG_ID",
            "mode": "m1",
            "timestamp_basis": exp.TIMESTAMP_BASIS,
            "timezone_authority": "GD0_TZ_NY_CLOSE",
            "tz_mapping_hash": "wrong",
            "symbol_spec": {"symbol": "EURUSD", "server": "BAD", "company": "BAD", "currency": "EUR"},
        },
        "partitions": {},
    }
    (d / "ticks" / "manifest.json").write_text(json.dumps(bad_meta), encoding="utf-8")
    rep_id = val.validate_dataset(d, "ticks")
    assert rep_id.manifest_ok is False

    # 2. Extra partition outside [2024-07-01, 2026-01-01), wrong partition mode, wrong bounds, and overlap
    d2 = tmp_path / "part_bad"
    (d2 / "ticks").mkdir(parents=True, exist_ok=True)
    extra_manifest = {
        "metadata": {
            "dataset_id": exp.DATASET_ID,
            "mode": "ticks",
            "timestamp_basis": exp.TIMESTAMP_BASIS,
            "timezone_authority": exp.TIMEZONE_AUTHORITY,
            "tz_mapping_hash": exp.TZ_MAPPING_HASH,
            "symbol_spec": {"symbol": exp.EXPECTED_SYMBOL, "server": exp.EXPECTED_SERVER, "company": exp.EXPECTED_COMPANY, "currency": exp.EXPECTED_CURRENCY},
        },
        "partitions": {
            "2024-06-30": {
                "status": "EMPTY_HOLIDAY",
                "mode": "m1",
                "start_utc": "2024-06-30T00:00:00Z",
                "end_utc": "2024-07-01T00:00:00Z",
            },
            "2025-01-04": {
                "status": "EMPTY_HOLIDAY",
                "mode": "ticks",
                "start_utc": "2025-01-04T00:00:00Z",
                "end_utc": "2025-01-05T12:00:00Z",  # wrong end_utc and overlaps 2025-01-05
            },
            "2025-01-05": {
                "status": "EMPTY_HOLIDAY",
                "mode": "ticks",
                "start_utc": "2025-01-05T00:00:00Z",
                "end_utc": "2025-01-06T00:00:00Z",
            },
        },
    }
    (d2 / "ticks" / "manifest.json").write_text(json.dumps(extra_manifest), encoding="utf-8")
    rep_part = val.validate_dataset(d2, "ticks")
    assert rep_part.manifest_ok is False
    assert rep_part.extra_partitions == 1
    assert any("overlap" in e.lower() or "bounds" in e.lower() for e in rep_part.manifest_errors)


def test_r2_f07_validator_cli_accepts_session_authority_json(tmp_path: Path):
    sess_path = tmp_path / "session_auth.json"
    sess_path.write_text(json.dumps({"source": "OANDA_SPEC", "sha256": "a" * 64, "verified_holidays": ["2025-01-01"]}), encoding="utf-8")
    # Just verify CLI parses --session-authority-json without SystemExit(2)
    rc = val.main(["--data-dir", str(tmp_path), "--mode", "ticks", "--session-authority-json", str(sess_path)])
    assert rc == 1  # DATA_PARTIAL/missing manifest, but CLI accepted --session-authority-json


def test_r2_f02_rejects_15_row_per_day_sparse_coverage_and_computes_real_atr_seeds(tmp_path: Path):
    # A day with only 1 H1 M5 bar and 1 H2 M15 bar (like the old 15-row/day positive control) must fail R2-F02!
    d = tmp_path / "sparse_day"
    part_dir = d / "m1" / "2025-01"
    part_dir.mkdir(parents=True, exist_ok=True)
    # Build 1 day 2025-01-02 with only 3 rows (1 in H1, 1 in H2, 1 in 20Z)
    fpath = part_dir / "XAUUSD_sml_m1_2025-01-02.csv"
    rows = []
    for seq, hr in enumerate((0, 7, 20)):
        ts_dt = dt.datetime(2025, 1, 2, hr, 0, tzinfo=UTC)
        ms = exp.datetime_to_utc_ms(ts_dt)
        rows.append(f"{seq},{ms // 1000},{ms},{ts_dt.strftime('%Y-%m-%dT%H:%M:%S.000Z')},0,2650.0,2651.0,2649.5,2650.5,42,320,0\n")
    fpath.write_text(
        "seq_idx,raw_ts_s,utc_ts_ms,utc_iso,server_offset_h,open,high,low,close,tick_volume,spread_pts,real_volume\n"
        + "".join(rows),
        encoding="utf-8",
    )
    manifest = {
        "metadata": {
            "dataset_id": exp.DATASET_ID,
            "mode": "m1",
            "timestamp_basis": exp.TIMESTAMP_BASIS,
            "timezone_authority": exp.TIMEZONE_AUTHORITY,
            "tz_mapping_hash": exp.TZ_MAPPING_HASH,
            "symbol_spec": {"symbol": exp.EXPECTED_SYMBOL, "server": exp.EXPECTED_SERVER, "company": exp.EXPECTED_COMPANY, "currency": exp.EXPECTED_CURRENCY},
        },
        "partitions": {
            "2025-01-02": {
                "partition_id": "2025-01-02",
                "mode": "m1",
                "start_utc": "2025-01-02T00:00:00Z",
                "end_utc": "2025-01-03T00:00:00Z",
                "status": "VERIFIED",
                "row_count": 3,
                "sha256": exp.sha256_file(fpath),
                "relative_path": "m1/2025-01/XAUUSD_sml_m1_2025-01-02.csv",
            }
        },
    }
    (d / "m1" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    rep = val.validate_dataset(d, "m1")
    assert any("H1" in e and "84" in e or "96" in e for e in rep.coverage_errors)
    assert any("H2" in e and "40" in e for e in rep.coverage_errors)
    assert rep.warmup_atr_d1_seed is None
    assert rep.warmup_atr_m15_seed is None


def test_r2_f03_calendar_pit_rejects_retrospective_known_at_bare_int_no_event_and_boolean_only(tmp_path: Path):
    cal_csv = tmp_path / "cal.csv"
    lines = ["event_id,occurrence_id,event_name,currency,importance,utc_iso,known_at_utc\n"]
    for i in range(250):
        day = dt.date(2025, 1, 1) + dt.timedelta(days=i)
        lines.append(f"{i+1},{i+100},NFP,USD,HIGH,{day.isoformat()}T13:30:00Z,{day.isoformat()}T00:00:00Z\n")
    cal_csv.write_text("".join(lines), encoding="utf-8")
    sha = exp.sha256_file(cal_csv)

    # 1. Bare integer verified_no_event_days (no date list) must be rejected
    ok1, _, errs1 = val._verify_calendar_authority(
        {"point_in_time_verified": True, "source": "MQL5", "known_at_utc": "2024-12-31T00:00:00Z", "calendar_sha256": sha, "pit_method": "PRE_RELEASE_SCHEDULE", "verified_no_event_days": 115},
        cal_csv,
        set(),
    )
    assert ok1 is False and any("verified_no_event_days" in e for e in errs1)

    # 2. Retrospective known_at_utc (> DEV_START or > event time) must be rejected
    ok2, _, errs2 = val._verify_calendar_authority(
        {"point_in_time_verified": True, "source": "MQL5", "known_at_utc": "2026-12-14T00:00:00Z", "calendar_sha256": sha, "pit_method": "PRE_RELEASE_SCHEDULE", "verified_no_event_days": []},
        cal_csv,
        set(),
    )
    assert ok2 is False and any("retrospective" in e.lower() or "known_at_utc" in e for e in errs2)

    # 3. Boolean-only without pit_method/evidence_ref must be rejected
    ok3, _, errs3 = val._verify_calendar_authority(
        {"point_in_time_verified": True, "source": "MQL5", "known_at_utc": "2024-12-31T00:00:00Z", "calendar_sha256": sha, "verified_no_event_days": []},
        cal_csv,
        set(),
    )
    assert ok3 is False and any("pit_method" in e or "evidence" in e for e in errs3)


def test_r2_f04_cost_and_spec_require_real_values_provenance_hash_effective_period_and_m1_auth():
    # Missing provenance, sha256, effective period, or real cost values must fail
    ok_spec, errs_spec = val._verify_symbol_spec_authority({
        "period": "2025",
        "symbol": exp.EXPECTED_SYMBOL,
        "currency": exp.EXPECTED_CURRENCY,
        **exp.EXPECTED_SYMBOL_SPEC,
    })
    assert ok_spec is False and any("source" in e or "sha256" in e or "effective" in e for e in errs_spec)

    ok_cost, _, errs_cost = val._verify_cost_authority({"period": "2025", "verified": True}, "ticks")
    assert ok_cost is False and any("commission_usd" in e or "source" in e or "sha256" in e for e in errs_cost)

    # M1 mode without m1_fallback_authorized=True + m1_authorization_ref must fail even if hourly samples >= 30
    ok_m1, _, errs_m1 = val._verify_cost_authority(
        {
            "period": "2025",
            "verified": True,
            "source": "OANDA_HIST",
            "sha256": "a" * 64,
            "effective_from_utc": "2025-01-01T00:00:00Z",
            "effective_to_utc": "2026-01-01T00:00:00Z",
            "commission_usd": 0.0,
            "fee_usd": 0.0,
            "swap_long": -6.51,
            "swap_short": 2.98,
            "hourly_spread_samples": {str(h): 30 for h in (*range(0, 22), 23)},
        },
        "m1",
    )
    assert ok_m1 is False and any("m1_fallback_authorized" in e or "m1_authorization_ref" in e for e in errs_m1)


def test_r2_f06_mql5_calendar_company_currency_guard_and_dst_ambiguity():
    mq5_path = Path(__file__).resolve().parents[1] / "tools" / "mql5" / "R1_ExportEconomicCalendar.mq5"
    mq5_text = mq5_path.read_text(encoding="utf-8")
    assert "ACCOUNT_COMPANY" in mq5_text
    assert "OANDA Global Markets Limited" in mq5_text
    assert "ACCOUNT_CURRENCY" in mq5_text
    assert "DST_FOLD_AMBIGUOUS" in mq5_text
    assert "DST_SPRING_FORWARD_GAP" in mq5_text
    assert "dst_status" in mq5_text
    assert "dst_gap_errors" in mq5_text


def test_r3_f01_m1_mode_rejects_5min_sparse_bars_missing_minutes(tmp_path: Path):
    # A 5-minute grid has 96 H1 Asian M5 buckets and 40 H2 M15 buckets,
    # but in mode="m1" it is missing 80% of 1-minute bars and MUST fail M1 completeness.
    data_dir, cal_csv = _write_full_synthetic_dataset(tmp_path / "m1_5min", "m1", step_override=5)
    rep = val.validate_dataset(
        data_dir,
        "m1",
        calendar_csv=cal_csv,
        calendar_authority=_make_calendar_authority(cal_csv),
        session_authority=_make_session_authority(),
        cost_authority=_make_cost_authority(),
        symbol_spec_authority=_make_symbol_spec_authority(),
    )
    assert any("M1" in e and ("420" in e or "480" in e or "600" in e or "180" in e) for e in rep.coverage_errors)
    assert rep.verdict != "DATA_READY_M1_FALLBACK"


def test_r3_f02_warmup_requires_all_expected_sessions_and_latest_prev_close(tmp_path: Path):
    # Remove 2024-12-31 (Tuesday, non-holiday) rows -> >101 earlier D1 bars exist,
    # but prevClose immediately before 2025-01-01Z is missing!
    data_dir, cal_csv = _write_full_synthetic_dataset(tmp_path / "wu_gap", "ticks")
    manifest_path = data_dir / "ticks" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    p_dec31 = data_dir / manifest["partitions"]["2024-12-31"]["relative_path"]
    p_dec31.unlink()
    manifest["partitions"]["2024-12-31"] = {
        "mode": "ticks",
        "status": "EMPTY_HOLIDAY",
        "start_utc": "2024-12-31T00:00:00Z",
        "end_utc": "2025-01-01T00:00:00Z",
        "row_count": 0,
    }
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    # Even if 2024-12-31 wasn't a verified holiday, or if warm-up session is missing:
    rep = val.validate_dataset(
        data_dir,
        "ticks",
        calendar_csv=cal_csv,
        calendar_authority=_make_calendar_authority(cal_csv),
        session_authority=_make_session_authority(),
        cost_authority=_make_cost_authority(),
        symbol_spec_authority=_make_symbol_spec_authority(),
    )
    assert rep.unverified_empty_partitions > 0 or len(rep.coverage_errors) > 0
    assert rep.verdict != "DATA_READY_REAL_TICKS"

    # Also test: if 2024-12-30 (Monday) has only 1 row (incomplete D1), warmup_d1_missing / coverage_errors must flag it
    p_dec30 = data_dir / manifest["partitions"]["2024-12-30"]["relative_path"]
    lines = p_dec30.read_text(encoding="utf-8").splitlines()
    p_dec30.write_text("\n".join(lines[:2]) + "\n", encoding="utf-8")
    manifest["partitions"]["2024-12-30"]["row_count"] = 1
    manifest["partitions"]["2024-12-30"]["sha256"] = exp.sha256_file(p_dec30)
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    rep2 = val.validate_dataset(
        data_dir,
        "ticks",
        calendar_csv=cal_csv,
        calendar_authority=_make_calendar_authority(cal_csv),
        session_authority=_make_session_authority(),
        cost_authority=_make_cost_authority(),
        symbol_spec_authority=_make_symbol_spec_authority(),
    )
    assert any("2024-12-30" in e for e in rep2.coverage_errors)
    assert rep2.verdict != "DATA_READY_REAL_TICKS"


def test_r3_f03_calendar_rejects_missing_row_known_at_unbacked_no_event_and_partial_year(tmp_path: Path):
    # 1. Missing known_at_utc on a USD event row in calendar_csv must fail PIT verification!
    cal_missing_ka = tmp_path / "cal_missing_ka.csv"
    lines = ["event_id,occurrence_id,event_name,currency,importance,utc_iso\n"]
    for i in range(365):
        day = dt.date(2025, 1, 1) + dt.timedelta(days=i)
        lines.append(f"{i+1},{i+100},NFP,USD,HIGH,{day.isoformat()}T13:30:00Z\n")
    cal_missing_ka.write_text("".join(lines), encoding="utf-8")

    # Minimal dataset to run calendar check
    d = tmp_path / "ds"
    (d / "ticks").mkdir(parents=True, exist_ok=True)
    (d / "ticks" / "manifest.json").write_text(json.dumps({"metadata": {}, "partitions": {}}), encoding="utf-8")
    cal_auth = {
        "calendar_sha256": exp.sha256_file(cal_missing_ka),
        "point_in_time_verified": True,
        "pit_method": "PRE_RELEASE_SCHEDULE",
        "source": "mt5_cal",
        "known_at_utc": "2024-12-31T23:59:59Z",
        "verified_no_event_days": [],
    }
    rep1 = val.validate_dataset(d, "ticks", calendar_csv=cal_missing_ka, calendar_authority=cal_auth)
    assert rep1.calendar_status == "BLOCKED_DATA_AUTHORITY"
    assert any("known_at_utc" in e for e in rep1.manifest_errors)

    # 2. verified_no_event_days without no_event_evidence_sha256 / file must fail
    cal_250 = tmp_path / "cal_250.csv"
    lines2 = ["event_id,occurrence_id,event_name,currency,importance,utc_iso,known_at_utc\n"]
    for i in range(250):
        day = dt.date(2025, 1, 1) + dt.timedelta(days=i)
        lines2.append(f"{i+1},{i+100},NFP,USD,HIGH,{day.isoformat()}T13:30:00Z,{day.isoformat()}T00:00:00Z\n")
    cal_250.write_text("".join(lines2), encoding="utf-8")
    no_ev_days = [(dt.date(2025, 1, 1) + dt.timedelta(days=i)).isoformat() for i in range(250, 365)]
    ok2, _, errs2 = val._verify_calendar_authority(
        {
            "calendar_sha256": exp.sha256_file(cal_250),
            "point_in_time_verified": True,
            "pit_method": "PRE_RELEASE_SCHEDULE",
            "source": "mt5_cal",
            "known_at_utc": "2024-12-31T23:59:59Z",
            "verified_no_event_days": no_ev_days,
        },
        cal_250,
        set(),
    )
    assert ok2 is False and any("no_event" in e for e in errs2)


def test_r3_f04_authority_hashes_verified_against_evidence_files_and_do_decision_for_m1(tmp_path: Path):
    # Dummy 64-char hex hash without matching evidence file on disk must fail!
    ok_spec, errs_spec = val._verify_symbol_spec_authority(
        {
            "period": "2025",
            "source": "OANDA_SPEC",
            "sha256": "c" * 64,
            "effective_from_utc": "2025-01-01T00:00:00Z",
            "effective_to_utc": "2026-01-01T00:00:00Z",
            "symbol": exp.EXPECTED_SYMBOL,
            "currency": "USD",
            **exp.EXPECTED_SYMBOL_SPEC,
        },
        base_dir=tmp_path,
    )
    assert ok_spec is False and any("evidence_path" in e or "sha256" in e for e in errs_spec)

    # M1 authorization with dummy string "R1-DO-M1-TEST" and no DO decision file/hash must fail!
    ev_file = tmp_path / "cost_ev.json"
    ev_file.write_text('{"commission_usd": 0.0}', encoding="utf-8")
    ok_m1, _, errs_m1 = val._verify_cost_authority(
        {
            "period": "2025",
            "source": "OANDA_COST",
            "evidence_path": "cost_ev.json",
            "sha256": exp.sha256_file(ev_file),
            "effective_from_utc": "2025-01-01T00:00:00Z",
            "effective_to_utc": "2026-01-01T00:00:00Z",
            "commission_usd": 0.0,
            "fee_usd": 0.0,
            "swap_long": -6.51,
            "swap_short": 2.98,
            "verified": True,
            "m1_fallback_authorized": True,
            "m1_authorization_ref": "R1-DO-M1-TEST",
            "hourly_spread_samples": {str(h): 30 for h in (*range(0, 22), 23)},
        },
        "m1",
        base_dir=tmp_path,
    )
    assert ok_m1 is False and any("do_decision" in e or "trusted" in e for e in errs_m1)


def test_r3_f05_mql5_calendar_fails_closed_on_unresolved_dst_ambiguity():
    mq5_path = Path(__file__).resolve().parents[1] / "tools" / "mql5" / "R1_ExportEconomicCalendar.mq5"
    mq5_text = mq5_path.read_text(encoding="utf-8")
    assert "dst_ambiguity_errors" in mq5_text
    assert "dst_ambiguity_errors > 0" in mq5_text


def test_r3_f06_binds_requested_bounds_authority_refs_and_readiness_scope(tmp_path: Path):
    # 1. Manifest with wrong requested_start_utc/end_utc or mismatched authority_refs must fail manifest_ok
    d = tmp_path / "bind_bad"
    (d / "ticks").mkdir(parents=True, exist_ok=True)
    ev_sess = d / "sess_ev.json"
    ev_sess.write_text('{"verified": true}', encoding="utf-8")
    bad_meta = {
        "dataset_id": exp.DATASET_ID,
        "mode": "ticks",
        "requested_start_utc": "2025-01-01T00:00:00Z",  # missing 2024-H2 warm-up!
        "requested_end_utc": "2026-01-01T00:00:00Z",
        "timestamp_basis": exp.TIMESTAMP_BASIS,
        "timezone_authority": exp.TIMEZONE_AUTHORITY,
        "tz_mapping_hash": exp.TZ_MAPPING_HASH,
        "symbol_spec": {
            "symbol": exp.EXPECTED_SYMBOL,
            "server": exp.EXPECTED_SERVER,
            "company": exp.EXPECTED_COMPANY,
            "currency": exp.EXPECTED_CURRENCY,
        },
        "authority_refs": {"session_sha256": "0" * 64},
    }
    (d / "ticks" / "manifest.json").write_text(json.dumps({"metadata": bad_meta, "partitions": {}}), encoding="utf-8")
    sess_auth = {"source": "OANDA", "evidence_path": "sess_ev.json", "sha256": exp.sha256_file(ev_sess), "verified_holidays": []}
    rep = val.validate_dataset(d, "ticks", session_authority=sess_auth)
    assert rep.manifest_ok is False
    assert any("requested_start_utc" in e or "authority_refs" in e for e in rep.manifest_errors + rep.coverage_errors)
    assert rep.readiness_scope == "SYNTHETIC_OR_UNVERIFIED_PROVENANCE"


def test_r4_f01_synthetic_cannot_self_declare_broker_provenance(tmp_path: Path):
    # Adversarial: self-declaring provenance_tier="BROKER_REAL" on synthetic JSONs must NOT
    # elevate readiness_scope to BROKER_EVIDENCE_VERIFIED or return DATA_READY_REAL_TICKS.
    data_dir, cal_csv = _write_full_synthetic_dataset(tmp_path / "adv_ticks", "ticks")
    cal_auth = _make_calendar_authority(cal_csv)
    cal_auth["provenance_tier"] = "BROKER_REAL"
    sess_auth = _make_session_authority(data_dir)
    sess_auth["provenance_tier"] = "BROKER_REAL"
    cost_auth = _make_cost_authority(data_dir)
    cost_auth["provenance_tier"] = "BROKER_REAL"
    spec_auth = _make_symbol_spec_authority(data_dir)
    spec_auth["provenance_tier"] = "BROKER_REAL"

    rep = val.validate_dataset(
        data_dir,
        "ticks",
        calendar_csv=cal_csv,
        calendar_authority=cal_auth,
        session_authority=sess_auth,
        cost_authority=cost_auth,
        symbol_spec_authority=spec_auth,
    )
    assert rep.readiness_scope != "BROKER_EVIDENCE_VERIFIED"
    assert rep.verdict != "DATA_READY_REAL_TICKS"


def test_r4_f02_calendar_no_event_requires_real_evidence_file_and_content(tmp_path: Path):
    cal_csv = tmp_path / "cal.csv"
    lines = ["event_id,occurrence_id,event_name,currency,importance,utc_iso,known_at_utc\n"]
    for i in range(363):
        c_dt = dt.datetime(2025, 1, 1, 13, 30, tzinfo=UTC) + dt.timedelta(days=i)
        ka_dt = c_dt - dt.timedelta(days=1)
        lines.append(f"{i},{i},Evt,USD,HIGH,{c_dt.strftime('%Y-%m-%dT%H:%M:%SZ')},{ka_dt.strftime('%Y-%m-%dT%H:%M:%SZ')}\n")
    cal_csv.write_text("".join(lines), encoding="utf-8")

    # Dummy no_event_evidence_sha256 without no_event_evidence_path & content match must fail
    ok, _, errs = val._verify_calendar_authority(
        {
            "calendar_sha256": exp.sha256_file(cal_csv),
            "point_in_time_verified": True,
            "pit_method": "PRE_RELEASE_SCHEDULE",
            "source": "mt5_cal",
            "known_at_utc": "2024-12-31T23:59:59Z",
            "verified_no_event_days": ["2025-12-30", "2025-12-31"],
            "no_event_evidence_sha256": "e" * 64,
        },
        cal_csv,
        set(),
        base_dir=tmp_path,
    )
    assert ok is False and any("no_event_evidence_path" in e for e in errs)


def test_r4_f03_d1_completeness_checks_ny_session_boundaries_not_12h_heuristic(tmp_path: Path):
    # A D1 bar with 12 middle hours (e.g. 05:00..16:00 UTC) but missing NY session open/close
    # boundaries must NOT be marked complete even though len(hours) >= 12!
    d = tmp_path / "d1_bound"
    part_dir = d / "ticks"
    part_dir.mkdir(parents=True, exist_ok=True)
    csv_path = part_dir / "2024-12-30.csv"
    rows = ["seq_idx,raw_ts_ms,utc_ts_ms,utc_iso,server_offset_h,bid,ask,last,volume,volume_real,flags"]
    seq = 0
    for hr in range(5, 18):  # 13 hours (05:00..17:00Z), missing 23:00Z prev / 21:00Z close (16:00 NY)
        for m in (0, 15, 30, 45):
            rows.append(_format_csv_row("ticks", seq, dt.datetime(2024, 12, 30, hr, m, tzinfo=UTC)))
            seq += 1
    csv_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    manifest = {
        "metadata": {
            "dataset_id": exp.DATASET_ID,
            "mode": "ticks",
            "requested_start_utc": "2024-07-01T00:00:00Z",
            "requested_end_utc": "2026-01-01T00:00:00Z",
            "timestamp_basis": exp.TIMESTAMP_BASIS,
            "timezone_authority": exp.TIMEZONE_AUTHORITY,
            "tz_mapping_hash": exp.TZ_MAPPING_HASH,
            "symbol_spec": {"symbol": exp.EXPECTED_SYMBOL, "server": exp.EXPECTED_SERVER, "company": exp.EXPECTED_COMPANY, "currency": exp.EXPECTED_CURRENCY},
            "authority_refs": {"session_sha256": "a" * 64, "calendar_sha256": "a" * 64, "cost_sha256": "a" * 64, "symbol_spec_sha256": "a" * 64},
        },
        "partitions": {
            "2024-12-30": {
                "mode": "ticks",
                "status": "VERIFIED",
                "relative_path": "ticks/2024-12-30.csv",
                "sha256": exp.sha256_file(csv_path),
                "start_utc": "2024-12-30T00:00:00Z",
                "end_utc": "2024-12-31T00:00:00Z",
                "row_count": seq,
            }
        },
    }
    (part_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    rep = val.validate_dataset(d, "ticks")
    assert any("2024-12-30" in e for e in rep.coverage_errors)


def test_r4_f04_m1_rejects_self_authored_do_decision_inside_dataset_dir(tmp_path: Path):
    ev_file = tmp_path / "cost_ev.json"
    ev_file.write_text(json.dumps({"commission_usd": 0.0, "fee_usd": 0.0, "swap_long": -6.51, "swap_short": 2.98}), encoding="utf-8")
    # Self-authored DO decision inside data_dir (tmp_path) MUST be rejected!
    do_file = tmp_path / "do_m1_decision.json"
    do_file.write_text(json.dumps({"decision_id": "FAKE-DO", "m1_fallback_authorized": True, "symbol": exp.EXPECTED_SYMBOL}), encoding="utf-8")
    ok_m1, _, errs_m1 = val._verify_cost_authority(
        {
            "period": "2025",
            "source": "OANDA_COST",
            "evidence_path": "cost_ev.json",
            "sha256": exp.sha256_file(ev_file),
            "effective_from_utc": "2025-01-01T00:00:00Z",
            "effective_to_utc": "2026-01-01T00:00:00Z",
            "commission_usd": 0.0,
            "fee_usd": 0.0,
            "swap_long": -6.51,
            "swap_short": 2.98,
            "verified": True,
            "m1_fallback_authorized": True,
            "m1_authorization_ref": "FAKE-DO",
            "do_decision_path": "do_m1_decision.json",
            "do_decision_sha256": exp.sha256_file(do_file),
            "hourly_spread_samples": {str(h): 30 for h in (*range(0, 22), 23)},
        },
        "m1",
        base_dir=tmp_path,
    )
    assert ok_m1 is False and any("trusted" in e.lower() or "self-authored" in e.lower() or "outside" in e.lower() for e in errs_m1)


def test_r4_f05_requires_authority_refs_and_evidence_content_match(tmp_path: Path):
    # Valid sha256 of an evidence file whose CONTENTS do not match claimed authority values must fail!
    ev_file = tmp_path / "bad_spec.json"
    ev_file.write_text(json.dumps({"symbol": "EURUSD", "contract_size": 100000.0}), encoding="utf-8")
    ok_spec, errs_spec = val._verify_symbol_spec_authority(
        {
            "period": "2025",
            "source": "OANDA_SPEC",
            "evidence_path": "bad_spec.json",
            "sha256": exp.sha256_file(ev_file),
            "effective_from_utc": "2025-01-01T00:00:00Z",
            "effective_to_utc": "2026-01-01T00:00:00Z",
            "symbol": exp.EXPECTED_SYMBOL,
            "currency": "USD",
            **exp.EXPECTED_SYMBOL_SPEC,
        },
        base_dir=tmp_path,
    )
    assert ok_spec is False and any("content" in e.lower() or "mismatch" in e.lower() for e in errs_spec)


def test_r5_f01_broker_probe_must_bind_dataset_manifest_sha_and_partition_hashes(tmp_path: Path):
    # A broker probe with valid server/company/trade_mode=0 but WRONG manifest_sha256 or missing
    # partition_hashes MUST NOT grant BROKER_EVIDENCE_VERIFIED or DATA_READY_REAL_TICKS!
    data_dir, cal_csv = _write_full_synthetic_dataset(tmp_path / "ticks_ds", "ticks")
    trusted_root = tmp_path / "trusted"
    trusted_root.mkdir(parents=True, exist_ok=True)
    probe_file = trusted_root / "broker_probe.json"
    probe_file.write_text(
        json.dumps({
            "account_trade_mode": 0,
            "server": exp.EXPECTED_SERVER,
            "company": exp.EXPECTED_COMPANY,
            "currency": exp.EXPECTED_CURRENCY,
            "symbol": exp.EXPECTED_SYMBOL,
            "dataset_id": exp.DATASET_ID,
            "mode": "ticks",
            "manifest_sha256": "0" * 64,  # WRONG manifest hash!
        }),
        encoding="utf-8",
    )
    rep = val.validate_dataset(
        data_dir,
        "ticks",
        calendar_csv=cal_csv,
        calendar_authority=_make_calendar_authority(cal_csv),
        session_authority=_make_session_authority(data_dir),
        cost_authority=_make_cost_authority(data_dir),
        symbol_spec_authority=_make_symbol_spec_authority(data_dir),
        trusted_authority_root=trusted_root,
        broker_probe_evidence={"probe_path": "broker_probe.json", "sha256": exp.sha256_file(probe_file)},
        validation_mode="broker",
    )
    assert rep.readiness_scope != "BROKER_EVIDENCE_VERIFIED"
    assert rep.verdict != "DATA_READY_REAL_TICKS"


def test_r5_f02_cli_supports_trusted_root_broker_probe_and_validation_mode(tmp_path: Path):
    # Verify validator CLI accepts --validation-mode, --trusted-authority-root, --broker-probe-json
    # and fails closed (exit code 1) when broker probe is missing.
    rc = val.main([
        "--data-dir", str(tmp_path),
        "--mode", "ticks",
        "--validation-mode", "broker",
        "--trusted-authority-root", str(tmp_path),
    ])
    assert rc == 1


def test_r5_f03_calendar_pit_enforces_h1_h2_decision_window_cutoffs(tmp_path: Path):
    # Event at 09:00Z (inside H1 [08:00Z, 11:00Z) winter window) with known_at_utc = 08:30Z
    # (<= 09:00Z event time, BUT > 08:00Z H1 LO decision cutoff!) MUST fail PIT!
    cal_csv = tmp_path / "cal_h1_pit.csv"
    lines = ["event_id,occurrence_id,event_name,currency,importance,utc_iso,known_at_utc\n"]
    for i in range(365):
        c_dt = dt.datetime(2025, 1, 1, 9, 0, tzinfo=UTC) + dt.timedelta(days=i)
        # On 2025-01-15 (winter LO=08:00Z), set known_at=08:30Z (after LO!)
        ka_dt = dt.datetime(2025, 1, 15, 8, 30, tzinfo=UTC) if c_dt.date() == dt.date(2025, 1, 15) else (c_dt - dt.timedelta(days=1))
        lines.append(f"{i},{i},Evt,USD,HIGH,{c_dt.strftime('%Y-%m-%dT%H:%M:%SZ')},{ka_dt.strftime('%Y-%m-%dT%H:%M:%SZ')}\n")
    cal_csv.write_text("".join(lines), encoding="utf-8")

    d = tmp_path / "ds"
    (d / "ticks").mkdir(parents=True, exist_ok=True)
    (d / "ticks" / "manifest.json").write_text(json.dumps({"metadata": {}, "partitions": {}}), encoding="utf-8")
    rep = val.validate_dataset(
        d,
        "ticks",
        calendar_csv=cal_csv,
        calendar_authority=_make_calendar_authority(cal_csv),
    )
    assert rep.calendar_status == "BLOCKED_DATA_AUTHORITY"
    assert any("decision window" in e.lower() or "2025-01-15" in e for e in rep.manifest_errors)


def test_r5_f04_d1_completeness_rejects_sparse_hourly_ticks_missing_m15_bars(tmp_path: Path):
    # A Tuesday D1 bar (2024-12-31) with 1 tick per hour for all 23 active hours (passes len(ny_hrs)>=20!)
    # but missing 3 of every 4 M15 bars MUST fail exact session M15 completeness!
    d = tmp_path / "d1_m15_gap"
    part_dir = d / "ticks"
    part_dir.mkdir(parents=True, exist_ok=True)
    # Write 2024-12-30 (full M15) and 2024-12-31 (only :00 minute of each hour)
    for day_str, mins_list in [("2024-12-30", [0, 15, 30, 45]), ("2024-12-31", [0])]:
        day_d = dt.date.fromisoformat(day_str)
        csv_path = part_dir / f"{day_str}.csv"
        rows = ["seq_idx,raw_ts_ms,utc_ts_ms,utc_iso,server_offset_h,bid,ask,last,volume,volume_real,flags"]
        seq = 0
        for hr in range(24):
            if hr == 22:
                continue
            for m in mins_list:
                rows.append(_format_csv_row("ticks", seq, dt.datetime(day_d.year, day_d.month, day_d.day, hr, m, tzinfo=UTC)))
                seq += 1
        csv_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    manifest = {
        "metadata": {
            "dataset_id": exp.DATASET_ID,
            "mode": "ticks",
            "requested_start_utc": "2024-07-01T00:00:00Z",
            "requested_end_utc": "2026-01-01T00:00:00Z",
            "timestamp_basis": exp.TIMESTAMP_BASIS,
            "timezone_authority": exp.TIMEZONE_AUTHORITY,
            "tz_mapping_hash": exp.TZ_MAPPING_HASH,
            "symbol_spec": {"symbol": exp.EXPECTED_SYMBOL, "server": exp.EXPECTED_SERVER, "company": exp.EXPECTED_COMPANY, "currency": exp.EXPECTED_CURRENCY},
            "authority_refs": {"session_sha256": "a" * 64, "calendar_sha256": "a" * 64, "cost_sha256": "a" * 64, "symbol_spec_sha256": "a" * 64},
        },
        "partitions": {
            day_str: {
                "mode": "ticks",
                "status": "VERIFIED",
                "relative_path": f"ticks/{day_str}.csv",
                "sha256": exp.sha256_file(part_dir / f"{day_str}.csv"),
                "start_utc": f"{day_str}T00:00:00Z",
                "end_utc": f"{(dt.date.fromisoformat(day_str) + dt.timedelta(days=1)).isoformat()}T00:00:00Z",
                "row_count": len(list((part_dir / f"{day_str}.csv").read_text(encoding="utf-8").splitlines())) - 1,
            }
            for day_str in ("2024-12-30", "2024-12-31")
        },
    }
    (part_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    rep = val.validate_dataset(d, "ticks")
    assert any("2024-12-31" in e for e in rep.coverage_errors)


def test_r5_f05_m1_do_decision_requires_explicit_do_approval_fields(tmp_path: Path, monkeypatch):
    data_dir = tmp_path / "ds"
    data_dir.mkdir(parents=True, exist_ok=True)
    trusted_root = tmp_path / "trusted"
    trusted_root.mkdir(parents=True, exist_ok=True)
    ev_file = data_dir / "cost_ev.json"
    ev_file.write_text(json.dumps({"commission_usd": 0.0, "fee_usd": 0.0, "swap_long": -6.51, "swap_short": 2.98}), encoding="utf-8")
    do_file = trusted_root / "do_m1.json"
    # Missing authorized_by="DECISION_OWNER" and status="APPROVED"
    do_file.write_text(json.dumps({"decision_id": "R1-DO-M1", "m1_fallback_authorized": True, "symbol": exp.EXPECTED_SYMBOL}), encoding="utf-8")
    monkeypatch.setattr(val, "REPO_TRUSTED_AUTHORITY_ROOT", trusted_root)
    monkeypatch.setattr(val, "REPO_APPROVED_M1_DECISION_SHA256S", frozenset({exp.sha256_file(do_file)}))
    ok_m1, _, errs_m1 = val._verify_cost_authority(
        {
            "period": "2025",
            "source": "OANDA_COST",
            "evidence_path": "cost_ev.json",
            "sha256": exp.sha256_file(ev_file),
            "effective_from_utc": "2025-01-01T00:00:00Z",
            "effective_to_utc": "2026-01-01T00:00:00Z",
            "commission_usd": 0.0,
            "fee_usd": 0.0,
            "swap_long": -6.51,
            "swap_short": 2.98,
            "verified": True,
            "m1_fallback_authorized": True,
            "m1_authorization_ref": "R1-DO-M1",
            "do_decision_path": "do_m1.json",
            "do_decision_sha256": exp.sha256_file(do_file),
            "hourly_spread_samples": {str(h): 30 for h in (*range(0, 22), 23)},
        },
        "m1",
        base_dir=data_dir,
        trusted_authority_root=trusted_root,
    )
    assert ok_m1 is False and any("DECISION_OWNER" in e or "APPROVED" in e for e in errs_m1)


def test_r5_e2e_cli_synthetic_passes_and_broker_without_probe_fails_closed(tmp_path: Path):
    data_dir, cal_csv = _write_full_synthetic_dataset(tmp_path / "e2e_ticks", "ticks")
    trusted_root = tmp_path / "e2e_trusted"
    trusted_root.mkdir(parents=True, exist_ok=True)
    cal_auth_p = tmp_path / "cal_auth.json"
    sess_auth_p = tmp_path / "sess_auth.json"
    cost_auth_p = tmp_path / "cost_auth.json"
    spec_auth_p = tmp_path / "spec_auth.json"
    out_syn_p = tmp_path / "out_syn.json"
    out_brk_p = tmp_path / "out_brk.json"

    cal_auth_p.write_text(json.dumps(_make_calendar_authority(cal_csv)), encoding="utf-8")
    sess_auth_p.write_text(json.dumps(_make_session_authority(data_dir)), encoding="utf-8")
    cost_auth_p.write_text(json.dumps(_make_cost_authority(data_dir, trusted_root=trusted_root)), encoding="utf-8")
    spec_auth_p.write_text(json.dumps(_make_symbol_spec_authority(data_dir)), encoding="utf-8")

    # 1. End-to-end CLI in synthetic mode -> exit 0, SYNTHETIC_VALIDATED_TICKS
    rc_syn = val.main([
        "--data-dir", str(data_dir),
        "--mode", "ticks",
        "--calendar-csv", str(cal_csv),
        "--calendar-authority-json", str(cal_auth_p),
        "--session-authority-json", str(sess_auth_p),
        "--cost-authority-json", str(cost_auth_p),
        "--symbol-spec-authority-json", str(spec_auth_p),
        "--trusted-authority-root", str(trusted_root),
        "--validation-mode", "synthetic",
        "--out-json", str(out_syn_p),
    ])
    assert rc_syn == 0
    syn_rep = json.loads(out_syn_p.read_text(encoding="utf-8"))
    assert syn_rep["verdict"] == "SYNTHETIC_VALIDATED_TICKS"
    assert syn_rep["readiness_scope"] == "SYNTHETIC_ONLY"

    # 2. End-to-end CLI in broker mode without real probe -> fail closed (exit 1, DATA_PARTIAL)
    rc_brk = val.main([
        "--data-dir", str(data_dir),
        "--mode", "ticks",
        "--calendar-csv", str(cal_csv),
        "--calendar-authority-json", str(cal_auth_p),
        "--session-authority-json", str(sess_auth_p),
        "--cost-authority-json", str(cost_auth_p),
        "--symbol-spec-authority-json", str(spec_auth_p),
        "--trusted-authority-root", str(trusted_root),
        "--validation-mode", "broker",
        "--out-json", str(out_brk_p),
    ])
    assert rc_brk == 1
    brk_rep = json.loads(out_brk_p.read_text(encoding="utf-8"))
    assert brk_rep["verdict"] == "DATA_PARTIAL"
    assert brk_rep["readiness_scope"] == "SYNTHETIC_OR_UNVERIFIED_PROVENANCE"


def test_r6_f01_golden_vectors_ny_dst_sunday_session_early_close_and_partial_exclusion():
    # 1. Summer EDT Tuesday (2024-07-02): 18:00 NY (07-01 22:00Z) .. 17:00 NY (07-02 21:00Z) -> 92 M15 bars
    b_edt, partial_edt = val._expected_d1_m15_buckets(dt.date(2024, 7, 2))
    assert partial_edt is False
    assert len(b_edt) == 92
    assert min(b_edt) == exp.datetime_to_utc_ms(dt.datetime(2024, 7, 1, 22, 0, tzinfo=UTC)) // 900_000
    assert max(b_edt) == exp.datetime_to_utc_ms(dt.datetime(2024, 7, 2, 20, 45, tzinfo=UTC)) // 900_000

    # 2. Winter EST Tuesday (2024-12-03): 18:00 NY (12-02 23:00Z) .. 17:00 NY (12-03 22:00Z) -> 92 M15 bars
    b_est, partial_est = val._expected_d1_m15_buckets(dt.date(2024, 12, 3))
    assert partial_est is False
    assert len(b_est) == 92
    assert min(b_est) == exp.datetime_to_utc_ms(dt.datetime(2024, 12, 2, 23, 0, tzinfo=UTC)) // 900_000
    assert max(b_est) == exp.datetime_to_utc_ms(dt.datetime(2024, 12, 3, 21, 45, tzinfo=UTC)) // 900_000

    # 3. Sunday session for Monday (2024-07-08 EDT): opens Sunday 18:00 NY (07-07 22:00Z), NOT 00:00Z Monday
    b_mon, partial_mon = val._expected_d1_m15_buckets(dt.date(2024, 7, 8))
    assert partial_mon is False
    assert len(b_mon) == 92
    assert min(b_mon) == exp.datetime_to_utc_ms(dt.datetime(2024, 7, 7, 22, 0, tzinfo=UTC)) // 900_000

    # 4. Early close (2024-11-29 at 18:45Z)
    b_ec, partial_ec = val._expected_d1_m15_buckets(dt.date(2024, 11, 29), early_close_utc_hhmm="18:45")
    assert partial_ec is False
    assert max(b_ec) == exp.datetime_to_utc_ms(dt.datetime(2024, 11, 29, 18, 30, tzinfo=UTC)) // 900_000

    # 5. Partial boundary day (2024-07-01): Sunday open 06-30 22:00Z < 2024-07-01 00:00Z -> partial=True
    b_part, is_partial = val._expected_d1_m15_buckets(dt.date(2024, 7, 1))
    assert is_partial is True


def test_r6_f02_calendar_pit_h1_w234_and_h2_closed_30min_boundaries(tmp_path: Path):
    # Case A: Winter 2025-01-15 (LO=08:00Z), event at 11:30Z (inside H1 W=4 [08:00, 12:00])
    # with known_at_utc = 08:30Z (> 08:00Z LO) must fail PIT!
    # Case B: Event at 12:00Z (closed end of H1 W=4) with known_at_utc = 08:30Z must fail PIT!
    # Case C: Event at 17:30Z (closed end of H2 +-30m [06:30, 17:30]) with known_at_utc = 17:15Z (> 17:00Z) must fail PIT!
    for idx, (ev_time, ka_time) in enumerate([
        ("2025-01-15T11:30:00Z", "2025-01-15T08:30:00Z"),
        ("2025-01-15T12:00:00Z", "2025-01-15T08:30:00Z"),
        ("2025-01-15T17:30:00Z", "2025-01-15T17:15:00Z"),
    ]):
        cal_csv = tmp_path / f"cal_{idx}.csv"
        lines = ["event_id,occurrence_id,event_name,currency,importance,utc_iso,known_at_utc\n"]
        for i in range(365):
            c_dt = dt.datetime(2025, 1, 1, 0, 0, tzinfo=UTC) + dt.timedelta(days=i)
            if c_dt.date() == dt.date(2025, 1, 15):
                lines.append(f"{i},{i},Evt,USD,HIGH,{ev_time},{ka_time}\n")
            else:
                ka_dt = c_dt - dt.timedelta(days=1)
                lines.append(f"{i},{i},Evt,USD,HIGH,{c_dt.strftime('%Y-%m-%dT%H:%M:%SZ')},{ka_dt.strftime('%Y-%m-%dT%H:%M:%SZ')}\n")
        cal_csv.write_text("".join(lines), encoding="utf-8")

        d = tmp_path / f"ds_{idx}"
        (d / "ticks").mkdir(parents=True, exist_ok=True)
        (d / "ticks" / "manifest.json").write_text(json.dumps({"metadata": {}, "partitions": {}}), encoding="utf-8")
        rep = val.validate_dataset(
            d,
            "ticks",
            calendar_csv=cal_csv,
            calendar_authority=_make_calendar_authority(cal_csv),
        )
        assert rep.calendar_status == "BLOCKED_DATA_AUTHORITY", f"Case {idx} ({ev_time}, {ka_time}) should fail PIT"


def test_qa_f07_exporter_cli_accepts_session_and_authority_refs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    # Empty weekday in verified_holidays + authority_refs passed via exporter CLI -> exit 0 and manifest populated
    fake_mt5 = FakeMT5(tick_batches=[[]])
    monkeypatch.setitem(sys.modules, "MetaTrader5", fake_mt5)
    monkeypatch.setattr(exp, "DEFAULT_MIN_FREE_BYTES", 1)

    sess_p = tmp_path / "sess.json"
    cal_p = tmp_path / "cal.json"
    cost_p = tmp_path / "cost.json"
    spec_p = tmp_path / "spec.json"
    sess_p.write_text(json.dumps({"sha256": "1" * 64, "verified_holidays": ["2025-01-01"]}), encoding="utf-8")
    cal_p.write_text(json.dumps({"calendar_sha256": "2" * 64}), encoding="utf-8")
    cost_p.write_text(json.dumps({"sha256": "3" * 64}), encoding="utf-8")
    spec_p.write_text(json.dumps({"sha256": "4" * 64}), encoding="utf-8")

    out_dir = tmp_path / "out"
    rc = exp.main([
        "--mode", "ticks",
        "--start-utc", "2025-01-01T00:00:00Z",
        "--end-utc", "2025-01-02T00:00:00Z",
        "--out-dir", str(out_dir),
        "--backoff-sec", "0",
        "--session-authority-json", str(sess_p),
        "--calendar-authority-json", str(cal_p),
        "--cost-authority-json", str(cost_p),
        "--symbol-spec-authority-json", str(spec_p),
    ])
    # Self-declared hashes and holidays cannot create an export.
    assert rc == 2
    assert not out_dir.exists()
