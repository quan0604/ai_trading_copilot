"""Quote-side execution simulator and price-distance R ledger (no broker tick rounding or lot sizing)."""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Mapping, Sequence

from .contracts import (
    NO_TICK_GRID_FLAG,
    TRACK_CAL_RETRO,
    CalendarEvent,
    Direction,
    EvaluabilityStatus,
    ExecutionEvent,
    ExitReason,
    OrderIntent,
    PositionRecord,
    Quote,
)
from .normalization import _previous_month


class CostInputMissingError(RuntimeError):
    """Raised when lagged m-1 completed source month median spread is missing."""


def _resolve_fill_cost(
    q: Quote,
    mult: Decimal,
    prior_month_spreads: Mapping[str, Decimal | None] | None,
    fallback: Decimal,
) -> Decimal:
    if prior_month_spreads is None or mult == 0:
        return fallback
    src_month = q.source_ref.source_month if q.source_ref else q.timestamp_utc.strftime("%Y-%m")
    prev_m = _previous_month(src_month)
    ref = prior_month_spreads.get(prev_m)
    if ref is None:
        raise CostInputMissingError(f"missing prior source month spread {prev_m} for {src_month}")
    return mult * ref


def _exit_quote_price(q: Quote, direction: Direction | str) -> Decimal:
    return q.bid if direction == Direction.LONG else q.ask


def _entry_quote_price(q: Quote, direction: Direction | str) -> Decimal:
    return q.ask if direction == Direction.LONG else q.bid


def _time_exit_target(entry_utc: datetime, early_close_utc: datetime | None) -> tuple[datetime, datetime | None]:
    utc_day = entry_utc.astimezone(timezone.utc).date()
    std_exit = datetime.combine(utc_day, time(20, 0, 0), tzinfo=timezone.utc)
    if early_close_utc is not None and early_close_utc < std_exit:
        return early_close_utc - timedelta(minutes=1), early_close_utc
    return std_exit, None


