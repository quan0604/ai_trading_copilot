"""Research runner, locked T0-T4 tier matrix, deterministic fingerprinting, and pre-QA execution guard."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, time, timezone
from decimal import Decimal
from pathlib import Path
from typing import Mapping, Sequence

import tzdata

from .calendars import CalendarManifest
from .contracts import (
    EXPLORATORY_DISCLAIMER,
    TRACK_CAL_RETRO,
    CalendarEvent,
    EvaluabilityStatus,
    ExecutionEvent,
    ExperimentManifest,
    MetricsReport,
    PositionRecord,
    Quote,
    canonical_sha256,
    parse_decimal,
)
from .execution import CostInputMissingError, simulate_h1_day, simulate_h2_day
from .market import build_bid_bars, build_market_snapshot, evaluate_warmup, london_open_utc
from .metrics import apply_fixed_bid_spread_stress, compute_metrics
from .normalization import GapRecord
from .strategies import H1Config, H1State, H2Config, H2State, evaluate_h1, evaluate_h2, load_h1_grid, load_h2_grid

_REPO_ROOT = Path(__file__).resolve().parents[3]


class ExecutionBlockedError(RuntimeError):
    """Raised fail-closed when real execution is attempted without independent QA sign-off."""


@dataclass(frozen=True)
class TierRunSpec:
    tier_id: str
    hypothesis_id: str
    config_id: str
    scenario_id: str
    calendar_track: str
    cost_case_id: str
    emit_strategy_metrics: bool


@dataclass(frozen=True)
class ReplayRunOutput:
    manifest: ExperimentManifest
    positions: tuple[PositionRecord, ...]
    events: tuple[ExecutionEvent, ...]
    metrics: MetricsReport | None


def compute_exploratory_code_hash(repo_root: Path | None = None) -> str:
    """Compute deterministic SHA-256 over exploratory source, locked configs, and protocol."""
    root = repo_root or _REPO_ROOT
    paths: list[Path] = []
    paths.extend(sorted((root / "src" / "exploratory" / "histdata").glob("*.py")))
    paths.extend(sorted((root / "configs" / "exploratory").glob("*.json")))
    proto = root / "docs" / "research" / "exploratory" / "RESEARCH_PROTOCOL.md"
    if proto.is_file():
        paths.append(proto)
    digest = hashlib.sha256()
    for p in paths:
        rel = p.relative_to(root).as_posix().encode("utf-8")
        content = p.read_bytes().replace(b"\r\n", b"\n")
        digest.update(rel + b"\0" + content + b"\0")
    return digest.hexdigest()


def build_locked_tier_plan(
    tiers: Sequence[str],
    h1_grid_path: str | Path,
    h2_grid_path: str | Path,
    matrix_path: str | Path,
) -> list[TierRunSpec]:
    """Generate the locked T0-T4 run specifications without Cartesian expansion."""
    matrix = json.loads(Path(matrix_path).read_text(encoding="utf-8"))
    tier_defs: dict = matrix["tiers"]
    h1_ids = [c.config_id for c in load_h1_grid(h1_grid_path)]
    h2_ids = [c.config_id for c in load_h2_grid(h2_grid_path)]
    all_grid_ids = h1_ids + h2_ids

    plan: list[TierRunSpec] = []
    for tier_id in tiers:
        if tier_id not in tier_defs:
            raise ValueError(f"unsupported tier_id outside T0-T4: {tier_id!r}")
        tdef = tier_defs[tier_id]
        raw_strats = tdef["strategies"]
        if raw_strats == "ALL_36_GRID_CELLS":
            strat_ids = all_grid_ids
        elif raw_strats == []:
            strat_ids = ["DATA-QA"]
        else:
            strat_ids = list(raw_strats)

        for cfg_id in strat_ids:
            hyp = "NONE" if cfg_id == "DATA-QA" else ("H1" if cfg_id.startswith("H1-") else "H2")
            for scenario_id in tdef["scenarios"]:
                for cal_track in tdef["calendar_tracks"]:
                    for cost_case_id in tdef["cost_cases"]:
                        plan.append(
                            TierRunSpec(
                                tier_id=tier_id,
                                hypothesis_id=hyp,
                                config_id=cfg_id,
                                scenario_id=scenario_id,
                                calendar_track=cal_track,
                                cost_case_id=cost_case_id,
                                emit_strategy_metrics=bool(tdef["emit_strategy_metrics"]),
                            )
                        )
    return plan


def verify_qa_signoff(qa_signoff_path: Path | None, *, expected_code_hash: str) -> dict:
    """Fail closed unless an independent EXP-090 QA sign-off JSON matches expected code hash and PASS verdict."""
    if not isinstance(expected_code_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_code_hash):
        raise ExecutionBlockedError(f"{EvaluabilityStatus.EXECUTION_BLOCKED_PRE_QA.value}: invalid expected code hash")
    if qa_signoff_path is None or not Path(qa_signoff_path).is_file():
        raise ExecutionBlockedError(f"{EvaluabilityStatus.EXECUTION_BLOCKED_PRE_QA.value}: missing EXP-090 QA sign-off")
    try:
        payload = json.loads(Path(qa_signoff_path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ExecutionBlockedError(f"{EvaluabilityStatus.EXECUTION_BLOCKED_PRE_QA.value}: unreadable QA sign-off") from exc
    if not isinstance(payload, dict):
        raise ExecutionBlockedError(f"{EvaluabilityStatus.EXECUTION_BLOCKED_PRE_QA.value}: invalid QA payload type")
    if payload.get("package_id") != "EXP-090":
        raise ExecutionBlockedError(f"{EvaluabilityStatus.EXECUTION_BLOCKED_PRE_QA.value}: invalid QA package_id")
    verdict = payload.get("verdict")
    if verdict not in {"PASS", "SIGNED_OFF"}:
        raise ExecutionBlockedError(f"{EvaluabilityStatus.EXECUTION_BLOCKED_PRE_QA.value}: invalid QA verdict {verdict!r}")
    if payload.get("code_hash") != expected_code_hash:
        raise ExecutionBlockedError(f"{EvaluabilityStatus.EXECUTION_BLOCKED_PRE_QA.value}: QA code_hash mismatch")
    return payload


def _current_git_commit() -> str:
    try:
        res = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
        return res.stdout.strip()
    except Exception:
        return "UNKNOWN"


def execute_synthetic_replay(
    spec: TierRunSpec,
    quotes: Sequence[Quote],
    *,
    evaluation_start_utc: datetime,
    h1_configs: Mapping[str, H1Config],
    h2_configs: Mapping[str, H2Config],
    cost_cases: Mapping[str, Mapping[str, str]],
    prior_month_spreads: Mapping[str, Decimal | None] | None = None,
    calendar_events: Sequence[CalendarEvent] = (),
    calendar_manifest: CalendarManifest | None = None,
    gaps: Sequence[GapRecord] = (),
    not_evaluable_dates: frozenset[str] = frozenset(),
    data_mode: str = "SYNTHETIC",
    qa_signoff_path: Path | None = None,
    protocol_sha256: str = "9fbf2ae84e10966fecc9b5c70b86d90847c65d7b6e24743c15c3334662b0b907",
    enforce_warmup: bool = True,
) -> ReplayRunOutput:
    """Run deterministic end-to-end replay for one locked TierRunSpec."""
    tz_ver = getattr(tzdata, "__version__", "unknown")
    code_hash = compute_exploratory_code_hash()
    cfg_obj = (
        h1_configs[spec.config_id]
        if spec.hypothesis_id == "H1"
        else (h2_configs[spec.config_id] if spec.hypothesis_id == "H2" else {"mode": "DATA_QA"})
    )
    cfg_hash = canonical_sha256({"spec": spec, "config": cfg_obj, "cost": cost_cases.get(spec.cost_case_id, {}), "code_hash": code_hash})
    input_hash = canonical_sha256({"quotes": quotes, "calendar": calendar_events, "gaps": gaps})

    if data_mode != "SYNTHETIC":
        verify_qa_signoff(qa_signoff_path, expected_code_hash=code_hash)

    run_id = canonical_sha256({"spec": spec, "cfg_hash": cfg_hash, "input_hash": input_hash})[:16]
    run_fp = canonical_sha256(
        {
            "run_id": run_id,
            "protocol_sha256": protocol_sha256,
            "config_sha256": cfg_hash,
            "input_sha256": input_hash,
            "tzdb_version": tz_ver,
            "data_mode": data_mode,
        }
    )

    if spec.calendar_track == TRACK_CAL_RETRO:
        if calendar_manifest is None or calendar_manifest.status == EvaluabilityStatus.CALENDAR_INPUT_MISSING:
            manifest = ExperimentManifest(
                run_id=run_id, tier_id=spec.tier_id, hypothesis_id=spec.hypothesis_id,
                config_id=spec.config_id, scenario_id=spec.scenario_id,
                calendar_track=spec.calendar_track, cost_case_id=spec.cost_case_id,
                data_mode=data_mode, disclaimer=EXPLORATORY_DISCLAIMER,
                protocol_sha256=protocol_sha256, config_sha256=cfg_hash,
                input_sha256=input_hash, tzdb_version=tz_ver,
                git_commit=_current_git_commit(), qa_status=EvaluabilityStatus.CALENDAR_INPUT_MISSING.value,
                run_fingerprint=run_fp, notes=("CAL-RETRO manifest missing or CALENDAR_INPUT_MISSING",),
            )
            return ReplayRunOutput(manifest, (), (), None)

    cost_case = cost_cases.get(
        spec.cost_case_id,
        {"cost_case_id": spec.cost_case_id, "spread_mult": "1.0", "slippage_mult": "0", "commission_mult": "0"},
    )
    spread_mult = parse_decimal(cost_case["spread_mult"], "spread_mult")
    slip_mult = parse_decimal(cost_case["slippage_mult"], "slippage_mult")
    comm_mult = parse_decimal(cost_case["commission_mult"], "commission_mult")
    stressed_quotes = [apply_fixed_bid_spread_stress(q, spread_mult) for q in quotes]

    flagged_dates = {
        q.timestamp_utc.date().isoformat()
        for q in stressed_quotes
        if q.ambiguous or q.nonexistent
    }
    cal_missing_dates = set(calendar_manifest.missing_dates) if (spec.calendar_track == TRACK_CAL_RETRO and calendar_manifest) else set()
    effective_not_eval = frozenset(set(not_evaluable_dates) | flagged_dates | cal_missing_dates)

    d1_bars = build_bid_bars(stressed_quotes, "D1", gaps=gaps)
    m15_bars = build_bid_bars(stressed_quotes, "M15", gaps=gaps)
    m5_bars = build_bid_bars(stressed_quotes, "M5", gaps=gaps)

    if enforce_warmup:
        wu = evaluate_warmup(d1_bars, m15_bars, evaluation_start_utc)
        if wu.status != EvaluabilityStatus.EVALUABLE:
            manifest = ExperimentManifest(
                run_id=run_id, tier_id=spec.tier_id, hypothesis_id=spec.hypothesis_id,
                config_id=spec.config_id, scenario_id=spec.scenario_id,
                calendar_track=spec.calendar_track, cost_case_id=spec.cost_case_id,
                data_mode=data_mode, disclaimer=EXPLORATORY_DISCLAIMER,
                protocol_sha256=protocol_sha256, config_sha256=cfg_hash,
                input_sha256=input_hash, tzdb_version=tz_ver,
                git_commit=_current_git_commit(), qa_status=wu.status.value,
                run_fingerprint=run_fp, notes=(wu.reason or "warmup insufficient",),
            )
            return ReplayRunOutput(manifest, (), (), None)

    if not spec.emit_strategy_metrics or spec.hypothesis_id == "NONE":
        manifest = ExperimentManifest(
            run_id=run_id, tier_id=spec.tier_id, hypothesis_id=spec.hypothesis_id,
            config_id=spec.config_id, scenario_id=spec.scenario_id,
            calendar_track=spec.calendar_track, cost_case_id=spec.cost_case_id,
            data_mode=data_mode, disclaimer=EXPLORATORY_DISCLAIMER,
            protocol_sha256=protocol_sha256, config_sha256=cfg_hash,
            input_sha256=input_hash, tzdb_version=tz_ver,
            git_commit=_current_git_commit(), qa_status="T0_DATA_QA_ONLY",
            run_fingerprint=run_fp,
        )
        return ReplayRunOutput(manifest, (), (), None)

    eval_quotes = [
        q for q in stressed_quotes
        if q.timestamp_utc >= evaluation_start_utc and not (q.ambiguous or q.nonexistent)
    ]
    quotes_by_day: dict = defaultdict(list)
    for q in eval_quotes:
        quotes_by_day[q.timestamp_utc.date()].append(q)

    positions: list[PositionRecord] = []
    events: list[ExecutionEvent] = []
    h1_state = H1State()
    h2_state = H2State()
    h1_active_until: datetime | None = None
    h2_active_until: datetime | None = None
    spreads_map = {} if prior_month_spreads is None else prior_month_spreads

    try:
        for utc_day in sorted(quotes_by_day):
            if utc_day.isoformat() in effective_not_eval:
                continue

            if spec.hypothesis_id == "H1":
                lo_u = london_open_utc(utc_day)
                if h1_active_until is not None and lo_u >= h1_active_until:
                    h1_active_until = None
                snap = build_market_snapshot(
                    lo_u, spec.scenario_id, d1_bars=d1_bars, m15_bars=m15_bars, m5_bars=m5_bars,
                    known_calendar=calendar_events,
                    active_h1_position=(h1_active_until is not None and lo_u < h1_active_until),
                    not_evaluable_dates=effective_not_eval,
                )
                dec = evaluate_h1(snap, h1_state, h1_configs[spec.config_id], calendar_track=spec.calendar_track)
                if dec.action == "PLACE_OCO":
                    pos_list, ev_list = simulate_h1_day(
                        dec.intents, [q for q in eval_quotes if q.timestamp_utc >= lo_u],
                        run_id=run_id, tier_id=spec.tier_id, scenario_id=spec.scenario_id,
                        calendar_track=spec.calendar_track, cost_case_id=spec.cost_case_id,
                        prior_month_spreads=spreads_map, slippage_mult=slip_mult, commission_mult=comm_mult,
                    )
                    if pos_list:
                        h1_state.traded_dates.add(utc_day)
                        h1_active_until = pos_list[0].exit_utc or datetime.max.replace(tzinfo=timezone.utc)
                    positions.extend(pos_list)
                    events.extend(ev_list)
            elif spec.hypothesis_id == "H2":
                day_m15 = [
                    b for b in m15_bars
                    if b.open_utc.date() == utc_day and time(7, 0) <= b.open_utc.time() <= time(16, 45)
                ]
                for bar in day_m15:
                    if h2_active_until is not None and bar.close_utc < h2_active_until:
                        continue
                    h2_active_until = None
                    snap = build_market_snapshot(
                        bar.close_utc, spec.scenario_id, d1_bars=d1_bars, m15_bars=m15_bars, m5_bars=m5_bars,
                        known_calendar=calendar_events,
                        active_h2_position=False,
                        not_evaluable_dates=effective_not_eval,
                    )
                    dec = evaluate_h2(snap, h2_state, h2_configs[spec.config_id], calendar_track=spec.calendar_track)
                    if dec.action == "ENTER_MARKET":
                        pos_list, ev_list, consumed = simulate_h2_day(
                            dec.intents[0], [q for q in eval_quotes if q.timestamp_utc >= bar.close_utc],
                            run_id=run_id, tier_id=spec.tier_id, scenario_id=spec.scenario_id,
                            calendar_track=spec.calendar_track, cost_case_id=spec.cost_case_id,
                            tp_r=h2_configs[spec.config_id].tp_r,
                            prior_month_spreads=spreads_map, slippage_mult=slip_mult, commission_mult=comm_mult,
                            known_calendar=calendar_events,
                        )
                        events.extend(ev_list)
                        if consumed and pos_list:
                            h2_state.record_fill(utc_day, dec.intents[0].level_identity)
                            positions.extend(pos_list)
                            h2_active_until = pos_list[0].exit_utc or datetime.max.replace(tzinfo=timezone.utc)
    except CostInputMissingError as exc:
        manifest = ExperimentManifest(
            run_id=run_id, tier_id=spec.tier_id, hypothesis_id=spec.hypothesis_id,
            config_id=spec.config_id, scenario_id=spec.scenario_id,
            calendar_track=spec.calendar_track, cost_case_id=spec.cost_case_id,
            data_mode=data_mode, disclaimer=EXPLORATORY_DISCLAIMER,
            protocol_sha256=protocol_sha256, config_sha256=cfg_hash,
            input_sha256=input_hash, tzdb_version=tz_ver,
            git_commit=_current_git_commit(), qa_status=EvaluabilityStatus.COST_INPUT_MISSING.value,
            run_fingerprint=run_fp, notes=(str(exc),),
        )
        return ReplayRunOutput(manifest, (), (), None)

    metrics = compute_metrics(
        positions, run_id=run_id, scope_label=f"{spec.tier_id}:{spec.config_id}:{spec.scenario_id}",
        excluded_days=len(effective_not_eval),
    )
    manifest = ExperimentManifest(
        run_id=run_id, tier_id=spec.tier_id, hypothesis_id=spec.hypothesis_id,
        config_id=spec.config_id, scenario_id=spec.scenario_id,
        calendar_track=spec.calendar_track, cost_case_id=spec.cost_case_id,
        data_mode=data_mode, disclaimer=EXPLORATORY_DISCLAIMER,
        protocol_sha256=protocol_sha256, config_sha256=cfg_hash,
        input_sha256=input_hash, tzdb_version=tz_ver,
        git_commit=_current_git_commit(), qa_status="SYNTHETIC_PRE_QA",
        run_fingerprint=run_fp,
    )
    return ReplayRunOutput(manifest, tuple(positions), tuple(events), metrics)
