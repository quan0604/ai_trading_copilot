"""Bounded, read-only MT5 Demo historical availability probe. Outputs aggregates only."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import pathlib
import subprocess
import sys
import time

UTC = dt.timezone.utc
START = dt.datetime(2024, 7, 1, tzinfo=UTC)
END = dt.datetime(2026, 1, 1, tzinfo=UTC)
SYMBOL = "XAUUSD.sml"
SERVER = "OANDA_Global-Demo-1"
COMPANY = "OANDA Global Markets Limited"


def windows():
    days = set()
    for year in (2024, 2025):
        for month in range(1, 13):
            day = dt.date(year, month, 15)
            while day.weekday() >= 5:
                day += dt.timedelta(days=1)
            if START.date() <= day < END.date():
                days.add(day)
    for value in ("2024-07-01", "2024-11-01", "2024-11-04", "2025-03-07",
                  "2025-03-10", "2025-10-31", "2025-11-03", "2025-12-31"):
        days.add(dt.date.fromisoformat(value))
    return [dt.datetime.combine(day, dt.time(14), UTC) for day in sorted(days)]


def identity(mt5):
    terminal = mt5.terminal_info()
    account = mt5.account_info()
    if not terminal or not terminal.connected or not account:
        return None
    if (account.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO or account.server != SERVER
            or account.company != COMPANY or account.currency != "USD"):
        return None
    symbol = mt5.symbol_info(SYMBOL)
    if not symbol or symbol.name != SYMBOL:
        return None
    return {
        "account_trade_mode": int(account.trade_mode), "server": account.server,
        "company": account.company, "currency": account.currency, "symbol": symbol.name,
        "terminal_build": int(terminal.build), "maxbars": int(terminal.maxbars),
        "symbol_spec_current": {k: getattr(symbol, k, None) for k in
            ("digits", "point", "trade_contract_size", "volume_min", "volume_step",
             "volume_max", "trade_stops_level", "trade_calc_mode")},
    }


def summarize(rows, kind, start, end):
    total = len(rows)
    selected = 0
    invalid = 0
    outside = 0
    backwards = 0
    same_ms = 0
    seconds_mismatch = 0
    first = last = previous = None
    raw_first = raw_last = None
    for row in rows:
        ms = int(row["time_msc"]) if kind == "ticks" else int(row["time"]) * 1000
        raw_first = ms if raw_first is None else min(raw_first, ms)
        raw_last = ms if raw_last is None else max(raw_last, ms)
        if not int(start.timestamp() * 1000) <= ms < int(end.timestamp() * 1000):
            outside += 1
            continue
        selected += 1
        if previous is not None:
            backwards += ms < previous
            same_ms += ms == previous
        previous = ms
        first = ms if first is None else min(first, ms)
        last = ms if last is None else max(last, ms)
        if kind == "ticks":
            bid, ask = float(row["bid"]), float(row["ask"])
            invalid += not (math.isfinite(bid) and math.isfinite(ask) and 0 < bid <= ask)
            seconds_mismatch += int(row["time"]) != ms // 1000
        else:
            o, h, lo, c = (float(row[k]) for k in ("open", "high", "low", "close"))
            invalid += not (all(math.isfinite(v) and v > 0 for v in (o, h, lo, c))
                            and lo <= min(o, c) <= max(o, c) <= h)
    iso = lambda ms: dt.datetime.fromtimestamp(ms / 1000, UTC).isoformat() if ms is not None else None
    return {"returned_rows": total, "in_window_rows": selected, "outside_half_open_window": outside,
            "invalid_price_rows": invalid, "backwards_timestamps": backwards,
            "adjacent_equal_millisecond": same_ms, "time_seconds_mismatch": seconds_mismatch,
            "first_epoch_as_utc": iso(first), "last_epoch_as_utc": iso(last),
            "returned_first_epoch_as_utc": iso(raw_first), "returned_last_epoch_as_utc": iso(raw_last)}


def worker(kind, start):
    import MetaTrader5 as mt5
    print("INITIALIZE", file=sys.stderr, flush=True)
    if not mt5.initialize():
        return {"status": "INITIALIZE_FAILED", "error_code": int(mt5.last_error()[0])}
    try:
        print("IDENTITY", file=sys.stderr, flush=True)
        ident = identity(mt5)
        if ident is None:
            return {"status": "IDENTITY_BLOCKED"}
        if kind == "identity":
            tick = mt5.symbol_info_tick(SYMBOL)
            now = dt.datetime.now(UTC)
            ms = int(tick.time_msc) if tick else None
            return {"status": "OK", "identity": ident, "observed_utc": now.isoformat(),
                    "last_tick_epoch_as_utc": dt.datetime.fromtimestamp(ms / 1000, UTC).isoformat() if ms else None,
                    "observed_minus_tick_epoch_seconds": round(now.timestamp() - ms / 1000, 3) if ms else None}
        base_kind = "ticks" if kind.startswith("ticks") else "m1"
        end = start + (dt.timedelta(seconds=60) if base_kind == "ticks" else dt.timedelta(minutes=15))
        if not START <= start < end <= END:
            return {"status": "WINDOW_BLOCKED"}
        print("HISTORY_QUERY", file=sys.stderr, flush=True)
        if kind == "ticks":
            rows = mt5.copy_ticks_range(SYMBOL, start, end, mt5.COPY_TICKS_ALL)
        elif kind == "m1":
            rows = mt5.copy_rates_range(SYMBOL, mt5.TIMEFRAME_M1, start, end)
        elif kind == "ticks_from":
            rows = mt5.copy_ticks_from(SYMBOL, start, 10, mt5.COPY_TICKS_ALL)
        else:
            rows = mt5.copy_rates_from(SYMBOL, mt5.TIMEFRAME_M1, start, 15)
        print("SUMMARIZE", file=sys.stderr, flush=True)
        error = mt5.last_error()
        error_code = int(error[0])
        if rows is None:
            allowed_messages = {"Terminal: Call failed", "Terminal: IPC timeout", "Success"}
            message = error[1] if error[1] in allowed_messages else "REDACTED_OR_UNRECOGNIZED"
            return {"status": "API_ERROR", "error_code": error_code, "error_message": message}
        summary_start = start - dt.timedelta(minutes=14) if kind == "m1_from" else start
        summary_end = start + dt.timedelta(minutes=1) if kind == "m1_from" else end
        stats = summarize(rows, base_kind, summary_start, summary_end)
        return {"status": "ROWS" if stats["in_window_rows"] else "EMPTY",
                "error_code": error_code, **stats}
    finally:
        print("SHUTDOWN", file=sys.stderr, flush=True)
        mt5.shutdown()


def call(kind, start=None):
    args = [sys.executable, "-B", str(pathlib.Path(__file__).resolve()), "--worker", kind]
    if start is not None:
        args += ["--start", start.isoformat()]
    began = time.monotonic()
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=25, check=False)
        if result.returncode:
            return {"status": "WORKER_ERROR", "exit_code": result.returncode}
        data = json.loads(result.stdout)
    except subprocess.TimeoutExpired as exc:
        stderr = (exc.stderr or b"").decode("ascii", errors="ignore")
        stages = [line for line in stderr.splitlines() if line in
                  ("INITIALIZE", "IDENTITY", "HISTORY_QUERY", "SUMMARIZE", "SHUTDOWN")]
        return {"status": "TIMEOUT", "last_stage": stages[-1] if stages else "WORKER_START"}
    except (ValueError, OSError):
        return {"status": "WORKER_ERROR"}
    data["elapsed_seconds"] = round(time.monotonic() - began, 3)
    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", choices=("identity", "ticks", "m1", "ticks_from", "m1_from"), help=argparse.SUPPRESS)
    parser.add_argument("--start", help=argparse.SUPPRESS)
    parser.add_argument("--output", type=pathlib.Path)
    parser.add_argument("--diagnostics", action="store_true")
    args = parser.parse_args()
    if args.worker:
        try:
            start = dt.datetime.fromisoformat(args.start) if args.start else START
            result = worker(args.worker, start)
        except Exception as exc:
            result = {"status": "WORKER_EXCEPTION", "exception_type": type(exc).__name__}
        print(json.dumps(result, allow_nan=False))
        return
    if not args.output:
        parser.error("--output is required")
    if args.diagnostics:
        preflight = call("identity")
        diagnostics = []
        if preflight.get("status") == "OK":
            for day in ("2024-07-01", "2024-12-16", "2025-06-16", "2025-01-15", "2025-12-31"):
                start = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(14), UTC)
                for kind in ("ticks_from", "m1_from"):
                    result = call(kind, start)
                    diagnostics.append({"kind": kind, "anchor_utc": start.isoformat(), **result})
                    print(day, kind, result["status"], flush=True)
                    if result["status"] == "IDENTITY_BLOCKED":
                        break
                if diagnostics[-1]["status"] == "IDENTITY_BLOCKED":
                    break
        gap_samples = []
        if preflight.get("status") == "OK" and not any(r["status"] == "IDENTITY_BLOCKED" for r in diagnostics):
            for day, hour in (("2025-06-16", 12), ("2025-06-16", 13), ("2025-06-16", 15),
                              ("2025-06-16", 16), ("2025-06-16", 18), ("2025-06-16", 20),
                              ("2025-06-16", 23), ("2025-06-17", 14)):
                start = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(hour), UTC)
                result = call("ticks", start)
                gap_samples.append({"start_utc": start.isoformat(), "end_utc": (start + dt.timedelta(seconds=60)).isoformat(), **result})
                if result["status"] == "IDENTITY_BLOCKED":
                    break
        doc = {"task": "R1-DATA-003", "scope": "BOUNDED_ALTERNATE_API_DIAGNOSTICS",
               "observed_at_utc": dt.datetime.now(UTC).isoformat(), "preflight": preflight,
               "samples": diagnostics, "gap_samples": gap_samples}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(doc, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
        return
    preflight = call("identity")
    if preflight.get("status") == "TIMEOUT":
        time.sleep(5)
        preflight = call("identity")
    results = []
    failures = {"ticks": 0, "m1": 0}
    anchors = [dt.date(2024, 7, 1), dt.date(2025, 1, 15), dt.date(2025, 12, 31)]
    scheduled = windows()
    scheduled.sort(key=lambda value: (anchors.index(value.date()) if value.date() in anchors else 3, value))
    if preflight.get("status") == "OK":
        for start in scheduled:
            for kind in ("ticks", "m1"):
                if failures[kind] >= 3:
                    result = {"status": "NOT_PROBED_AFTER_REPEATED_ERRORS"}
                else:
                    result = call(kind, start)
                    if result["status"] in ("ROWS", "EMPTY"):
                        failures[kind] = 0
                    else:
                        failures[kind] += 1
                results.append({"kind": kind, "start_utc": start.isoformat(),
                    "end_utc": (start + (dt.timedelta(seconds=60) if kind == "ticks"
                                        else dt.timedelta(minutes=15))).isoformat(), **result})
                print(start.date(), kind, result["status"], flush=True)
                if result["status"] == "IDENTITY_BLOCKED":
                    break
            if results[-1]["status"] == "IDENTITY_BLOCKED":
                break
    alternate = []
    if preflight.get("status") == "OK":
        for kind in ("ticks", "m1"):
            if failures[kind] >= 3:
                for day in anchors:
                    start = dt.datetime.combine(day, dt.time(14), UTC)
                    result = call(kind + "_from", start)
                    alternate.append({"kind": kind + "_from", "start_utc": start.isoformat(), **result})
                    print(day, kind + "_from", result["status"], flush=True)
                    if result["status"] == "IDENTITY_BLOCKED":
                        break
    document = {"task": "R1-DATA-003", "authorization": "R1-DO-025",
                "observed_at_utc": dt.datetime.now(UTC).isoformat(),
                "requested_start_utc": START.isoformat(), "requested_end_utc": END.isoformat(),
                "scope": "BOUNDED_SAMPLES_ONLY", "preflight": preflight, "samples": results,
                "alternate_samples": alternate}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(document, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
