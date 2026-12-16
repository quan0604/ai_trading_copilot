#!/usr/bin/env python3
"""CLI for formatting EXPLORATORY_ONLY summary reports from manifest/metrics JSON files."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def render_markdown_summary(payload: dict) -> str:
    manifest = payload["manifest"]
    metrics = payload.get("metrics")
    lines = [
        f"# Exploratory Run Report — {manifest['run_id']}",
        "",
        f"- **Disclaimer:** `{manifest.get('disclaimer', 'EXPLORATORY_ONLY')}`",
        f"- **Tier / Strategy / Scenario:** `{manifest['tier_id']}` / `{manifest['config_id']}` / `{manifest['scenario_id']}`",
        f"- **Calendar / Cost:** `{manifest['calendar_track']}` / `{manifest['cost_case_id']}`",
        f"- **Data mode / QA status:** `{manifest['data_mode']}` / `{manifest['qa_status']}`",
        f"- **Run fingerprint:** `{manifest['run_fingerprint']}`",
    ]
    if metrics:
        lines.extend(
            [
                "",
                "## Metrics",
                f"- Trades: `{metrics['trade_count']}` (W:{metrics['win_count']} L:{metrics['loss_count']} F:{metrics['flat_count']})",
                f"- Expectancy mean R: `{metrics['expectancy_mean_r']}` · Profit Factor: `{metrics['profit_factor']}`",
                f"- Cumulative R: `{metrics['cumulative_r']}` · Max DD R: `{metrics['max_drawdown_r']}`",
                f"- Ambiguous: `{metrics['ambiguous_count']}` · Incomplete: `{metrics['incomplete_count']}` · Excluded days: `{metrics['excluded_days']}`",
            ]
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render EXPLORATORY_ONLY Markdown report")
    parser.add_argument("--input-json", required=True)
    parser.add_argument("--output-md", required=True)
    args = parser.parse_args(argv)

    payload = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
    Path(args.output_md).write_text(render_markdown_summary(payload), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
