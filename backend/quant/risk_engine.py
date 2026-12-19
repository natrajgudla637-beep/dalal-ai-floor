"""
Chief Risk Officer — Monte Carlo Stress-Testing & Kelly Position Sizing Engine.
Runs 5,000 Student-t fat-tailed paths over the chosen horizon (3M/6M/12M),
computes VaR 95/99, CVaR 95, Max Drawdown, India Macro Stress Shocks
(Brent $100+, RBI +50bps, INR -6%, Nifty -15%), and Forensic-Gated Kelly Sizing.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List

import numpy as np


def run_risk_and_monte_carlo(
    stock: Dict[str, Any],
    macro: Dict[str, Any],
    fundamental: Dict[str, Any],
    forensic: Dict[str, Any],
    composite_score: float,
    agent_dispersion: float,
    horizon_months: int = 12,
    capital_lakhs: float = 50.0,
) -> Dict[str, Any]:
    price = float(stock["quote"]["price"])
    ann_vol = max(0.14, min(0.75, float(stock["risk_stats"]["annual_volatility"])))
    hist_drift = float(stock["risk_stats"]["annual_drift"])
    beta = float(stock["risk_stats"]["beta_nifty"])
    sector = (stock.get("sector") or "").lower()

    # Anchor expected annual drift to a disciplined blend of DCF upside, composite score, and historical drift
    dcf_upside = (fundamental["dcf"]["base"]["upside_pct"] or 0.0) / 100.0
    score_implied_alpha = (composite_score / 100.0) * 0.22
    expected_ann_drift = (
        0.45 * max(-0.25, min(0.35, dcf_upside))
        + 0.35 * score_implied_alpha
        + 0.20 * max(-0.15, min(0.25, hist_drift))
    )
    expected_ann_drift = max(-0.28, min(0.36, expected_ann_drift))

    # Deterministic seed per symbol + price so charts are reproducible yet stock-specific
    seed = abs(hash(f"{stock['symbol']}:{round(price,1)}:{horizon_months}")) % (2**31 - 1)
    rng = np.random.default_rng(seed)

    n_paths = 5000
    n_days = max(63, int(round(horizon_months * 21)))
    dt = 1.0 / 252.0
    df_t = 5.0  # Student-t degrees of freedom for Dalal Street fat tails

    # Standardize Student-t shocks to unit variance
    t_scale = math.sqrt((df_t - 2.0) / df_t)
    shocks = rng.standard_t(df_t, size=(n_paths, n_days)) * t_scale
    daily_mu = (expected_ann_drift - 0.5 * ann_vol * ann_vol) * dt
    daily_sigma = ann_vol * math.sqrt(dt)

    log_returns = daily_mu + daily_sigma * shocks
    cum_log = np.cumsum(log_returns, axis=1)
    price_paths = price * np.exp(cum_log)

    terminal_prices = price_paths[:, -1]
    terminal_returns = (terminal_prices / price) - 1.0

    # Path max drawdowns
    running_max = np.maximum.accumulate(price_paths, axis=1)
    path_drawdowns = (price_paths / running_max) - 1.0
    max_dd_per_path = path_drawdowns.min(axis=1)

    p5, p25, p50, p75, p95 = np.percentile(terminal_prices, [5, 25, 50, 75, 95])
    r5, r25, r50, r75, r95 = np.percentile(terminal_returns * 100.0, [5, 25, 50, 75, 95])
    var_95_pct = round(float(-np.percentile(terminal_returns, 5) * 100.0), 2)
    var_99_pct = round(float(-np.percentile(terminal_returns, 1) * 100.0), 2)
    tail_5 = terminal_returns[terminal_returns <= np.percentile(terminal_returns, 5)]
    cvar_95_pct = round(float(-tail_5.mean() * 100.0), 2) if len(tail_5) > 0 else var_95_pct

    prob_profit_pct = round(float((terminal_returns > 0).mean() * 100.0), 1)
    prob_gt_15_pct = round(float((terminal_returns > 0.15).mean() * 100.0), 1)
    prob_dd_20_pct = round(float((max_dd_per_path < -0.20).mean() * 100.0), 1)
    median_max_dd_pct = round(float(np.median(max_dd_per_path) * 100.0), 2)

    # Histogram buckets for UI distribution chart (20 bins clipped to [-60%, +90%])
    clipped_ret = np.clip(terminal_returns * 100.0, -60.0, 90.0)
    counts, bin_edges = np.histogram(clipped_ret, bins=20)
    histogram = []
    for i in range(len(counts)):
        mid = (bin_edges[i] + bin_edges[i + 1]) / 2.0
        histogram.append({
            "bin_start": round(float(bin_edges[i]), 1),
            "bin_end": round(float(bin_edges[i + 1]), 1),
            "mid_pct": round(float(mid), 1),
            "count": int(counts[i]),
            "prob_pct": round(float(counts[i] / n_paths * 100.0), 2),
        })

    # Fan chart checkpoints (12 time points across horizon)
    checkpoints = np.linspace(0, n_days - 1, 12, dtype=int)
    fan_chart = [{"step": 0, "label": "Now", "p10": round(price, 2), "p50": round(price, 2), "p90": round(price, 2)}]
    for idx, day_i in enumerate(checkpoints[1:], start=1):
        col = price_paths[:, day_i]
        m_label = f"M{max(1, round((day_i + 1) / 21))}"
        fan_chart.append({
            "step": idx,
            "label": m_label,
            "p10": round(float(np.percentile(col, 10)), 2),
            "p50": round(float(np.percentile(col, 50)), 2),
            "p90": round(float(np.percentile(col, 90)), 2),
        })

    # India-Specific Macro Stress Tests
    is_it_pharma = any(k in sector for k in ["tech", "it ", "pharma", "health"])
    is_oil_sensitive = any(k in sector for k in ["auto", "aviation", "paint", "chem", "energy", "infra", "consumer"])
    is_rate_sensitive = any(k in sector for k in ["bank", "nbfc", "financial", "real", "auto", "infra"])

    stress_scenarios = [
        {
            "scenario": "Brent Crude Spike ($100+/bbl)",
            "shock_impact_pct": round((-11.5 if is_oil_sensitive else -5.5) * min(1.5, beta), 1),
            "transmission": "Margin compression, CAD pressure & imported inflation",
        },
        {
            "scenario": "RBI Surprise Hike (+50 bps)",
            "shock_impact_pct": round((-9.5 if is_rate_sensitive else -4.8) * min(1.4, beta), 1),
            "transmission": "Higher WACC, tighter domestic liquidity & NIM/EMI squeeze",
        },
        {
            "scenario": "INR Depreciation (-6% vs USD)",
            "shock_impact_pct": round((+6.5 if is_it_pharma else -6.0 * min(1.3, beta)), 1),
            "transmission": "Export tailwind for IT/Pharma; import/FII outflow headwind for domestic cyclicals",
        },
        {
            "scenario": "Nifty 50 Correction (-15% FII Outflow)",
            "shock_impact_pct": round(-15.0 * beta, 1),
            "transmission": f"Beta-scaled drawdown ({beta:.2f}x Nifty sensitivity) + India VIX spike",
        },
    ]

    # Position Sizing: Volatility-Targeted Fractional Kelly + Forensic & Consensus Gates
    # Kelly f* = mu / sigma^2 (using quarter-Kelly for institutional risk discipline)
    raw_kelly = max(0.0, expected_ann_drift / (ann_vol ** 2))
    quarter_kelly_pct = raw_kelly * 0.25 * 100.0

    # Penalty for forensic risk & high agent disagreement
    forensic_mult = 0.0 if forensic["veto_triggered"] else max(0.25, 1.0 - (forensic["forensic_risk_score"] / 110.0))
    dispersion_mult = max(0.45, 1.0 - (agent_dispersion / 120.0))
    vix = macro["quotes"]["india_vix"]["price"]
    vix_mult = 0.75 if vix > 20 else (0.9 if vix > 16 else 1.0)

    if composite_score <= 5:
        recommended_size_pct = 0.0
    else:
        base_alloc = max(1.5, min(14.0, quarter_kelly_pct * 0.8 + (composite_score / 100.0) * 8.0))
        recommended_size_pct = round(min(12.0, base_alloc * forensic_mult * dispersion_mult * vix_mult), 1)

    allocated_lakhs = round(capital_lakhs * (recommended_size_pct / 100.0), 2)

    # Verdict Mapping (with Forensic Veto Gate)
    if forensic["veto_triggered"] and composite_score < 35:
        verdict = "AVOID / SHORT"
    elif forensic["veto_triggered"]:
        verdict = "HOLD (FORENSIC CAP)"
        recommended_size_pct = min(recommended_size_pct, 2.0)
        allocated_lakhs = round(capital_lakhs * (recommended_size_pct / 100.0), 2)
    elif composite_score >= 42:
        verdict = "STRONG BUY"
    elif composite_score >= 18:
        verdict = "BUY"
    elif composite_score >= -12:
        verdict = "HOLD"
    elif composite_score >= -38:
        verdict = "REDUCE"
    else:
        verdict = "SHORT / AVOID"

    # Risk-Adjusted Entry, Target, Stop-Loss
    target_12m = round(0.55 * float(p50) + 0.45 * float(fundamental["dcf"]["base"]["intrinsic_price"]), 2)
    if verdict in ("STRONG BUY", "BUY") and target_12m <= price * 1.04:
        target_12m = round(float(p75) * 0.6 + float(p50) * 0.4, 2)
    stop_loss = round(price * (1.0 - max(0.08, min(0.22, ann_vol * 0.55))), 2)
    entry_low = round(price * 0.97, 2)
    entry_high = round(price * 1.015, 2)

    upside_to_target = (target_12m - price) / price if price > 0 else 0.0
    downside_to_stop = (price - stop_loss) / price if price > 0 else 0.1
    risk_reward = round(upside_to_target / downside_to_stop, 2) if downside_to_stop > 0 else 1.0

    return {
        "verdict": verdict,
        "recommended_position_pct": recommended_size_pct,
        "allocated_capital_lakhs": allocated_lakhs,
        "capital_lakhs": capital_lakhs,
        "horizon_months": horizon_months,
        "entry_zone": {"low": entry_low, "high": entry_high},
        "target_price": target_12m,
        "stop_loss": stop_loss,
        "implied_upside_pct": round(upside_to_target * 100.0, 2),
        "risk_reward_ratio": risk_reward,
        "monte_carlo": {
            "n_paths": n_paths,
            "model": "Student-t Fat-Tailed GBM (df=5)",
            "expected_ann_drift_pct": round(expected_ann_drift * 100.0, 2),
            "annual_volatility_pct": round(ann_vol * 100.0, 2),
            "percentiles_price": {
                "p5": round(float(p5), 2),
                "p25": round(float(p25), 2),
                "p50": round(float(p50), 2),
                "p75": round(float(p75), 2),
                "p95": round(float(p95), 2),
            },
            "percentiles_return_pct": {
                "p5": round(float(r5), 1),
                "p25": round(float(r25), 1),
                "p50": round(float(r50), 1),
                "p75": round(float(r75), 1),
                "p95": round(float(r95), 1),
            },
            "var_95_pct": var_95_pct,
            "var_99_pct": var_99_pct,
            "cvar_95_pct": cvar_95_pct,
            "median_max_drawdown_pct": median_max_dd_pct,
            "prob_profit_pct": prob_profit_pct,
            "prob_gt_15_pct": prob_gt_15_pct,
            "prob_drawdown_20_pct": prob_dd_20_pct,
            "histogram": histogram,
            "fan_chart": fan_chart,
        },
        "sizing_factors": {
            "raw_quarter_kelly_pct": round(quarter_kelly_pct, 2),
            "forensic_multiplier": round(forensic_mult, 2),
            "dispersion_multiplier": round(dispersion_mult, 2),
            "vix_multiplier": round(vix_mult, 2),
            "forensic_veto_active": forensic["veto_triggered"],
        },
        "stress_tests": stress_scenarios,
    }
