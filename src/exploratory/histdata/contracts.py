"""Shared typed contracts, Decimal helpers, and canonical hashes for HistData exploratory research."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, is_dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any

DATASET_ID = "HISTDATA-XAUUSD-ASCII-TICK-V1"
EXPLORATORY_DISCLAIMER = "EXPLORATORY_ONLY"
NO_TICK_GRID_FLAG = "NO_TICK_GRID_APPROXIMATION"
CALENDAR_NON_PIT_FLAG = "RETROSPECTIVE_NON_PIT"

TZ_SCENARIO_PROVIDER_EST = "TZ-PROVIDER-EST"
TZ_SCENARIO_NEW_YORK = "TZ-NEW-YORK"
TIMEZONE_SCENARIO_IDS = (TZ_SCENARIO_PROVIDER_EST, TZ_SCENARIO_NEW_YORK)

LONDON_TZ_NAME = "Europe/London"
NEW_YORK_TZ_NAME = "America/New_York"
UTC_TZ_NAME = "UTC"

TRACK_BASE_NO_NEWS = "BASE-NO-NEWS"
TRACK_CAL_RETRO = "CAL-RETRO"

WARMUP_MIN_D1 = 100
WARMUP_MIN_M15 = 200


class EvaluabilityStatus(str, Enum):
    EVALUABLE = "EVALUABLE"
    NOT_EVALUABLE = "NOT_EVALUABLE"
    WARMUP_INSUFFICIENT = "WARMUP_INSUFFICIENT"
    DATA_PARTIAL = "DATA_PARTIAL"
    BLOCKED_EVIDENCE = "BLOCKED_EVIDENCE"
    COST_INPUT_MISSING = "COST_INPUT_MISSING"
    CALENDAR_INPUT_MISSING = "CALENDAR_INPUT_MISSING"
    AMBIGUOUS_EXECUTION = "AMBIGUOUS_EXECUTION"
    ENTRY_INVALIDATED_BY_GAP = "ENTRY_INVALIDATED_BY_GAP"
    INCOMPLETE_POSITION = "INCOMPLETE_POSITION"
    ASIA_RANGE_INCOMPLETE = "ASIA_RANGE_INCOMPLETE"
    EXECUTION_BLOCKED_PRE_QA = "EXECUTION_BLOCKED_PRE_QA"


class DataGapClass(str, Enum):
    ARCHIVE_MISSING = "ARCHIVE_MISSING"
    DOWNLOAD_ERROR = "DOWNLOAD_ERROR"
    PARSE_ERROR = "PARSE_ERROR"
    PROVIDER_REPORTED_GAP = "PROVIDER_REPORTED_GAP"
    UNCLASSIFIED_GAP = "UNCLASSIFIED_GAP"
    MARKET_CLOSED_AUTHORITY = "MARKET_CLOSED_AUTHORITY"


class Direction(str, Enum):
    LONG = "LONG"
    SHORT = "SHORT"


class OrderType(str, Enum):
    MARKET = "MARKET"
    BUY_STOP = "BUY_STOP"
    SELL_STOP = "SELL_STOP"


class ExitReason(str, Enum):
    TP = "TP"
    SL = "SL"
    TIME_EXIT = "TIME_EXIT"
    AMBIGUOUS_BOUND = "AMBIGUOUS_BOUND"
    UNCLOSED = "UNCLOSED"


def parse_decimal(value: str | int | Decimal, label: str = "value") -> Decimal:
    """Parse exact finite Decimal from string, int, or Decimal; reject binary float."""
    if isinstance(value, bool) or isinstance(value, float):
        raise ValueError(f"{label}: binary float and bool are disallowed; supply str/int/Decimal")
    try:
        dec = value if isinstance(value, Decimal) else Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{label}: invalid Decimal {value!r}") from exc
    if not dec.is_finite():
        raise ValueError(f"{label}: non-finite Decimal {value!r}")
    return dec


def decimal_to_canonical_str(value: Decimal) -> str:
    """Format finite Decimal canonically without scientific notation or redundant trailing zeros."""
    if not isinstance(value, Decimal) or not value.is_finite():
        raise ValueError(f"expected finite Decimal, got {value!r}")
    if value == 0:
        return "0"
    normalized = value.normalize()
    text = format(normalized, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def _canonicalize(obj: Any) -> Any:
    if isinstance(obj, Enum):
        return obj.value
    if isinstance(obj, Decimal):
        return decimal_to_canonical_str(obj)
    if isinstance(obj, datetime):
        if obj.tzinfo is None:
            raise ValueError("naive datetime disallowed in canonical serialization")
        utc_dt = obj.astimezone(timezone.utc)
        return utc_dt.isoformat().replace("+00:00", "Z")
    if isinstance(obj, date):
        return obj.isoformat()
    if is_dataclass(obj) and not isinstance(obj, type):
        return {k: _canonicalize(v) for k, v in asdict(obj).items()}
    if isinstance(obj, dict):
        return {str(k): _canonicalize(v) for k, v in sorted(obj.items(), key=lambda kv: str(kv[0]))}
    if isinstance(obj, (list, tuple)):
        return [_canonicalize(item) for item in obj]
    return obj


def canonical_json_bytes(obj: Any) -> bytes:
    """Serialize any supported contract structure into deterministic UTF-8 JSON bytes."""
    normalized = _canonicalize(obj)
    return json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def canonical_sha256(obj: Any) -> str:
    """Compute SHA-256 hex digest of canonical_json_bytes(obj)."""
    return hashlib.sha256(canonical_json_bytes(obj)).hexdigest()


@dataclass(frozen=True)
class SourceRef:
    dataset_id: str
    source_month: str
    source_member: str
    source_timestamp_text: str
    source_row_seq: int
    archive_sha256: str


@dataclass(frozen=True)
class Quote:
    source_timestamp_text: str
    source_row_seq: int
    bid: Decimal
    ask: Decimal
    source_volume_raw: Decimal
    normalized_volume: Decimal | None
    timestamp_utc: datetime
    scenario_id: str
    utc_offset_seconds: int
    fold: int
    ambiguous: bool
    nonexistent: bool
    tzdb_version: str
    conversion_config_hash: str
    source_ref: SourceRef | None = None


@dataclass(frozen=True)
class Bar:
    timeframe: str
    open_utc: datetime
    close_utc: datetime
    open_bid: Decimal
    high_bid: Decimal
    low_bid: Decimal
    close_bid: Decimal
    complete: bool
    evaluability: EvaluabilityStatus | str
    tick_count: int
    source_refs: tuple[SourceRef, ...] = ()


@dataclass(frozen=True)
class CalendarEvent:
    event_id: str
    currency: str
    impact: str
    scheduled_utc: datetime
    title: str
    source_id: str
    non_pit_flag: str = CALENDAR_NON_PIT_FLAG


@dataclass(frozen=True)
class MarketSnapshot:
    decision_utc: datetime
    scenario_id: str
    asia_high: Decimal | None
    asia_low: Decimal | None
    asia_complete: bool
    atr_d1_prev: Decimal | None
    pdh: Decimal | None
    pdl: Decimal | None
    prev_close: Decimal | None
    d1_complete: bool
    closed_m15_bar: Bar | None
    atr_m15_current: Decimal | None
    known_calendar: tuple[CalendarEvent, ...]
    active_h1_position: bool
    active_h2_position: bool
    evaluability: EvaluabilityStatus | str = EvaluabilityStatus.EVALUABLE
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class OrderIntent:
    hypothesis_id: str
    config_id: str
    signal_identity: str
    signal_utc: datetime
    direction: Direction | str
    order_type: OrderType | str
    planned_entry: Decimal
    initial_sl: Decimal
    initial_tp: Decimal
    planned_r_distance: Decimal
    expiry_utc: datetime | None
    oco_group: str | None
    level_identity: str
    no_tick_grid_flag: str = NO_TICK_GRID_FLAG


@dataclass(frozen=True)
class StrategyDecision:
    hypothesis_id: str
    config_id: str
    decision_utc: datetime
    action: str
    intents: tuple[OrderIntent, ...]
    skip_reasons: tuple[str, ...]
    evaluability: EvaluabilityStatus | str = EvaluabilityStatus.EVALUABLE


@dataclass(frozen=True)
class ExecutionEvent:
    event_utc: datetime
    source_row_seq: int
    event_type: str
    signal_identity: str
    direction: Direction | str
    quote_side: str
    planned_price: Decimal
    actual_price: Decimal
    gap_slippage_distance: Decimal
    status: EvaluabilityStatus | str = EvaluabilityStatus.EVALUABLE
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class PositionRecord:
    run_id: str
    tier_id: str
    hypothesis_id: str
    config_id: str
    scenario_id: str
    calendar_track: str
    cost_case_id: str
    signal_identity: str
    signal_utc: datetime
    entry_utc: datetime
    exit_utc: datetime | None
    direction: Direction | str
    planned_entry: Decimal
    actual_entry: Decimal
    initial_sl: Decimal
    initial_tp: Decimal
    actual_exit: Decimal | None
    exit_reason: ExitReason | str
    planned_r_distance: Decimal
    actual_sl_distance: Decimal
    entry_gap_distance: Decimal
    gross_distance: Decimal
    slippage_distance: Decimal
    commission_distance: Decimal
    net_distance: Decimal
    net_r: Decimal | None
    mfe_r: Decimal
    mae_r: Decimal
    holding_seconds: int
    overnight: bool
    status: EvaluabilityStatus | str
    flags: tuple[str, ...] = ()
    ambiguous_net_r_low: Decimal | None = None
    ambiguous_net_r_high: Decimal | None = None


@dataclass(frozen=True)
class MetricsReport:
    run_id: str
    scope_label: str
    trade_count: int
    win_count: int
    loss_count: int
    flat_count: int
    winrate: Decimal | None
    wilson_low: Decimal | None
    wilson_high: Decimal | None
    expectancy_mean_r: Decimal | None
    expectancy_median_r: Decimal | None
    profit_factor: str | None
    avg_win_r: Decimal | None
    avg_loss_r: Decimal | None
    realized_payoff_ratio: Decimal | None
    cumulative_r: Decimal
    max_drawdown_r: Decimal
    max_win_streak: int
    max_loss_streak: int
    exposure_ratio: Decimal
    trades_per_month: Decimal
    ambiguous_count: int
    incomplete_count: int
    excluded_days: int
    total_gross_distance: Decimal
    total_slippage_distance: Decimal
    total_commission_distance: Decimal
    total_net_distance: Decimal
    disclaimer: str = EXPLORATORY_DISCLAIMER


Metrics = MetricsReport


@dataclass(frozen=True)
class ExperimentManifest:
    run_id: str
    tier_id: str
    hypothesis_id: str
    config_id: str
    scenario_id: str
    calendar_track: str
    cost_case_id: str
    data_mode: str
    disclaimer: str
    protocol_sha256: str
    config_sha256: str
    input_sha256: str
    tzdb_version: str
    git_commit: str
    qa_status: str
    run_fingerprint: str
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class SyntheticFixtureSpec:
    fixture_id: str
    scenario_id: str
    description: str
    quotes: tuple[Quote, ...]
    calendar_events: tuple[CalendarEvent, ...] = ()
    expected_status: EvaluabilityStatus | str = EvaluabilityStatus.EVALUABLE
