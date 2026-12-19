"""
Fundamental Valuation & DCF Quant Engine (India / INR Crores).
Runs Indian CAPM WACC, 5-Year FCFF DCF (Bear/Base/Bull), 5x5 Sensitivity Grid,
and comprehensive profitability, efficiency, leverage, and valuation ratios.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from config import INDIA_CORP_TAX_RATE, INDIA_EQUITY_RISK_PREMIUM, INDIA_RISK_FREE_RATE


def _latest(series: List[Dict[str, Any]], idx: int = 0) -> Optional[float]:
    if series and len(series) > idx:
        return series[idx].get("value")
    return None


def _latest_cr(series: List[Dict[str, Any]], idx: int = 0) -> Optional[float]:
    if series and len(series) > idx:
        return series[idx].get("crores")
    return None


def _cagr(series: List[Dict[str, Any]]) -> Optional[float]:
    if not series or len(series) < 2:
        return None
    newest = series[0].get("value")
    oldest = series[-1].get("value")
    years = len(series) - 1
    if newest and oldest and newest > 0 and oldest > 0 and years > 0:
        return round(((newest / oldest) ** (1.0 / years) - 1.0) * 100.0, 2)
    return None


def run_fundamental_analysis(stock: Dict[str, Any], uploaded_notes: str = "") -> Dict[str, Any]:
    fs = stock["financial_series"]
    quote = stock["quote"]
    ym = stock["yahoo_metrics"]
    beta = float(stock["risk_stats"]["beta_nifty"])
    price = float(quote["price"])
    mcap_cr = quote.get("market_cap_cr") or 0.0
    shares_cr = quote.get("shares_outstanding_cr") or (mcap_cr / price if price > 0 else 1.0)

    sector_lower = (stock.get("sector") or "").lower()
    is_financial = any(k in sector_lower for k in ["financial", "bank", "nbfc", "insurance"])

    rev_0 = _latest(fs["revenue"], 0)
    rev_1 = _latest(fs["revenue"], 1)
    ebitda_0 = _latest(fs["ebitda"], 0)
    ebit_0 = _latest(fs["ebit"], 0)
    ni_0 = _latest(fs["net_income"], 0)
    int_0 = abs(_latest(fs["interest_expense"], 0) or 0.0)
    cfo_0 = _latest(fs["cfo"], 0)
    capex_0 = abs(_latest(fs["capex"], 0) or 0.0)
    fcf_0 = _latest(fs["fcf"], 0)
    if fcf_0 is None and cfo_0 is not None:
        fcf_0 = cfo_0 - capex_0

    assets_0 = _latest(fs["total_assets"], 0)
    curr_a_0 = _latest(fs["current_assets"], 0)
    curr_l_0 = _latest(fs["current_liabilities"], 0)
    debt_0 = _latest(fs["total_debt"], 0) or 0.0
    cash_0 = _latest(fs["cash"], 0) or 0.0
    equity_0 = _latest(fs["equity"], 0)

    # Derived financial ratios
    rev_cagr = _cagr(fs["revenue"])
    ni_cagr = _cagr(fs["net_income"])
    rev_yoy = round(((rev_0 - rev_1) / abs(rev_1)) * 100.0, 2) if (rev_0 and rev_1 and rev_1 != 0) else ym.get("revenue_growth_pct")

    roe = ym.get("roe_pct")
    if roe is None and ni_0 and equity_0 and equity_0 > 0:
        roe = round((ni_0 / equity_0) * 100.0, 2)

    roce = None
    if ebit_0 and assets_0 and curr_l_0 is not None and (assets_0 - curr_l_0) > 0:
        roce = round((ebit_0 / (assets_0 - curr_l_0)) * 100.0, 2)
    elif roe is not None:
        roce = round(roe * 0.9, 2)

    op_margin = ym.get("operating_margin_pct")
    if op_margin is None and ebit_0 and rev_0 and rev_0 > 0:
        op_margin = round((ebit_0 / rev_0) * 100.0, 2)

    ebitda_margin = round((ebitda_0 / rev_0) * 100.0, 2) if (ebitda_0 and rev_0 and rev_0 > 0) else None
    net_margin = ym.get("profit_margin_pct")
    if net_margin is None and ni_0 and rev_0 and rev_0 > 0:
        net_margin = round((ni_0 / rev_0) * 100.0, 2)

    debt_to_equity = round(debt_0 / equity_0, 2) if (equity_0 and equity_0 > 0) else (
        round(ym["debt_to_equity"] / 100.0, 2) if ym.get("debt_to_equity") is not None else None
    )
    interest_coverage = round(ebit_0 / int_0, 2) if (ebit_0 and int_0 > 0) else None
    current_ratio = ym.get("current_ratio")
    if current_ratio is None and curr_a_0 and curr_l_0 and curr_l_0 > 0:
        current_ratio = round(curr_a_0 / curr_l_0, 2)

    fcf_cr = round(fcf_0 / 1e7, 2) if fcf_0 is not None else None
    cfo_cr = round(cfo_0 / 1e7, 2) if cfo_0 is not None else None
    ni_cr = round(ni_0 / 1e7, 2) if ni_0 is not None else None
    rev_cr = round(rev_0 / 1e7, 2) if rev_0 is not None else None
    debt_cr = round(debt_0 / 1e7, 2)
    cash_cr = round(cash_0 / 1e7, 2)
    net_debt_cr = round(debt_cr - cash_cr, 2)
    fcf_yield_pct = round((fcf_cr / mcap_cr) * 100.0, 2) if (fcf_cr is not None and mcap_cr > 0) else None

    # Indian CAPM & WACC
    cost_of_equity = INDIA_RISK_FREE_RATE + beta * INDIA_EQUITY_RISK_PREMIUM
    cost_of_equity = max(0.095, min(0.175, cost_of_equity))

    pre_tax_kd = (int_0 / debt_0) if (debt_0 > 0 and int_0 > 0 and 0.04 <= (int_0 / debt_0) <= 0.16) else 0.085
    after_tax_kd = pre_tax_kd * (1.0 - INDIA_CORP_TAX_RATE)

    total_cap = mcap_cr + (0.0 if is_financial else max(0.0, debt_cr))
    w_e = (mcap_cr / total_cap) if total_cap > 0 else 1.0
    w_d = 1.0 - w_e
    wacc = cost_of_equity if is_financial else (w_e * cost_of_equity + w_d * after_tax_kd)
    wacc = round(max(0.09, min(0.165, wacc)), 4)

    # Determine Base Free Cash Flow / Owner Earnings (Cr) for 5-Year DCF
    # For Banks/NBFCs, FCFE (Excess Return / Residual Net Income proxy) is appropriate.
    valuation_method = "FCFE / Excess Return Model (Financials)" if is_financial else "5-Year FCFF Multi-Stage DCF"
    if is_financial:
        base_cf_cr = ni_cr if (ni_cr and ni_cr > 0) else (mcap_cr * 0.06)
        net_debt_adj_cr = 0.0
    else:
        # Blend FCF and normalized owner earnings (0.75 * NI) if FCF is temporarily negative due to capex cycle
        if fcf_cr is not None and fcf_cr > 0:
            if ni_cr and ni_cr > 0:
                base_cf_cr = max(fcf_cr, min(ni_cr * 0.85, fcf_cr * 1.15))
            else:
                base_cf_cr = fcf_cr
        elif cfo_cr and cfo_cr > 0:
            base_cf_cr = cfo_cr * 0.60
        elif ni_cr and ni_cr > 0:
            base_cf_cr = ni_cr * 0.72
        elif rev_cr and rev_cr > 0:
            base_cf_cr = rev_cr * 0.07
        else:
            base_cf_cr = mcap_cr * 0.04
        net_debt_adj_cr = net_debt_cr

    # Estimate base 5Y growth rate anchored to actual revenue/earnings CAGR + India nominal GDP
    raw_growth_candidates = [g for g in [rev_cagr, ni_cagr, rev_yoy] if g is not None and -15 <= g <= 45]
    if raw_growth_candidates:
        hist_g = sum(raw_growth_candidates) / len(raw_growth_candidates) / 100.0
        base_growth = max(0.05, min(0.24, hist_g * 0.75 + 0.11 * 0.25))
    else:
        base_growth = 0.115

    terminal_g = 0.052  # India long-term nominal terminal growth ~5.2%

    def _run_dcf(growth_r: float, disc_r: float, term_g: float) -> Dict[str, Any]:
        disc_r = max(disc_r, term_g + 0.025)
        projected = []
        cf = base_cf_cr
        pv_sum = 0.0
        for yr in range(1, 6):
            # Gradual fade toward terminal growth in yrs 4-5
            yr_g = growth_r if yr <= 3 else (growth_r * 0.75 + term_g * 0.25)
            cf = cf * (1.0 + yr_g)
            pv = cf / ((1.0 + disc_r) ** yr)
            pv_sum += pv
            projected.append({
                "year": f"FY+{yr}",
                "fcf_cr": round(cf, 2),
                "pv_cr": round(pv, 2),
                "growth_pct": round(yr_g * 100, 1),
            })
        term_cf = cf * (1.0 + term_g)
        tv = term_cf / (disc_r - term_g)
        pv_tv = tv / ((1.0 + disc_r) ** 5)
        ev = pv_sum + pv_tv
        eq_val = max(0.0, ev - net_debt_adj_cr)
        fair_price = round(eq_val / shares_cr, 2) if shares_cr > 0 else price
        upside = round(((fair_price - price) / price) * 100.0, 2) if price > 0 else 0.0
        return {
            "intrinsic_price": fair_price,
            "equity_value_cr": round(eq_val, 2),
            "enterprise_value_cr": round(ev, 2),
            "pv_fcf_cr": round(pv_sum, 2),
            "pv_terminal_cr": round(pv_tv, 2),
            "upside_pct": upside,
            "growth_pct": round(growth_r * 100, 2),
            "wacc_pct": round(disc_r * 100, 2),
            "terminal_g_pct": round(term_g * 100, 2),
            "projections": projected,
        }

    dcf_base = _run_dcf(base_growth, wacc, terminal_g)
    dcf_bull = _run_dcf(min(0.30, base_growth + 0.045), max(0.085, wacc - 0.008), min(0.06, terminal_g + 0.006))
    dcf_bear = _run_dcf(max(0.03, base_growth - 0.045), wacc + 0.012, max(0.038, terminal_g - 0.008))

    # 5x5 DCF Sensitivity Matrix (WACC rows x Terminal Growth columns)
    wacc_steps = [round(wacc + d, 4) for d in [-0.015, -0.0075, 0.0, 0.0075, 0.015]]
    tg_steps = [0.040, 0.046, 0.052, 0.058, 0.064]
    sensitivity_grid = []
    for w_val in wacc_steps:
        row_cells = []
        for tg_val in tg_steps:
            res = _run_dcf(base_growth, w_val, tg_val)
            row_cells.append({
                "wacc_pct": round(w_val * 100, 2),
                "terminal_g_pct": round(tg_val * 100, 2),
                "fair_price": res["intrinsic_price"],
                "upside_pct": res["upside_pct"],
            })
        sensitivity_grid.append({
            "wacc_pct": round(w_val * 100, 2),
            "cells": row_cells,
        })

    # Fundamental Quality & Valuation Composite Score (-100 to +100)
    score = 0.0
    # 1. Valuation upside from DCF
    upside = dcf_base["upside_pct"]
    score += max(-38.0, min(38.0, upside * 1.1))

    # 2. Quality: ROCE / ROE
    q_metric = roce if roce is not None else roe
    if q_metric is not None:
        if q_metric >= 20:
            score += 22
        elif q_metric >= 14:
            score += 12
        elif q_metric >= 9:
            score += 3
        else:
            score -= 14

    # 3. Growth
    if rev_cagr is not None:
        if rev_cagr >= 16:
            score += 16
        elif rev_cagr >= 10:
            score += 8
        elif rev_cagr < 4:
            score -= 10

    # 4. Balance sheet strength
    if not is_financial and debt_to_equity is not None:
        if debt_to_equity < 0.35:
            score += 10
        elif debt_to_equity > 1.5:
            score -= 14

    # 5. Relative multiple check (PE)
    pe = ym.get("trailing_pe")
    if pe is not None:
        if 8 <= pe <= 24:
            score += 8
        elif pe > 65:
            score -= 14
        elif pe > 45:
            score -= 6

    score = round(max(-95.0, min(95.0, score)), 1)

    # Multi-year revenue/profit/cfo chart series (oldest -> newest)
    multi_year = []
    periods_rev = {p["period"]: p["crores"] for p in fs["revenue"]}
    periods_ni = {p["period"]: p["crores"] for p in fs["net_income"]}
    periods_cfo = {p["period"]: p["crores"] for p in fs["cfo"]}
    all_periods = list(dict.fromkeys([p["period"] for p in fs["revenue"]] + [p["period"] for p in fs["net_income"]]))
    for per in reversed(all_periods[:4]):
        multi_year.append({
            "period": per,
            "revenue_cr": periods_rev.get(per),
            "pat_cr": periods_ni.get(per),
            "cfo_cr": periods_cfo.get(per),
        })

    # Optional footnote extraction hits
    footnote_signals = []
    if uploaded_notes.strip():
        txt = uploaded_notes.lower()
        for kw, label in [
            ("capex", "Capex / expansion guidance detected in uploaded report"),
            ("order book", "Order book visibility mentioned in uploaded notes"),
            ("margin", "Margin commentary / guidance detected"),
            ("free cash flow", "Free cash flow commentary found"),
            ("working capital", "Working capital cycle commentary found"),
        ]:
            if kw in txt:
                footnote_signals.append(label)

    # Structured Citations
    citations = [
        {"id": "F1", "label": f"DCF Base Intrinsic Value: ₹{dcf_base['intrinsic_price']:,.2f} vs CMP ₹{price:,.2f} ({upside:+.1f}%)", "source": f"{valuation_method} (WACC {dcf_base['wacc_pct']}%, g {dcf_base['terminal_g_pct']}%)"},
        {"id": "F2", "label": f"ROCE: {roce if roce is not None else 'N/A'}% | ROE: {roe if roe is not None else 'N/A'}% | Op Margin: {op_margin if op_margin is not None else 'N/A'}%", "source": "NSE/Yahoo Annual Financials"},
        {"id": "F3", "label": f"Revenue CAGR: {rev_cagr if rev_cagr is not None else 'N/A'}% | PAT CAGR: {ni_cagr if ni_cagr is not None else 'N/A'}% | FCF Yield: {fcf_yield_pct if fcf_yield_pct is not None else 'N/A'}%", "source": "Multi-Year Income & Cash Flow"},
        {"id": "F4", "label": f"P/E: {round(pe, 1) if pe else 'N/A'}x | P/B: {round(ym['price_to_book'], 2) if ym.get('price_to_book') else 'N/A'}x | EV/EBITDA: {round(ym['ev_to_ebitda'], 1) if ym.get('ev_to_ebitda') else 'N/A'}x | D/E: {debt_to_equity if debt_to_equity is not None else 'N/A'}x", "source": "Market Multiples & Balance Sheet"},
    ]

    return {
        "score": score,
        "valuation_method": valuation_method,
        "is_financial_sector": is_financial,
        "ratios": {
            "pe": round(pe, 2) if pe else None,
            "forward_pe": round(ym["forward_pe"], 2) if ym.get("forward_pe") else None,
            "pb": round(ym["price_to_book"], 2) if ym.get("price_to_book") else None,
            "ev_ebitda": round(ym["ev_to_ebitda"], 2) if ym.get("ev_to_ebitda") else None,
            "roe_pct": roe,
            "roce_pct": roce,
            "operating_margin_pct": op_margin,
            "ebitda_margin_pct": ebitda_margin,
            "net_margin_pct": net_margin,
            "revenue_cagr_pct": rev_cagr,
            "pat_cagr_pct": ni_cagr,
            "revenue_yoy_pct": rev_yoy,
            "debt_to_equity": debt_to_equity,
            "interest_coverage": interest_coverage,
            "current_ratio": current_ratio,
            "fcf_yield_pct": fcf_yield_pct,
            "dividend_yield_pct": ym.get("dividend_yield_pct"),
            "revenue_cr": rev_cr,
            "pat_cr": ni_cr,
            "cfo_cr": cfo_cr,
            "fcf_cr": fcf_cr,
            "total_debt_cr": debt_cr,
            "cash_cr": cash_cr,
            "net_debt_cr": net_debt_cr,
        },
        "wacc_breakdown": {
            "risk_free_rate_pct": round(INDIA_RISK_FREE_RATE * 100, 2),
            "equity_risk_premium_pct": round(INDIA_EQUITY_RISK_PREMIUM * 100, 2),
            "beta_nifty": beta,
            "cost_of_equity_pct": round(cost_of_equity * 100, 2),
            "after_tax_cost_of_debt_pct": round(after_tax_kd * 100, 2),
            "wacc_pct": round(wacc * 100, 2),
            "base_fcf_cr": round(base_cf_cr, 2),
        },
        "dcf": {
            "bear": dcf_bear,
            "base": dcf_base,
            "bull": dcf_bull,
            "margin_of_safety_pct": dcf_base["upside_pct"],
            "sensitivity_tg_headers": [round(x * 100, 1) for x in tg_steps],
            "sensitivity_grid": sensitivity_grid,
        },
        "multi_year_financials": multi_year,
        "footnote_signals": footnote_signals,
        "citations": citations,
    }