def _track_open_position(
    *,
    run_id: str,
    tier_id: str,
    intent: OrderIntent,
    scenario_id: str,
    calendar_track: str,
    cost_case_id: str,
    entry_quote: Quote,
    remaining_quotes: Sequence[Quote],
    slippage_per_market_fill: Decimal = Decimal("0"),
    commission_round_trip: Decimal = Decimal("0"),
    prior_month_spreads: Mapping[str, Decimal | None] | None = None,
    slippage_mult: Decimal = Decimal("0"),
    commission_mult: Decimal = Decimal("0"),
    early_close_utc: datetime | None = None,
    extra_flags: tuple[str, ...] = (),
) -> tuple[PositionRecord, list[ExecutionEvent]]:
    direction = Direction(intent.direction)
    actual_entry = _entry_quote_price(entry_quote, direction)
    planned_r = intent.planned_r_distance
    if planned_r <= 0:
        raise ValueError(f"planned_r_distance must be > 0, got {planned_r}")
    entry_slip = _resolve_fill_cost(entry_quote, slippage_mult, prior_month_spreads, slippage_per_market_fill)
    resolved_comm = _resolve_fill_cost(entry_quote, commission_mult, prior_month_spreads, commission_round_trip)

    if direction == Direction.LONG:
        entry_gap = max(Decimal("0"), actual_entry - intent.planned_entry)
        actual_sl_dist = actual_entry - intent.initial_sl
    else:
        entry_gap = max(Decimal("0"), intent.planned_entry - actual_entry)
        actual_sl_dist = intent.initial_sl - actual_entry

    events: list[ExecutionEvent] = [
        ExecutionEvent(
            event_utc=entry_quote.timestamp_utc,
            source_row_seq=entry_quote.source_row_seq,
            event_type="ENTRY_FILL",
            signal_identity=intent.signal_identity,
            direction=direction,
            quote_side="ASK" if direction == Direction.LONG else "BID",
            planned_price=intent.planned_entry,
            actual_price=actual_entry,
            gap_slippage_distance=entry_gap,
        )
    ]

    time_exit_start, early_hard_end = _time_exit_target(entry_quote.timestamp_utc, early_close_utc)
    mfe_dist = Decimal("0")
    mae_dist = Decimal("0")
    exit_quote: Quote | None = None
    exit_reason = ExitReason.UNCLOSED
    exit_planned_px = Decimal("0")

    for q in remaining_quotes:
        ex_px = _exit_quote_price(q, direction)
        favorable = (ex_px - actual_entry) if direction == Direction.LONG else (actual_entry - ex_px)
        adverse = -favorable
        if favorable > mfe_dist:
            mfe_dist = favorable
        if adverse > mae_dist:
            mae_dist = adverse

        hit_sl = (ex_px <= intent.initial_sl) if direction == Direction.LONG else (ex_px >= intent.initial_sl)
        hit_tp = (ex_px >= intent.initial_tp) if direction == Direction.LONG else (ex_px <= intent.initial_tp)

        if hit_sl:
            exit_quote = q
            exit_reason = ExitReason.SL
            exit_planned_px = intent.initial_sl
            break
        if hit_tp:
            exit_quote = q
            exit_reason = ExitReason.TP
            exit_planned_px = intent.initial_tp
            break
        if q.timestamp_utc >= time_exit_start:
            if early_hard_end is None or q.timestamp_utc < early_hard_end:
                exit_quote = q
                exit_reason = ExitReason.TIME_EXIT
                exit_planned_px = ex_px
                break

    if exit_quote is None:
        return (
            PositionRecord(
                run_id=run_id,
                tier_id=tier_id,
                hypothesis_id=intent.hypothesis_id,
                config_id=intent.config_id,
                scenario_id=scenario_id,
                calendar_track=calendar_track,
                cost_case_id=cost_case_id,
                signal_identity=intent.signal_identity,
                signal_utc=intent.signal_utc,
                entry_utc=entry_quote.timestamp_utc,
                exit_utc=None,
                direction=direction,
                planned_entry=intent.planned_entry,
                actual_entry=actual_entry,
                initial_sl=intent.initial_sl,
                initial_tp=intent.initial_tp,
                actual_exit=None,
                exit_reason=ExitReason.UNCLOSED,
                planned_r_distance=planned_r,
                actual_sl_distance=actual_sl_dist,
                entry_gap_distance=entry_gap,
                gross_distance=Decimal("0"),
                slippage_distance=entry_slip,
                commission_distance=resolved_comm,
                net_distance=Decimal("0"),
                net_r=None,
                mfe_r=mfe_dist / planned_r,
                mae_r=mae_dist / planned_r,
                holding_seconds=0,
                overnight=False,
                status=EvaluabilityStatus.INCOMPLETE_POSITION,
                flags=(NO_TICK_GRID_FLAG, *extra_flags),
            ),
            events,
        )

    actual_exit = _exit_quote_price(exit_quote, direction)
    gross_dist = (actual_exit - actual_entry) if direction == Direction.LONG else (actual_entry - actual_exit)
    # TP limit incurs 0 exit slippage; market entry + SL/Time Exit each incur fill slippage from their quote's m-1 month
    exit_slip = (
        Decimal("0")
        if exit_reason == ExitReason.TP
        else _resolve_fill_cost(exit_quote, slippage_mult, prior_month_spreads, slippage_per_market_fill)
    )
    total_slip = entry_slip + exit_slip
    net_dist = gross_dist - total_slip - resolved_comm
    net_r = net_dist / planned_r
    holding_sec = int((exit_quote.timestamp_utc - entry_quote.timestamp_utc).total_seconds())
    overnight = exit_quote.timestamp_utc.date() != entry_quote.timestamp_utc.date()

    events.append(
        ExecutionEvent(
            event_utc=exit_quote.timestamp_utc,
            source_row_seq=exit_quote.source_row_seq,
            event_type=f"EXIT_{exit_reason.value}",
            signal_identity=intent.signal_identity,
            direction=direction,
            quote_side="BID" if direction == Direction.LONG else "ASK",
            planned_price=exit_planned_px,
            actual_price=actual_exit,
            gap_slippage_distance=Decimal("0"),
        )
    )
    return (
        PositionRecord(
            run_id=run_id,
            tier_id=tier_id,
            hypothesis_id=intent.hypothesis_id,
            config_id=intent.config_id,
            scenario_id=scenario_id,
            calendar_track=calendar_track,
            cost_case_id=cost_case_id,
            signal_identity=intent.signal_identity,
            signal_utc=intent.signal_utc,
            entry_utc=entry_quote.timestamp_utc,
            exit_utc=exit_quote.timestamp_utc,
            direction=direction,
            planned_entry=intent.planned_entry,
            actual_entry=actual_entry,
            initial_sl=intent.initial_sl,
            initial_tp=intent.initial_tp,
            actual_exit=actual_exit,
            exit_reason=exit_reason,
            planned_r_distance=planned_r,
            actual_sl_distance=actual_sl_dist,
            entry_gap_distance=entry_gap,
            gross_distance=gross_dist,
            slippage_distance=total_slip,
            commission_distance=resolved_comm,
            net_distance=net_dist,
            net_r=net_r,
            mfe_r=mfe_dist / planned_r,
            mae_r=mae_dist / planned_r,
            holding_seconds=holding_sec,
            overnight=overnight,
            status=EvaluabilityStatus.EVALUABLE,
            flags=(NO_TICK_GRID_FLAG, *extra_flags),
        ),
        events,
    )


