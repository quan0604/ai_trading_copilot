#!/usr/bin/env python3
"""CLI for locked T0-T4 exploratory runs with fail-closed pre-QA guard (EXP-080)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.exploratory.histdata.contracts import canonical_json_bytes
from src.exploratory.histdata.runner import (
    ExecutionBlockedError,
    build_locked_tier_plan,
    compute_exploratory_code_hash,
    verify_qa_signoff,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="HistData exploratory T0-T4 runner")
    parser.add_argument("--tiers", nargs="+", default=["T0", "T1", "T2", "T3", "T4"])
    parser.add_argument("--data-mode", choices=["SYNTHETIC", "REAL"], default="SYNTHETIC")
    parser.add_argument("--qa-signoff", default=None, help="Path to signed EXP-090 QA artifact")
    parser.add_argument("--output-plan", default=None, help="Optional JSON output path for tier plan")
    args = parser.parse_args(argv)

    plan = build_locked_tier_plan(
        args.tiers,
        Path("configs/exploratory/h1_grid.json"),
        Path("configs/exploratory/h2_grid.json"),
        Path("configs/exploratory/tier_cost_matrix.json"),
    )
    if args.data_mode == "REAL":
        try:
            verify_qa_signoff(
                Path(args.qa_signoff) if args.qa_signoff else None,
                expected_code_hash=compute_exploratory_code_hash(),
            )
        except ExecutionBlockedError as exc:
            print(json.dumps({"status": "EXECUTION_BLOCKED_PRE_QA", "error": str(exc)}, indent=2))
            return 2

    payload = {"disclaimer": "EXPLORATORY_ONLY", "data_mode": args.data_mode, "run_count": len(plan), "runs": plan}
    rendered = json.dumps(json.loads(canonical_json_bytes(payload).decode("utf-8")), indent=2)
    if args.output_plan:
        Path(args.output_plan).write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
