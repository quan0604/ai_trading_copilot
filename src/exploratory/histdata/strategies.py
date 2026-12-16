"""H1 (Asian Range London Breakout) and H2 (Previous Day Liquidity Sweep) strategy engines."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from .contracts import (
    NO_TICK_GRID_FLAG,
    TRACK_CAL_RETRO,
    CalendarEvent,
    Direction,
    EvaluabilityStatus,
    MarketSnapshot,
    OrderIntent,
    OrderType,
    Quote,
    StrategyDecision,
    parse_decimal,
)
from .market import london_open_utc


@dataclass(frozen=True)
class H1Config:
    config_id: str
    tp_r: Decimal
    sl_mode: str  # "midpoint" | "opposite_edge"
    window_hours: int


@dataclass(frozen=True)
class H2Config:
    config_id: str
    tp_r: Decimal
    delta_atr: Decimal
    level_set: str  # "PDH/PDL" | "PDH/PDL + Asia"
    sl_buffer_atr: Decimal


@dataclass
class H1State:
    traded_dates: set[date] = field(default_factory=set)


@dataclass
class H2State:
    used_levels_by_day: dict[date, set[str]] = field(default_factory=dict)
    trades_by_day: dict[date, int] = field(default_factory=dict)

    def record_fill(self, utc_day: date, level_identity: str) -> None:
        self.used_levels_by_day.setdefault(utc_day, set()).add(level_identity)
        self.trades_by_day[utc_day] = self.trades_by_day.get(utc_day, 0) + 1


def load_h1_grid(path: str | Path) -> list[H1Config]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [
        H1Config(
            config_id=c["config_id"],
            tp_r=parse_decimal(c["tp_r"], "tp_r"),
            sl_mode=c["sl_mode"],
            window_hours=int(c["window_hours"]),
        )
        for c in data["cells"]
    ]


def load_h2_grid(path: str | Path) -> list[H2Config]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [
        H2Config(
            config_id=c["config_id"],
            tp_r=parse_decimal(c["tp_r"], "tp_r"),
            delta_atr=parse_decimal(c["delta_atr"], "delta_atr"),
            level_set=c["level_set"],
            sl_buffer_atr=parse_decimal(c["sl_buffer_atr"], "sl_buffer_atr"),
        )
        for c in data["cells"]
    ]


def _is_usd_high(ev: CalendarEvent) -> bool:
    return ev.currency.upper() == "USD" and ev.impact.upper() == "HIGH"


def evaluate_h1(
    snapshot: MarketSnapshot,
    state: H1State,
    cfg: H1Config,
    *,
    calendar_track: str = "BASE-NO-NEWS",
) -> StrategyDecision:
    """Evaluate H1 OCO setup at LO_utc using strictly closed Asia M5 and prior D1 ATR."""
    day_utc = snapshot.decision_utc.astimezone(timezone.utc).date()
    lo_u = london_open_utc(day_utc)

    if snapshot.evaluability != EvaluabilityStatus.EVALUABLE:
        return StrategyDecision("H1", cfg.config_id, snapshot.decision_utc, "SKIP", (), (str(snapshot.evaluability),), snapshot.evaluability)
    if snapshot.decision_utc != lo_u:
        return StrategyDecision("H1", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("OUTSIDE_LO_DECISION",))
    if snapshot.active_h1_position or day_utc in state.traded_dates:
        return StrategyDecision("H1", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("H1_DAILY_CAP_OR_OPEN",))
    if not snapshot.asia_complete or snapshot.asia_high is None or snapshot.asia_low is None:
        return StrategyDecision("H1", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("ASIA_RANGE_INCOMPLETE",), EvaluabilityStatus.ASIA_RANGE_INCOMPLETE)
    if not snapshot.d1_complete or snapshot.atr_d1_prev is None or snapshot.atr_d1_prev <= 0:
        return StrategyDecision("H1", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("D1_ATR_INCOMPLETE",), EvaluabilityStatus.NOT_EVALUABLE)

    asia_range = snapshot.asia_high - snapshot.asia_low
    if asia_range <= 0:
        return StrategyDecision("H1", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("ZERO_ASIA_RANGE",))
    if asia_range < Decimal("0.5") * snapshot.atr_d1_prev or asia_range > Decimal("2.0") * snapshot.atr_d1_prev:
        return StrategyDecision("H1", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("ATR_RANGE_FILTER",))

    expiry = lo_u + timedelta(hours=cfg.window_hours)
    if calendar_track == TRACK_CAL_RETRO:
        if any(_is_usd_high(ev) and lo_u <= ev.scheduled_utc <= expiry for ev in snapshot.known_calendar):
            return StrategyDecision("H1", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("CAL_RETRO_NEWS_BLOCK",))

    buf = Decimal("0.05") * asia_range
    buy_entry = snapshot.asia_high + buf
    sell_entry = snapshot.asia_low - buf
    midpoint = (snapshot.asia_high + snapshot.asia_low) / Decimal("2")

    if cfg.sl_mode == "midpoint":
        buy_sl = midpoint
        sell_sl = midpoint
    elif cfg.sl_mode == "opposite_edge":
        buy_sl = snapshot.asia_low
        sell_sl = snapshot.asia_high
    else:
        raise ValueError(f"unsupported sl_mode: {cfg.sl_mode!r}")

    buy_r = abs(buy_entry - buy_sl)
    sell_r = abs(sell_entry - sell_sl)
    buy_tp = buy_entry + cfg.tp_r * buy_r
    sell_tp = sell_entry - cfg.tp_r * sell_r

    oco_group = f"H1:{day_utc.isoformat()}:{cfg.config_id}"
    intents = (
        OrderIntent(
            hypothesis_id="H1",
            config_id=cfg.config_id,
            signal_identity=f"{oco_group}:LONG",
            signal_utc=lo_u,
            direction=Direction.LONG,
            order_type=OrderType.BUY_STOP,
            planned_entry=buy_entry,
            initial_sl=buy_sl,
            initial_tp=buy_tp,
            planned_r_distance=buy_r,
            expiry_utc=expiry,
            oco_group=oco_group,
            level_identity="ASIA_HIGH",
            no_tick_grid_flag=NO_TICK_GRID_FLAG,
        ),
        OrderIntent(
            hypothesis_id="H1",
            config_id=cfg.config_id,
            signal_identity=f"{oco_group}:SHORT",
            signal_utc=lo_u,
            direction=Direction.SHORT,
            order_type=OrderType.SELL_STOP,
            planned_entry=sell_entry,
            initial_sl=sell_sl,
            initial_tp=sell_tp,
            planned_r_distance=sell_r,
            expiry_utc=expiry,
            oco_group=oco_group,
            level_identity="ASIA_LOW",
            no_tick_grid_flag=NO_TICK_GRID_FLAG,
        ),
    )
    return StrategyDecision("H1", cfg.config_id, snapshot.decision_utc, "PLACE_OCO", intents, ())


def evaluate_h2(
    snapshot: MarketSnapshot,
    state: H2State,
    cfg: H2Config,
    *,
    calendar_track: str = "BASE-NO-NEWS",
    entry_quote: Quote | None = None,
) -> StrategyDecision:
    """Evaluate H2 sweep & reclaim on closed M15 bar in [07:00Z..16:45Z] open window."""
    if snapshot.evaluability != EvaluabilityStatus.EVALUABLE:
        return StrategyDecision("H2", cfg.config_id, snapshot.decision_utc, "SKIP", (), (str(snapshot.evaluability),), snapshot.evaluability)
    if snapshot.active_h2_position:
        return StrategyDecision("H2", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("H2_CONCURRENT_POSITION",))

    bar = snapshot.closed_m15_bar
    if bar is None or not bar.complete or bar.close_utc != snapshot.decision_utc:
        return StrategyDecision("H2", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("NO_CLOSED_M15_BAR",))

    bar_open_t = bar.open_utc.astimezone(timezone.utc).time()
    if bar_open_t < time(7, 0) or bar_open_t > time(16, 45):
        return StrategyDecision("H2", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("OUTSIDE_H2_WINDOW",))
    if not snapshot.d1_complete or snapshot.pdh is None or snapshot.pdl is None:
        return StrategyDecision("H2", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("PDH_PDL_INCOMPLETE",), EvaluabilityStatus.NOT_EVALUABLE)
    if snapshot.atr_m15_current is None or snapshot.atr_m15_current <= 0:
        return StrategyDecision("H2", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("M15_ATR_INCOMPLETE",), EvaluabilityStatus.NOT_EVALUABLE)

    utc_day = bar.close_utc.astimezone(timezone.utc).date()
    if state.trades_by_day.get(utc_day, 0) >= 2:
        return StrategyDecision("H2", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("H2_DAILY_QUOTA_FULL",))

    lo_u = london_open_utc(bar.open_utc.astimezone(timezone.utc).date())
    high_levels: list[tuple[str, Decimal, int]] = [("PDH", snapshot.pdh, 1)]
    low_levels: list[tuple[str, Decimal, int]] = [("PDL", snapshot.pdl, 1)]
    if cfg.level_set == "PDH/PDL + Asia" and bar.open_utc >= lo_u:
        if not snapshot.asia_complete:
            return StrategyDecision("H2", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("ASIA_RANGE_INCOMPLETE",), EvaluabilityStatus.ASIA_RANGE_INCOMPLETE)
        if snapshot.asia_high is not None:
            high_levels.append(("ASIA_HIGH", snapshot.asia_high, 0))
        if snapshot.asia_low is not None:
            low_levels.append(("ASIA_LOW", snapshot.asia_low, 0))

    atr = snapshot.atr_m15_current
    pen = cfg.delta_atr * atr
    short_hits = [(name, lvl, prio) for name, lvl, prio in high_levels if bar.high_bid > lvl + pen and bar.close_bid < lvl]
    long_hits = [(name, lvl, prio) for name, lvl, prio in low_levels if bar.low_bid < lvl - pen and bar.close_bid > lvl]

    if short_hits and long_hits:
        return StrategyDecision("H2", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("OPPOSITE_SWEEPS_SAME_BAR",))
    if not short_hits and not long_hits:
        return StrategyDecision("H2", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("NO_SWEEP",))

    if short_hits:
        direction = Direction.SHORT
        chosen_name, _, _ = max(short_hits, key=lambda x: (x[1], x[2]))
        sl = bar.high_bid + cfg.sl_buffer_atr * atr
        ref_entry = entry_quote.bid if entry_quote is not None else bar.close_bid
        planned_r = abs(sl - ref_entry)
        tp = ref_entry - cfg.tp_r * planned_r
    else:
        direction = Direction.LONG
        chosen_name, _, _ = max(long_hits, key=lambda x: (-x[1], x[2]))
        sl = bar.low_bid - cfg.sl_buffer_atr * atr
        ref_entry = entry_quote.ask if entry_quote is not None else bar.close_bid
        planned_r = abs(ref_entry - sl)
        tp = ref_entry + cfg.tp_r * planned_r

    if chosen_name in state.used_levels_by_day.get(utc_day, set()):
        return StrategyDecision("H2", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("LEVEL_DAILY_QUOTA_USED",))

    if calendar_track == TRACK_CAL_RETRO:
        entry_t = bar.close_utc
        if any(
            _is_usd_high(ev)
            and (abs(ev.scheduled_utc - bar.close_utc) <= timedelta(minutes=30) or abs(ev.scheduled_utc - entry_t) <= timedelta(minutes=30))
            for ev in snapshot.known_calendar
        ):
            return StrategyDecision("H2", cfg.config_id, snapshot.decision_utc, "SKIP", (), ("CAL_RETRO_NEWS_BLOCK",))

    sig_id = f"H2:{bar.close_utc.isoformat()}:{chosen_name}:{direction.value}:{cfg.config_id}"
    intent = OrderIntent(
        hypothesis_id="H2",
        config_id=cfg.config_id,
        signal_identity=sig_id,
        signal_utc=bar.close_utc,
        direction=direction,
        order_type=OrderType.MARKET,
        planned_entry=ref_entry,
        initial_sl=sl,
        initial_tp=tp,
        planned_r_distance=planned_r,
        expiry_utc=None,
        oco_group=None,
        level_identity=chosen_name,
        no_tick_grid_flag=NO_TICK_GRID_FLAG,
    )
    return StrategyDecision("H2", cfg.config_id, snapshot.decision_utc, "ENTER_MARKET", (intent,), ())
