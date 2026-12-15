"""Offline tests for the bounded read-only availability probe."""
import datetime as dt
import json
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1] / "tools"))
import r1_probe_historical_availability as probe


def test_windows_cover_each_month_and_stay_in_bounds():
    dates = probe.windows()
    assert len(dates) == len(set(dates))
    assert {(d.year, d.month) for d in dates} == {
        (y, m) for y in (2024, 2025) for m in range(1, 13)
        if (y, m) >= (2024, 7)
    }
    assert all(probe.START <= d and d + dt.timedelta(minutes=15) <= probe.END for d in dates)
    assert {dt.date(2025, 3, 7), dt.date(2025, 3, 10), dt.date(2025, 10, 31),
            dt.date(2025, 11, 3)} <= {d.date() for d in dates}


def test_tick_summary_half_open_and_duplicate_milliseconds():
    start = dt.datetime(2025, 1, 15, 14, tzinfo=probe.UTC)
    end = start + dt.timedelta(seconds=60)
    ms = int(start.timestamp() * 1000)
    rows = [{"time_msc": t, "time": t // 1000, "bid": bid, "ask": ask}
            for t, bid, ask in ((ms - 1, 1, 2), (ms + 2, 1, 2), (ms + 2, 1, 2),
                                (ms + 1, 3, 2), (ms + 60000, 1, 2))]
    result = probe.summarize(rows, "ticks", start, end)
    assert result["returned_rows"] == 5 and result["in_window_rows"] == 3
    assert result["outside_half_open_window"] == 2
    assert result["invalid_price_rows"] == 1
    assert result["adjacent_equal_millisecond"] == 1
    assert result["backwards_timestamps"] == 1
    assert result["time_seconds_mismatch"] == 0


def test_bar_summary_rejects_invalid_ohlc():
    start = dt.datetime(2025, 1, 15, 14, tzinfo=probe.UTC)
    rows = [{"time": int(start.timestamp()), "open": 2, "high": 1, "low": 1, "close": 2}]
    result = probe.summarize(rows, "m1", start, start + dt.timedelta(minutes=15))
    assert result["invalid_price_rows"] == 1


@pytest.mark.parametrize("mode,server", [(2, probe.SERVER), (0, "other")])
def test_identity_blocks_history_before_query(monkeypatch, mode, server):
    calls = []
    fake = SimpleNamespace(
        ACCOUNT_TRADE_MODE_DEMO=0, initialize=lambda: True,
        terminal_info=lambda: SimpleNamespace(connected=True),
        account_info=lambda: SimpleNamespace(trade_mode=mode, server=server, company=probe.COMPANY, currency="USD"),
        shutdown=lambda: calls.append("shutdown"),
        copy_ticks_range=lambda *args: calls.append("ticks"),
        copy_rates_range=lambda *args: calls.append("rates"))
    monkeypatch.setitem(sys.modules, "MetaTrader5", fake)
    assert probe.worker("ticks", probe.START)["status"] == "IDENTITY_BLOCKED"
    assert calls == ["shutdown"]


def test_failed_preflight_does_not_query_history(monkeypatch, tmp_path):
    calls = []
    def call(kind, start=None):
        calls.append(kind)
        return {"status": "IDENTITY_BLOCKED"}
    out = tmp_path / "probe.json"
    monkeypatch.setattr(probe, "call", call)
    monkeypatch.setattr(sys, "argv", ["probe", "--output", str(out)])
    probe.main()
    assert calls == ["identity"]
    assert json.loads(out.read_text())["samples"] == []


def test_repeated_errors_are_recorded_as_unprobed(monkeypatch, tmp_path):
    days = [dt.datetime(2025, 1, n, 14, tzinfo=probe.UTC) for n in (15, 16, 17, 20)]
    calls = []
    def call(kind, start=None):
        calls.append(kind)
        return {"status": "OK" if kind == "identity" else "API_ERROR" if kind == "ticks" else "EMPTY"}
    out = tmp_path / "probe.json"
    monkeypatch.setattr(probe, "call", call)
    monkeypatch.setattr(probe, "windows", lambda: days)
    monkeypatch.setattr(sys, "argv", ["probe", "--output", str(out)])
    probe.main()
    samples = json.loads(out.read_text())["samples"]
    assert calls.count("ticks") == 3 and calls.count("m1") == 4
    assert [r["status"] for r in samples if r["kind"] == "ticks"][-1] == "NOT_PROBED_AFTER_REPEATED_ERRORS"
