from __future__ import annotations

import datetime as dt
import gzip
import json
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


class FakeMT5:
    def __init__(
        self,
        *,
        trade_mode: int = 0,
        server: str = exp.EXPECTED_SERVER,
        company: str = exp.EXPECTED_COMPANY,
        tick_batches: list[Any] | None = None,
        rate_batches: list[Any] | None = None,
    ) -> None:
        self._trade_mode = trade_mode
        self._server = server
        self._company = company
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
            currency="USD",
        )

    def terminal_info(self):
        return SimpleNamespace(build=6380, connected=True, maxbars=0)

    def symbol_select(self, symbol: str, enable: bool) -> bool:
        return symbol == exp.EXPECTED_SYMBOL

    def symbol_info(self, symbol: str):
        return SimpleNamespace(
            name=symbol,
            digits=3,
            point=0.001,
            trade_contract_size=100.0,
            volume_min=0.001,
            volume_step=0.001,
            volume_max=30.0,
            trade_stops_level=35,
            trade_calc_mode=0,
            swap_long=-6.51,
            swap_short=2.98,
        )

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
    utc_ms = int(utc_dt.timestamp() * 1000)
    srv_ms = exp.utc_ms_to_server_epoch_ms(utc_ms)
    return {
        "time": srv_ms // 1000,
        "time_msc": srv_ms,
        "bid": bid,
        "ask": ask,
        "last": bid,
        "volume": 0,
        "volume_real": 0.0,
        "flags": flags,
    }


def _m1(utc_dt: dt.datetime, o: float = 2650.0, h: float = 2651.0, l: float = 2649.5, c: float = 2650.5) -> dict:
    utc_ms = int(utc_dt.timestamp() * 1000)
    srv_ms = exp.utc_ms_to_server_epoch_ms(utc_ms)
    return {
        "time": srv_ms // 1000,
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
    manifest = exp.run_export(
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
    manifest = exp.run_export(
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
    assert manifest["partitions"]["2025-01-01"]["status"] == "EMPTY_HOLIDAY"
    assert manifest["partitions"]["2025-01-02"]["status"] == "VERIFIED"

    # Resume should skip already VERIFIED 2025-01-02 without calling copy_ticks_range for it.
    client2 = FakeMT5(tick_batches=[[]])
    exp.run_export(
        client2,
        symbol=exp.EXPECTED_SYMBOL,
        mode="ticks",
        start_utc=d0,
        end_utc=d2,
        out_dir=tmp_path,
        backoff_sec=0.0,
        min_free_bytes=1,
    )
    assert len(client2.tick_calls) == 1  # only 2025-01-01 (EMPTY_HOLIDAY) re-checked

    # Tampering with verified file triggers PartitionOverwriteError on resume.
    fpath = tmp_path / manifest["partitions"]["2025-01-02"]["relative_path"]
    fpath.write_bytes(b"corrupted")
    with pytest.raises(exp.PartitionOverwriteError):
        exp.run_export(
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
    manifest = exp.run_export(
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
    exp.run_export(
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
    rep = val.validate_dataset(tmp_path, "m1", calendar_csv=cal_csv, calendar_point_in_time_verified=False)
    assert rep.manifest_ok is True
    assert rep.total_rows == 2
    assert rep.dev_months_covered == 1
    assert rep.h2_window_days == 1
    assert rep.exit_20z_days == 1
    assert rep.calendar_status == "BLOCKED_DATA_AUTHORITY"
    assert rep.calendar_high_impact_usd == 1
    assert rep.verdict == "DATA_PARTIAL"