def simulate_h1_day(
    oco_intents: Sequence[OrderIntent],
    quotes_from_lo: Sequence[Quote],
    *,
    run_id: str,
    tier_id: str,
    scenario_id: str,
    calendar_track: str,
    cost_case_id: str,
    slippage_per_market_fill: Decimal = Decimal("0"),
    commission_round_trip: Decimal = Decimal("0"),
    prior_month_spreads: Mapping[str, Decimal | None] | None = None,
    slippage_mult: Decimal = Decimal("0"),
    commission_mult: Decimal = Decimal("0"),
    early_close_utc: datetime | None = None,
) -> tuple[list[PositionRecord], list[ExecutionEvent]]:
    """Simulate an H1 OCO pair across quotes starting at/after LO_utc."""
    if len(oco_intents) != 2:
        raise ValueError("H1 requires exactly 2 OCO intents (LONG and SHORT)")
    long_intent = next(i for i in oco_intents if i.direction == Direction.LONG)
    short_intent = next(i for i in oco_intents if i.direction == Direction.SHORT)
    expiry = long_intent.expiry_utc
    assert expiry is not None

    events: list[ExecutionEvent] = []
    for idx, q in enumerate(quotes_from_lo):
        if q.timestamp_utc < long_intent.signal_utc:
            continue
        if q.timestamp_utc >= expiry:
            events.append(
                ExecutionEvent(
                    event_utc=q.timestamp_utc,
                    source_row_seq=q.source_row_seq,
                    event_type="EXPIRED",
                    signal_identity=long_intent.oco_group or long_intent.signal_identity,
                    direction=Direction.LONG,
                    quote_side="NONE",
                    planned_price=long_intent.planned_entry,
                    actual_price=q.bid,
                    gap_slippage_distance=Decimal("0"),
                )
            )
            return [], events

        buy_hit = q.ask >= long_intent.planned_entry
        sell_hit = q.bid <= short_intent.planned_entry

        if buy_hit and sell_hit:
            pos_long, ev_l = _track_open_position(
                run_id=run_id, tier_id=tier_id, intent=long_intent, scenario_id=scenario_id,
                calendar_track=calendar_track, cost_case_id=cost_case_id, entry_quote=q,
                remaining_quotes=quotes_from_lo[idx + 1 :],
                slippage_per_market_fill=slippage_per_market_fill,
                commission_round_trip=commission_round_trip,
                prior_month_spreads=prior_month_spreads,
                slippage_mult=slippage_mult,
                commission_mult=commission_mult,
                early_close_utc=early_close_utc,
            )
            pos_short, ev_s = _track_open_position(
                run_id=run_id, tier_id=tier_id, intent=short_intent, scenario_id=scenario_id,
                calendar_track=calendar_track, cost_case_id=cost_case_id, entry_quote=q,
                remaining_quotes=quotes_from_lo[idx + 1 :],
                slippage_per_market_fill=slippage_per_market_fill,
                commission_round_trip=commission_round_trip,
                prior_month_spreads=prior_month_spreads,
                slippage_mult=slippage_mult,
                commission_mult=commission_mult,
                early_close_utc=early_close_utc,
            )
            r_vals = [r for r in (pos_long.net_r, pos_short.net_r) if r is not None]
            if len(r_vals) == 2:
                low_r, high_r = min(r_vals), max(r_vals)
                chosen = pos_long if pos_long.net_r == low_r else pos_short
                chosen_ev = ev_l if chosen is pos_long else ev_s
            else:
                low_r = high_r = None
                chosen = pos_long if pos_long.net_r is None else pos_short
                chosen_ev = ev_l if chosen is pos_long else ev_s
            amb_pos = replace(
                chosen,
                exit_reason=ExitReason.AMBIGUOUS_BOUND if chosen.net_r is not None else ExitReason.UNCLOSED,
                status=EvaluabilityStatus.AMBIGUOUS_EXECUTION,
                ambiguous_net_r_low=low_r,
                ambiguous_net_r_high=high_r,
                flags=(*chosen.flags, "OCO_DUAL_TRIGGER"),
            )
            return [amb_pos], chosen_ev

        if buy_hit or sell_hit:
            chosen_intent = long_intent if buy_hit else short_intent
            pos, pos_events = _track_open_position(
                run_id=run_id, tier_id=tier_id, intent=chosen_intent, scenario_id=scenario_id,
                calendar_track=calendar_track, cost_case_id=cost_case_id, entry_quote=q,
                remaining_quotes=quotes_from_lo[idx + 1 :],
                slippage_per_market_fill=slippage_per_market_fill,
                commission_round_trip=commission_round_trip,
                prior_month_spreads=prior_month_spreads,
                slippage_mult=slippage_mult,
                commission_mult=commission_mult,
                early_close_utc=early_close_utc,
            )
            return [pos], pos_events

    return [], events


