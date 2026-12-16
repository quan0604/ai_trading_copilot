#!/usr/bin/env python3
"""CLI for bounded HistData XAUUSD external acquisition (EXP-020)."""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from src.exploratory.histdata.acquisition import (
    ACQUISITION_MONTHS,
    DEFAULT_MIN_FREE_BYTES,
    PILOT_MONTH,
    acquire_batch,
    acquire_month,
    run_preflight,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bounded HistData XAUUSD acquisition CLI")
    parser.add_argument("--external-root", required=True, help="External storage root outside Git")
    parser.add_argument("--mode", choices=["preflight", "pilot", "full"], default="pilot")
    parser.add_argument("--max-retries", type=int, default=1)
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--min-free-bytes", type=int, default=DEFAULT_MIN_FREE_BYTES)
    args = parser.parse_args(argv)

    root = Path(args.external_root)
    if args.mode == "preflight":
        pf = run_preflight(root, min_free_bytes=args.min_free_bytes)
        print(json.dumps(asdict(pf), indent=2, sort_keys=True))
        return 0
    if args.mode == "pilot":
        run_preflight(root, min_free_bytes=args.min_free_bytes)
        res = acquire_month(PILOT_MONTH, root, max_retries=args.max_retries, timeout=args.timeout)
        print(json.dumps(asdict(res), indent=2, sort_keys=True))
        return 0 if res.status in {"ACQUIRED", "RESUMED"} else 2

    report = acquire_batch(
        ACQUISITION_MONTHS,
        root,
        max_retries=args.max_retries,
        timeout=args.timeout,
        min_free_bytes=args.min_free_bytes,
        pilot_first=True,
    )
    print(json.dumps(asdict(report), indent=2, sort_keys=True))
    return 0 if report.overall_status == "COMPLETE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
