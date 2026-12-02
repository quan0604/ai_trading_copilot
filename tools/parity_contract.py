"""Cross-check Pine v3.1.1 META/ORDER against EA 1.1 META (GD0-DATA-003)."""
from __future__ import annotations

import math
from typing import Any

from parity_schema import CheckRow, Invalid, InvalidData
from parity_pine import PineData
from parity_ea import EAData


def _number(value: Any, name: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise InvalidData(f"{name}: khong phai so") from exc
    if not math.isfinite(number):
        raise InvalidData(f"{name}: khong huu han")
    return number


def cross_contract_checks(pine: PineData, ea: EAData, config_id: str
                          ) -> tuple[list[CheckRow], list[Invalid], list[str]]:
    """So sanh gia tri tu log Pine voi EA META; khong suy ra feed nao gan nhat.

    Pine META khong co truong FX rate. Neu currency la USD, source Pine quy uoc
    rate=1; voi currency khac, dung FXRate tren ORDER. EA 1.1 ghi tv_fx_rate.
    """
    rows: list[CheckRow] = []
    invalid: list[Invalid] = []
    unverified: list[str] = []
    pm, em = pine.meta, ea.meta

    def add(name: str, status: str, detail: str) -> None:
        rows.append(CheckRow("CONTRACT", name, status, detail))
        if status == "INVALID":
            invalid.append(Invalid("CONTRACT", "", f"{name}: {detail}"))
        elif status == "UNVERIFIED":
            unverified.append(f"Contract {name}: {detail}")

    def text_pair(name: str, pine_key: str, ea_key: str, transform=lambda x: x) -> tuple[str, str] | None:
        pv, ev = pm.get(pine_key), em.get(ea_key)
        if pv is None or ev is None:
            add(name, "UNVERIFIED", f"thieu Pine {pine_key} hoac EA {ea_key}")
            return None
        return transform(str(pv)), transform(str(ev))

    def numeric_pair(name: str, pine_value: Any, ea_key: str, pine_label: str,
                     ea_label: str | None = None, positive: bool = False) -> tuple[float, float] | None:
        ev = em.get(ea_key)
        if pine_value is None or ev is None:
            add(name, "UNVERIFIED", f"thieu Pine {pine_label} hoac EA {ea_key}")
            return None
        try:
            pval, eval_ = _number(pine_value, pine_label), _number(ev, ea_key)
        except InvalidData as exc:
            add(name, "INVALID", str(exc))
            return None
        if positive and (pval <= 0 or eval_ <= 0):
            add(name, "INVALID", f"{pine_label}/{ea_key} phai duong")
            return None
        if math.isclose(pval, eval_, rel_tol=1e-9, abs_tol=1e-9):
            rows.append(CheckRow("CONTRACT", name, "OK", f"Pine {pval:g} = EA {eval_:g}"))
        else:
            add(name, "UNVERIFIED", f"Pine {pval:g} != EA {eval_:g}")
        return pval, eval_

    # Identity and execution environment.
    cfg = text_pair("CONFIG_ID", "CONFIG_ID", "config_id")
    if cfg:
        if cfg == (config_id, config_id):
            rows.append(CheckRow("CONTRACT", "CONFIG_ID Pine/EA", "OK", config_id))
        else:
            add("CONFIG_ID Pine/EA", "INVALID", f"Pine={cfg[0]}, EA={cfg[1]}, CLI={config_id}")

    tickerid = pm.get("tickerid")
    ea_symbol = em.get("symbol")
    if tickerid and ea_symbol:
        pine_symbol = str(tickerid).rsplit(":", 1)[-1].upper()
        ea_symbol_norm = str(ea_symbol).upper()
        if pine_symbol == ea_symbol_norm:
            rows.append(CheckRow("CONTRACT", "symbol compatibility", "OK",
                                 f"Pine tickerid={tickerid}; EA symbol={ea_symbol}; symbol token matches"))
        else:
            add("symbol compatibility", "UNVERIFIED",
                f"Pine tickerid={tickerid}; EA symbol={ea_symbol}; alias/suffix chua duoc xac nhan")
        pine_feed = str(tickerid).split(":", 1)[0] if ":" in str(tickerid) else "khong ghi provider prefix"
        add("feed identity", "UNVERIFIED",
            f"Pine feed/provider={pine_feed}; EA META 1.1 khong ghi provider tuong duong. Can feed_compare tren OHLC that; khong tu xep broker.")
    else:
        add("symbol compatibility", "UNVERIFIED", "thieu Pine tickerid hoac EA symbol")

    tf = text_pair("timeframe compatibility", "timeframe", "period", str.upper)
    if tf:
        pine_m5 = tf[0] in ("5", "5M", "M5")
        ea_m5 = tf[1] in ("5", "5M", "M5", "PERIOD_M5")
        if pine_m5 and ea_m5:
            rows.append(CheckRow("CONTRACT", "timeframe compatibility", "OK", f"Pine={tf[0]}, EA={tf[1]} (M5)"))
        else:
            add("timeframe compatibility", "UNVERIFIED", f"Pine={tf[0]}, EA={tf[1]} (can M5)")

    if em.get("tester") == "1" and em.get("mode") == "PAPER":
        rows.append(CheckRow("CONTRACT", "EA PAPER Strategy Tester", "OK", "tester=1, mode=PAPER"))
    else:
        add("EA PAPER Strategy Tester", "UNVERIFIED",
            f"tester={em.get('tester', 'NA')}, mode={em.get('mode', 'NA')}; can tester=1 va PAPER")

    # TradingView symbol specification and frozen model parameters.
    tick = numeric_pair("TV tick size", pm.get("mintick"), "tv_tick_size", "mintick", positive=True)
    numeric_pair("TV quantity step", pm.get("qtyStep"), "tv_qty_step", "qtyStep", positive=True)
    numeric_pair("TV point value", pm.get("pointvalue"), "tv_point_value", "pointvalue", positive=True)
    numeric_pair("initial capital", pm.get("initialCapital"), "tv_initial_capital", "initialCapital", positive=True)
    numeric_pair("risk percentage", pm.get("riskPct"), "risk_pct", "riskPct")

    slip_pair = numeric_pair("slippage ticks", pm.get("modelSlipTicks"), "slip_ticks", "modelSlipTicks")
    if tick and slip_pair:
        expected_slip_px = tick[0] * slip_pair[0]
        numeric_pair("slippage price", expected_slip_px, "tv_slip_px",
                     "modelSlipTicks * mintick")

    currency = str(pm.get("currency", "")).upper()
    order_fx_values = [_number(order.vals.get("fx_rate"), "ORDER.FXRate")
                       for order in pine.orders if order.vals.get("fx_rate") is not None]
    fx_values: list[float] = []
    if currency == "USD":
        # Pine v3.1.1 META omits FX rate. USD implies 1.0, but when an ORDER
        # exists compare its actual FXRate too; never mask a contradictory value.
        fx_values = order_fx_values or [1.0]
        if order_fx_values and any(not math.isclose(v, 1.0, rel_tol=1e-9, abs_tol=1e-9)
                                   for v in order_fx_values):
            add("FX rate", "UNVERIFIED",
                f"Pine currency=USD nhung ORDER.FXRate co gia tri khac 1: {order_fx_values}")
    else:
        fx_values = order_fx_values
    if not fx_values:
        add("FX rate", "UNVERIFIED", "Pine META khong co FX rate va log khong co ORDER.FXRate de doi chieu")
    else:
        ea_fx = em.get("tv_fx_rate")
        if ea_fx is None:
            add("FX rate", "UNVERIFIED", "EA META thieu tv_fx_rate")
        else:
            try:
                ea_rate = _number(ea_fx, "tv_fx_rate")
                distinct = sorted(set(round(v, 10) for v in fx_values))
                if len(distinct) > 1:
                    add("FX rate", "UNVERIFIED",
                        f"Pine FXRate thay doi trong log: {distinct}; EA META chi ghi mot tv_fx_rate={ea_rate:g}")
                elif math.isclose(distinct[0], ea_rate, rel_tol=1e-9, abs_tol=1e-9):
                    rows.append(CheckRow("CONTRACT", "FX rate", "OK",
                                         f"Pine FXRate={distinct[0]:g}; EA tv_fx_rate={ea_rate:g}"))
                else:
                    add("FX rate", "UNVERIFIED", f"Pine FXRate={distinct[0]:g} != EA tv_fx_rate={ea_rate:g}")
            except InvalidData as exc:
                add("FX rate", "INVALID", str(exc))

    return rows, invalid, unverified
