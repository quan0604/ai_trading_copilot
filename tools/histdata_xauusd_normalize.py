#!/usr/bin/env python3
"""CLI for dual-scenario HistData quote normalization and gap/spread inventory (EXP-030)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.exploratory.histdata.adapter import HistDataError, _check_path, _repository_roots, _storage_target
from src.exploratory.histdata.contracts import canonical_json_bytes
from src.exploratory.histdata.normalization import normalize_archive_file


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Normalize HistData archive under a timezone scenario")
    parser.add_argument("--archive", required=True, help="Path to external raw ZIP archive")
    parser.add_argument("--source-month", required=True, help="Expected source month YYYY-MM")
    parser.add_argument("--scenario", required=True, choices=["TZ-PROVIDER-EST", "TZ-NEW-YORK"])
    parser.add_argument("--output-summary", required=True, help="Output JSON summary path outside Git")
    args = parser.parse_args(argv)

    out_path = Path(args.output_summary)
    _check_path(out_path)
    resolved_out = out_path.resolve(strict=False)
    for repo in _repository_roots():
        if resolved_out.is_relative_to(repo):
            raise HistDataError("output summary path overlaps repository")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    _, safe_out = _storage_target(out_path, out_path.parent, ".json")

    res = normalize_archive_file(
        Path(args.archive),
        source_month=args.source_month,
        scenario_id=args.scenario,
    )
    summary = {
        "scenario_id": res.scenario_id,
        "source_month": res.source_month,
        "tzdb_version": res.tzdb_version,
        "conversion_config_hash": res.conversion_config_hash,
        "quote_count": len(res.quotes),
        "non_monotonic_utc_count": res.non_monotonic_utc_count,
        "utc_collision_count": res.utc_collision_count,
        "flagged_dst_count": res.flagged_dst_count,
        "not_evaluable_dates": list(res.not_evaluable_dates),
        "month_median_spread": res.month_median_spread,
        "gaps": res.gaps,
        "partitions": res.partitions,
    }
    safe_out.write_text(json.dumps(json.loads(canonical_json_bytes(summary).decode("utf-8")), indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