def simulate_h2_day(
    intent: OrderIntent,
    quotes_from_entry: Sequence[Quote],
    *,
    run_id: str,
    tier_id: str,
    scenario_id: str,
    calendar_track: str,
    cost_case_id: str,
    tp_r: Decimal = Decimal("2.0"),
    slippage_per_market_fill: Decimal = Decimal("0"),
    commission_round_trip: Decimal = Decimal("0"),
    prior_month_spreads: Mapping[str, Decimal | None] | None = None,
    slippage_mult: Decimal = Decimal("0"),
    commission_mult: Decimal = Decimal("0"),
    known_calendar: Sequence[CalendarEvent] = (),
    early_close_utc: datetime | None = None,
) -> tuple[list[PositionRecord], list[ExecutionEvent], bool]:
    """Simulate an H2 market order strictly inside open_utc(i+1) bar, enforcing gap & news checks."""
    entry_window_end = intent.signal_utc + timedelta(minutes=15)
    entry_idx: int | None = None
    for idx, q in enumerate(quotes_from_entry):
        if q.timestamp_utc >= entry_window_end:
            break
        if q.timestamp_utc >= intent.signal_utc:
            entry_idx = idx
            break
    if entry_idx is None:
        return [], [], False

    entry_q = quotes_from_entry[entry_idx]
    direction = Direction(intent.direction)
    if calendar_track == TRACK_CAL_RETRO:
        if any(
            ev.currency.upper() == "USD"
            and ev.impact.upper() == "HIGH"
            and abs(ev.scheduled_utc - entry_q.timestamp_utc) <= timedelta(minutes=30)
            for ev in known_calendar
        ):
            ev_news = ExecutionEvent(
                event_utc=entry_q.timestamp_utc,
                source_row_seq=entry_q.source_row_seq,
                event_type="ENTRY_BLOCKED_NEWS",
                signal_identity=intent.signal_identity,
                direction=direction,
                quote_side="NONE",
                planned_price=intent.planned_entry,
                actual_price=entry_q.bid,
                gap_slippage_distance=Decimal("0"),
            )
            return [], [ev_news], False
    # Verify both entry side and executable exit side have not already reached/crossed SL (R1-T10)
    if direction == Direction.LONG:
        valid_entry = entry_q.ask > intent.initial_sl and entry_q.bid > intent.initial_sl
        planned_entry = entry_q.ask
    else:
        valid_entry = entry_q.bid < intent.initial_sl and entry_q.ask < intent.initial_sl
        planned_entry = entry_q.bid

    if not valid_entry:
        ev = ExecutionEvent(
            event_utc=entry_q.timestamp_utc,
            source_row_seq=entry_q.source_row_seq,
            event_type="ENTRY_REJECTED",
            signal_identity=intent.signal_identity,
            direction=direction,
            quote_side="ASK" if direction == Direction.LONG else "BID",
            planned_price=planned_entry,
            actual_price=planned_entry,
            gap_slippage_distance=Decimal("0"),
            status=EvaluabilityStatus.ENTRY_INVALIDATED_BY_GAP,
        )
        return [], [ev], False

    planned_r = abs(planned_entry - intent.initial_sl)
    tp = (planned_entry + tp_r * planned_r) if direction == Direction.LONG else (planned_entry - tp_r * planned_r)
    issued_intent = OrderIntent(
        hypothesis_id=intent.hypothesis_id,
        config_id=intent.config_id,
        signal_identity=intent.signal_identity,
        signal_utc=intent.signal_utc,
        direction=direction,
        order_type=intent.order_type,
        planned_entry=planned_entry,
        initial_sl=intent.initial_sl,
        initial_tp=tp,
        planned_r_distance=planned_r,
        expiry_utc=intent.expiry_utc,
        oco_group=intent.oco_group,
        level_identity=intent.level_identity,
        no_tick_grid_flag=intent.no_tick_grid_flag,
    )
    pos, events = _track_open_position(
        run_id=run_id, tier_id=tier_id, intent=issued_intent, scenario_id=scenario_id,
        calendar_track=calendar_track, cost_case_id=cost_case_id, entry_quote=entry_q,
        remaining_quotes=quotes_from_entry[entry_idx + 1 :],
        slippage_per_market_fill=slippage_per_market_fill,
        commission_round_trip=commission_round_trip,
        prior_month_spreads=prior_month_spreads,
        slippage_mult=slippage_mult,
        commission_mult=commission_mult,
        early_close_utc=early_close_utc,
    )
    return [pos], events, True
