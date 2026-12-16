"""Exploratory metrics, Wilson CI, cohort/best-month analysis, fixed-Bid spread stress, and cost lookup."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
from decimal import Decimal
from typing import Mapping, Sequence

from .contracts import (
    EXPLORATORY_DISCLAIMER,
    EvaluabilityStatus,
    MetricsReport,
    PositionRecord,
    Quote,
    parse_decimal,
)
from .normalization import _previous_month

_WILSON_Z = Decimal("1.959963984540054")


def apply_fixed_bid_spread_stress(quote: Quote, multiplier: Decimal) -> Quote:
    """Keep Bid fixed and widen Ask = Bid + multiplier * (Ask - Bid)."""
    if multiplier <= 0:
        raise ValueError("spread multiplier must be positive")
    if multiplier == Decimal("1"):
        return quote
    spread = quote.ask - quote.bid
    return replace(quote, ask=quote.bid + multiplier * spread)


def _decimal_quantile(sorted_vals: Sequence[Decimal], q: Decimal) -> Decimal:
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * Decimal(len(sorted_vals) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - Decimal(lo)
    return sorted_vals[lo] + frac * (sorted_vals[hi] - sorted_vals[lo])


def compute_quote_spread_quantiles(quotes: Sequence[Quote]) -> dict[str, Decimal]:
    """Compute exact Decimal p50/p90/p95/p99/max spread quantiles."""
    if not quotes:
        raise ValueError("cannot compute spread quantiles on empty quote sequence")
    spreads = sorted(q.ask - q.bid for q in quotes)
    return {
        "p50": _decimal_quantile(spreads, Decimal("0.50")),
        "p90": _decimal_quantile(spreads, Decimal("0.90")),
        "p95": _decimal_quantile(spreads, Decimal("0.95")),
        "p99": _decimal_quantile(spreads, Decimal("0.99")),
        "max": spreads[-1],
    }


def resolve_cost_inputs(
    source_month: str,
    cost_case: Mapping[str, str],
    prior_month_spreads: Mapping[str, Decimal | None],
) -> tuple[Decimal, Decimal, Decimal, EvaluabilityStatus]:
    """Resolve spread multiplier, per-fill slippage, and round-trip commission from month m-1 median spread."""
    spread_mult = parse_decimal(cost_case["spread_mult"], "spread_mult")
    slip_mult = parse_decimal(cost_case["slippage_mult"], "slippage_mult")
    comm_mult = parse_decimal(cost_case["commission_mult"], "commission_mult")

    if slip_mult == 0 and comm_mult == 0:
        return spread_mult, Decimal("0"), Decimal("0"), EvaluabilityStatus.EVALUABLE

    prev_month = _previous_month(source_month)
    ref_spread = prior_month_spreads.get(prev_month)
    if ref_spread is None:
        return spread_mult, Decimal("0"), Decimal("0"), EvaluabilityStatus.COST_INPUT_MISSING

    return spread_mult, slip_mult * ref_spread, comm_mult * ref_spread, EvaluabilityStatus.EVALUABLE


def wilson_ci_95(wins: int, total: int) -> tuple[Decimal, Decimal]:
    """Compute exact Decimal Wilson 95% confidence interval for winrate."""
    if total <= 0:
        raise ValueError("total must be positive for Wilson CI")
    n = Decimal(total)
    p = Decimal(wins) / n
    z2 = _WILSON_Z * _WILSON_Z
    denom = Decimal("1") + z2 / n
    center = p + z2 / (Decimal("2") * n)
    rad = _WILSON_Z * ((p * (Decimal("1") - p) + z2 / (Decimal("4") * n)) / n).sqrt()
    low = max(Decimal("0"), (center - rad) / denom)
    high = min(Decimal("1"), (center + rad) / denom)
    return low, high


def _decimal_median(values: Sequence[Decimal]) -> Decimal:
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    if n % 2 == 1:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / Decimal("2")


def compute_metrics(
    positions: Sequence[PositionRecord],
    *,
    run_id: str,
    scope_label: str,
    total_observed_seconds: int = 0,
    months_observed: Decimal = Decimal("1"),
    excluded_days: int = 0,
) -> MetricsReport:
    """Compute price-distance R metrics, Wilson CI, drawdowns, streaks, and cost decomposition."""
    ambiguous_count = sum(1 for p in positions if p.status == EvaluabilityStatus.AMBIGUOUS_EXECUTION)
    incomplete_count = sum(1 for p in positions if p.status == EvaluabilityStatus.INCOMPLETE_POSITION)
    closed = [p for p in positions if p.net_r is not None and p.status != EvaluabilityStatus.INCOMPLETE_POSITION]

    n = len(closed)
    wins = [p.net_r for p in closed if p.net_r is not None and p.net_r > 0]
    losses = [p.net_r for p in closed if p.net_r is not None and p.net_r < 0]
    flats = [p.net_r for p in closed if p.net_r is not None and p.net_r == 0]

    win_count = len(wins)
    loss_count = len(losses)
    flat_count = len(flats)

    if n == 0:
        winrate = wil_lo = wil_hi = mean_r = med_r = pf = None
    else:
        winrate = Decimal(win_count) / Decimal(n)
        wil_lo, wil_hi = wilson_ci_95(win_count, n)
        rs = [p.net_r for p in closed if p.net_r is not None]
        mean_r = sum(rs, Decimal("0")) / Decimal(n)
        med_r = _decimal_median(rs)
        sum_pos = sum(wins, Decimal("0"))
        sum_neg = sum(losses, Decimal("0"))
        if sum_neg == 0:
            pf = "Infinity" if sum_pos > 0 else "0"
        else:
            pf_val = (sum_pos / abs(sum_neg)).normalize()
            pf = format(pf_val, "f").rstrip("0").rstrip(".") if "." in format(pf_val, "f") else format(pf_val, "f")

    avg_win_r = (sum(wins, Decimal("0")) / Decimal(win_count)) if win_count > 0 else None
    avg_loss_r = (sum(losses, Decimal("0")) / Decimal(loss_count)) if loss_count > 0 else None
    payoff = (avg_win_r / abs(avg_loss_r)) if (avg_win_r is not None and avg_loss_r is not None and avg_loss_r != 0) else None

    cum_r = Decimal("0")
    peak_r = Decimal("0")
    max_dd_r = Decimal("0")
    win_streak = loss_streak = max_win_streak = max_loss_streak = 0

    ordered_closed = sorted(closed, key=lambda p: (p.exit_utc or p.signal_utc, p.signal_identity))
    for p in ordered_closed:
        assert p.net_r is not None
        cum_r += p.net_r
        if cum_r > peak_r:
            peak_r = cum_r
        dd = peak_r - cum_r
        if dd > max_dd_r:
            max_dd_r = dd
        if p.net_r > 0:
            win_streak += 1
            loss_streak = 0
            max_win_streak = max(max_win_streak, win_streak)
        elif p.net_r < 0:
            loss_streak += 1
            win_streak = 0
            max_loss_streak = max(max_loss_streak, loss_streak)
        else:
            win_streak = 0
            loss_streak = 0

    total_hold = sum(p.holding_seconds for p in closed)
    exposure = (Decimal(total_hold) / Decimal(total_observed_seconds)) if total_observed_seconds > 0 else Decimal("0")
    trades_per_month = (Decimal(n) / months_observed) if months_observed > 0 else Decimal("0")

    return MetricsReport(
        run_id=run_id,
        scope_label=scope_label,
        trade_count=n,
        win_count=win_count,
        loss_count=loss_count,
        flat_count=flat_count,
        winrate=winrate,
        wilson_low=wil_lo,
        wilson_high=wil_hi,
        expectancy_mean_r=mean_r,
        expectancy_median_r=med_r,
        profit_factor=pf,
        avg_win_r=avg_win_r,
        avg_loss_r=avg_loss_r,
        realized_payoff_ratio=payoff,
        cumulative_r=cum_r,
        max_drawdown_r=max_dd_r,
        max_win_streak=max_win_streak,
        max_loss_streak=max_loss_streak,
        exposure_ratio=exposure,
        trades_per_month=trades_per_month,
        ambiguous_count=ambiguous_count,
        incomplete_count=incomplete_count,
        excluded_days=excluded_days,
        total_gross_distance=sum((p.gross_distance for p in closed), Decimal("0")),
        total_slippage_distance=sum((p.slippage_distance for p in closed), Decimal("0")),
        total_commission_distance=sum((p.commission_distance for p in closed), Decimal("0")),
        total_net_distance=sum((p.net_distance for p in closed), Decimal("0")),
        disclaimer=EXPLORATORY_DISCLAIMER,
    )


def compute_cohort_metrics(
    positions: Sequence[PositionRecord],
    *,
    run_id: str,
) -> dict[str, MetricsReport]:
    """Compute UTC signal-time monthly (YYYY-MM) and quarterly (YYYY-Q#) cohort metrics."""
    buckets: dict[str, list[PositionRecord]] = defaultdict(list)
    for p in positions:
        utc_sig = p.signal_utc
        ym = utc_sig.strftime("%Y-%m")
        q_num = ((utc_sig.month - 1) // 3) + 1
        yq = f"{utc_sig.year:04d}-Q{q_num}"
        buckets[ym].append(p)
        buckets[yq].append(p)
    return {
        label: compute_metrics(buckets[label], run_id=run_id, scope_label=label)
        for label in sorted(buckets)
    }


def best_month_exclusion_expectancy(
    positions: Sequence[PositionRecord],
) -> tuple[str | None, Decimal | None]:
    """Identify best UTC month by (sum Net_R, sum net_distance, earliest month) and compute remaining mean R."""
    closed = [p for p in positions if p.net_r is not None and p.status != EvaluabilityStatus.INCOMPLETE_POSITION]
    if not closed:
        return None, None

    by_month: dict[str, list[PositionRecord]] = defaultdict(list)
    for p in closed:
        by_month[p.signal_utc.strftime("%Y-%m")].append(p)

    def _score(item: tuple[str, list[PositionRecord]]) -> tuple[Decimal, Decimal, int]:
        ym, plist = item
        sum_r = sum((p.net_r for p in plist if p.net_r is not None), Decimal("0"))
        sum_d = sum((p.net_distance for p in plist), Decimal("0"))
        y, m = map(int, ym.split("-"))
        return (sum_r, sum_d, -(y * 100 + m))

    best_ym, _ = max(by_month.items(), key=_score)
    remaining = [p.net_r for p in closed if p.signal_utc.strftime("%Y-%m") != best_ym and p.net_r is not None]
    if not remaining:
        return best_ym, None
    return best_ym, sum(remaining, Decimal("0")) / Decimal(len(remaining))
