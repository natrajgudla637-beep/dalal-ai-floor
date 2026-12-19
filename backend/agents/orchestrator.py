"""
Autonomous Dalal Street Hedge Fund — Multi-Agent Adversarial Floor Orchestrator.
Runs 100% natively in Pure Python (Zero-AI / Zero External LLM required) using
real financial modeling, forensic accounting, technical/alpha analytics, and
deterministic 3-round adversarial NLG — with optional Gemini/OpenAI enhancement
if explicitly selected by the user.
"""
from __future__ import annotations

import asyncio
import json
import math
from typing import Any, AsyncGenerator, Dict, Optional

from agents.llm_client import call_llm_json, resolve_llm_runtime
from agents.quant_nlg import (
    build_forensic_dossier,
    build_fundamental_dossier,
    build_macro_dossier,
    build_three_round_debate,
)
from data.india_market import fetch_india_macro_snapshot, fetch_stock_bundle
from learning.scorecard import get_current_weights, record_prediction
from quant.forensic_engine import run_forensic_analysis
from quant.fundamental_engine import run_fundamental_analysis
from quant.risk_engine import run_risk_and_monte_carlo


def _stance_from_score(score: float) -> str:
    if score >= 14:
        return "BULLISH"
    if score <= -14:
        return "BEARISH"
    return "NEUTRAL"


def _confidence_from_score(score: float, base: float = 0.64) -> float:
    return round(min(0.94, max(0.52, base + abs(score) / 250.0)), 2)


def _compute_macro_quant(stock: Dict[str, Any], macro: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministic India Macro + Sector + Alt-Data scoring."""
    sector = (stock.get("sector") or "").lower()
    q = macro["quotes"]
    vix = q["india_vix"]["price"]
    crude = q["brent_crude"]["price"]
    usdinr_1m = q["usd_inr"]["change_1m_pct"]
    nifty_1m = q["nifty50"]["change_1m_pct"]
    ret_3m = stock["quote"].get("return_3m_pct") or 0.0
    alpha_6m = (stock.get("technicals") or {}).get("nifty_alpha_6m_pct")
    alt_news = stock["news"].get("alt_data", [])
    comp_news = stock["news"].get("company", [])

    score = 0.0
    signals = []

    if vix < 15:
        score += 12
        signals.append(f"Calm India VIX ({vix}) supports domestic equity risk appetite & DII SIP inflows [M1].")
    elif vix > 20:
        score -= 16
        signals.append(f"Elevated India VIX ({vix}) signals risk-off positioning and wider spreads [M1].")
    else:
        score += 3
        signals.append(f"India VIX at {vix} reflects balanced Dalal Street volatility [M1].")

    is_it_pharma = any(k in sector for k in ["tech", "it ", "pharma", "health"])
    is_oil_sensitive = any(k in sector for k in ["auto", "aviation", "paint", "chem", "energy", "infra", "consumer"])
    if crude < 78:
        score += (14 if is_oil_sensitive else 8)
        signals.append(f"Benign Brent Crude (${crude}/bbl) eases India CAD and raw-material input costs [M2].")
    elif crude > 88:
        score -= (18 if is_oil_sensitive else 8)
        signals.append(f"Elevated Brent Crude (${crude}/bbl) pressures Indian operating margins & inflation [M2].")
    else:
        signals.append(f"Brent Crude (${crude}/bbl) sits in neutral range for Indian macros [M2].")

    if usdinr_1m > 0.8:
        if is_it_pharma:
            score += 12
            signals.append(f"INR depreciation (₹{q['usd_inr']['price']}, {usdinr_1m:+.1f}% 1M) acts as a margin tailwind for export revenues [M2].")
        else:
            score -= 8
            signals.append(f"Weakening INR (₹{q['usd_inr']['price']}, {usdinr_1m:+.1f}% 1M) risks FII outflows and imported cost inflation [M2].")

    if nifty_1m > 1.5:
        score += 10
    elif nifty_1m < -2.5:
        score -= 12

    if alpha_6m is not None:
        if alpha_6m > 6:
            score += 9
        elif alpha_6m < -6:
            score -= 9

    pos_kw = ["order", "win", "expansion", "plant", "launch", "hiring", "record", "surge", "upgrade", "growth", "capex", "partnership"]
    neg_kw = ["layoff", "delay", "slowdown", "cut", "downgrade", "strike", "shortage", "slump", "fall", "pressure"]
    alt_blob = " ".join([n["title"].lower() for n in (alt_news + comp_news)])
    pos_hits = sum(1 for k in pos_kw if k in alt_blob)
    neg_hits = sum(1 for k in neg_kw if k in alt_blob)
    alt_delta = (pos_hits - neg_hits) * 5.0
    score += max(-20.0, min(22.0, alt_delta))

    if ret_3m > 8:
        score += 6
    elif ret_3m < -12:
        score -= 8

    score = round(max(-85.0, min(85.0, score)), 1)

    citations = [
        {
            "id": "M1",
            "label": f"Nifty 50: {q['nifty50']['price']:,.0f} ({q['nifty50']['change_1m_pct']:+.1f}% 1M) | Bank Nifty: {q['banknifty']['price']:,.0f} | India VIX: {vix}",
            "source": "Live NSE Indices",
        },
        {
            "id": "M2",
            "label": f"Brent Crude: ${crude}/bbl | USD/INR: ₹{q['usd_inr']['price']} ({usdinr_1m:+.1f}% 1M) | RBI Repo: {macro['rbi_repo_rate_pct']}% | CPI: {macro['india_cpi_pct']}%",
            "source": "India Macro & Commodity Feed",
        },
    ]
    for idx, item in enumerate((alt_news[:2] + macro.get("macro_news", [])[:1]), start=3):
        citations.append({
            "id": f"M{idx}",
            "label": item["title"],
            "source": f"{item['source']} ({item['published']})",
            "url": item.get("url", ""),
        })

    return {
        "score": score,
        "regime": macro["regime"],
        "alt_data_sentiment": "CONSTRUCTIVE" if alt_delta > 4 else ("CAUTIOUS" if alt_delta < -4 else "BALANCED"),
        "signals": signals,
        "alt_news": alt_news,
        "citations": citations,
    }


async def run_adversarial_floor_stream(
    ticker: str,
    horizon_months: int = 12,
    capital_lakhs: float = 50.0,
    uploaded_notes: str = "",
    llm_provider: Optional[str] = None,
    api_key: Optional[str] = None,
) -> AsyncGenerator[Dict[str, Any], None]:
    """Async generator yielding live trading-floor events for SSE streaming."""
    runtime = resolve_llm_runtime(llm_provider, api_key)

    yield {
        "event": "status",
        "stage": "ingest",
        "message": f"Fetching live NSE/BSE prices, financials, RSI/Nifty-Alpha, India macro & SEBI/news feeds for {ticker.upper()}...",
        "runtime": {"mode": runtime["mode"], "provider": runtime["provider"], "model": runtime["model"]},
    }

    try:
        stock, macro = await asyncio.gather(
            asyncio.to_thread(fetch_stock_bundle, ticker),
            asyncio.to_thread(fetch_india_macro_snapshot),
        )
    except Exception as exc:
        yield {"event": "error", "message": str(exc)}
        return

    yield {
        "event": "market_data",
        "stock": {
            "symbol": stock["symbol"],
            "short_symbol": stock["short_symbol"],
            "company_name": stock["company_name"],
            "exchange": stock["exchange"],
            "sector": stock["sector"],
            "industry": stock["industry"],
            "quote": stock["quote"],
            "risk_stats": {k: v for k, v in stock["risk_stats"].items() if k != "daily_returns_sample"},
            "technicals": stock.get("technicals"),
            "governance": stock["governance"],
            "price_history": stock["price_history"],
            "news": stock["news"],
            "fetched_at": stock["fetched_at"],
        },
        "macro": macro,
    }

    # --- STEP 1: FUNDAMENTAL AGENT (PURE PYTHON DCF + NLG) ---
    yield {"event": "status", "stage": "fundamental", "message": "Fundamental Agent executing Python Indian-CAPM DCF, EVA spread, 5x5 sensitivity grid & footnote parser..."}
    f_quant = await asyncio.to_thread(run_fundamental_analysis, stock, uploaded_notes)
    f_memo = build_fundamental_dossier(stock, f_quant, uploaded_notes)

    if runtime["mode"] == "llm":
        llm_out = await call_llm_json(
            runtime,
            system_prompt=(
                "You are the Fundamental Equity Analyst at an elite Mumbai Dalal Street hedge fund. "
                "Cite evidence tags like [F1], [F2], [F3], [F4]. "
                "Return strict JSON: {headline: string, summary: string, key_points: string[4], score_adjustment: number (-10 to +10)}."
            ),
            user_prompt=json.dumps({
                "company": stock["company_name"],
                "symbol": stock["symbol"],
                "cmp_inr": stock["quote"]["price"],
                "ratios": f_quant["ratios"],
                "dcf_base": {k: v for k, v in f_quant["dcf"]["base"].items() if k != "projections"},
                "citations": f_memo["citations"],
            }),
        )
        if llm_out and isinstance(llm_out.get("key_points"), list):
            adj = max(-10.0, min(10.0, float(llm_out.get("score_adjustment", 0) or 0)))
            f_memo["score"] = round(max(-95.0, min(95.0, f_quant["score"] + adj)), 1)
            f_memo["stance"] = _stance_from_score(f_memo["score"])
            f_memo["confidence"] = _confidence_from_score(f_memo["score"], 0.68)
            f_memo["headline"] = str(llm_out.get("headline") or f_memo["headline"])
            f_memo["summary"] = str(llm_out.get("summary") or f_memo["summary"])
            f_memo["key_points"] = [str(x) for x in llm_out["key_points"][:5]]
            f_memo["powered_by"] = runtime["model"]

    yield {"event": "agent_fundamental", "memo": f_memo, "quant": f_quant}

    # --- STEP 2: FORENSIC / SHORT-SELLER AGENT (PURE PYTHON ACCOUNTING AUDIT) ---
    yield {"event": "status", "stage": "forensic", "message": "Forensic / Short-Seller Agent auditing Beneish M-Score, Altman Z, CFO/PAT accruals, promoter pledging & SEBI/CARO alerts..."}
    s_quant = await asyncio.to_thread(run_forensic_analysis, stock, uploaded_notes)
    s_memo = build_forensic_dossier(stock, s_quant, uploaded_notes)

    if runtime["mode"] == "llm":
        llm_out = await call_llm_json(
            runtime,
            system_prompt=(
                "You are a ruthless Dalal Street Forensic Accountant & Short-Seller. "
                "Cite tags [S1], [S2], [S3], [S4]. Return strict JSON: {headline: string, summary: string, key_points: string[4], score_adjustment: number (-10 to +10)}."
            ),
            user_prompt=json.dumps({
                "company": stock["company_name"],
                "forensic_risk_score": s_quant["forensic_risk_score"],
                "beneish": s_quant["beneish"],
                "altman": s_quant["altman"],
                "cash_conversion": s_quant["cash_conversion"],
                "red_flags": s_quant["red_flags"],
                "citations": s_memo["citations"],
            }),
        )
        if llm_out and isinstance(llm_out.get("key_points"), list):
            adj = max(-10.0, min(10.0, float(llm_out.get("score_adjustment", 0) or 0)))
            s_memo["score"] = round(max(-95.0, min(40.0, s_quant["score"] + adj)), 1)
            s_memo["stance"] = _stance_from_score(s_memo["score"])
            s_memo["confidence"] = _confidence_from_score(s_memo["score"], 0.70)
            s_memo["headline"] = str(llm_out.get("headline") or s_memo["headline"])
            s_memo["summary"] = str(llm_out.get("summary") or s_memo["summary"])
            s_memo["key_points"] = [str(x) for x in llm_out["key_points"][:5]]
            s_memo["powered_by"] = runtime["model"]

    yield {"event": "agent_forensic", "memo": s_memo, "quant": s_quant}

    # --- STEP 3: MACRO & ALT-DATA AGENT ---
    yield {"event": "status", "stage": "macro", "message": "Macro & Alt-Data Agent mapping RBI policy, Brent Crude, USD/INR, India VIX & hiring/order-book news..."}
    m_quant = await asyncio.to_thread(_compute_macro_quant, stock, macro)
    m_memo = build_macro_dossier(stock, macro, m_quant)

    if runtime["mode"] == "llm":
        llm_out = await call_llm_json(
            runtime,
            system_prompt=(
                "You are the India Macro & Alternative-Data Strategist on a Dalal Street trading floor. "
                "Cite tags [M1], [M2], [M3]. Return strict JSON: {headline: string, summary: string, key_points: string[4], score_adjustment: number (-10 to +10)}."
            ),
            user_prompt=json.dumps({
                "company": stock["company_name"],
                "sector": stock["sector"],
                "macro_regime": macro["regime"],
                "quotes": macro["quotes"],
                "alt_news": m_quant["alt_news"],
                "citations": m_memo["citations"],
            }),
        )
        if llm_out and isinstance(llm_out.get("key_points"), list):
            adj = max(-10.0, min(10.0, float(llm_out.get("score_adjustment", 0) or 0)))
            m_memo["score"] = round(max(-85.0, min(85.0, m_quant["score"] + adj)), 1)
            m_memo["stance"] = _stance_from_score(m_memo["score"])
            m_memo["confidence"] = _confidence_from_score(m_memo["score"], 0.64)
            m_memo["headline"] = str(llm_out.get("headline") or m_memo["headline"])
            m_memo["summary"] = str(llm_out.get("summary") or m_memo["summary"])
            m_memo["key_points"] = [str(x) for x in llm_out["key_points"][:5]]
            m_memo["powered_by"] = runtime["model"]

    yield {"event": "agent_macro", "memo": m_memo, "quant": m_quant}

    # --- STEP 4: 3-ROUND ADVERSARIAL BULL VS BEAR DEBATE ---
    yield {"event": "status", "stage": "debate", "message": "Bull PM and Bear Short-Seller entering 3-Round Adversarial Arena (Opening, Cross-Examination & Falsification Triggers)..."}
    debate = build_three_round_debate(stock, f_memo, s_memo, m_memo, f_quant, s_quant, m_quant, macro)

    if runtime["mode"] == "llm":
        llm_debate = await call_llm_json(
            runtime,
            system_prompt=(
                "Simulate an intense 3-round institutional Bull vs. Bear investment committee debate on Dalal Street. "
                "Every argument MUST cite specific numeric tags ([F1]-[F5], [S1]-[S5], [M1]-[M4]). "
                "Return strict JSON: {bull_opening, bear_opening, bull_rebuttal, bear_rebuttal, bull_closing, bear_closing, bull_score, bear_score}."
            ),
            user_prompt=json.dumps({
                "company": stock["company_name"],
                "cmp_inr": stock["quote"]["price"],
                "fundamental_memo": {"headline": f_memo["headline"], "points": f_memo["key_points"]},
                "forensic_memo": {"headline": s_memo["headline"], "points": s_memo["key_points"]},
                "macro_memo": {"headline": m_memo["headline"], "points": m_memo["key_points"]},
            }),
            temperature=0.45,
        )
        if llm_debate and llm_debate.get("bull_opening") and llm_debate.get("bear_opening"):
            bs = round(max(10.0, min(90.0, float(llm_debate.get("bull_score", debate["bull_score"])))), 1)
            brs = round(min(-10.0, max(-90.0, float(llm_debate.get("bear_score", debate["bear_score"])))), 1)
            debate["bull_score"] = bs
            debate["bear_score"] = brs
            debate["bull_confidence"] = _confidence_from_score(bs, 0.68)
            debate["bear_confidence"] = _confidence_from_score(brs, 0.68)
            debate["round_1"]["bull"]["score"] = bs
            debate["round_1"]["bull"]["argument"] = str(llm_debate["bull_opening"])
            debate["round_1"]["bear"]["score"] = brs
            debate["round_1"]["bear"]["argument"] = str(llm_debate["bear_opening"])
            if llm_debate.get("bull_rebuttal"):
                debate["round_2"]["bull_rebuttal"]["argument"] = str(llm_debate["bull_rebuttal"])
            if llm_debate.get("bear_rebuttal"):
                debate["round_2"]["bear_rebuttal"]["argument"] = str(llm_debate["bear_rebuttal"])
            if llm_debate.get("bull_closing"):
                debate["round_3"]["bull_closing"]["argument"] = str(llm_debate["bull_closing"])
            if llm_debate.get("bear_closing"):
                debate["round_3"]["bear_closing"]["argument"] = str(llm_debate["bear_closing"])

    yield {"event": "debate_round_1", "round": debate["round_1"]}
    await asyncio.sleep(0.15)
    yield {"event": "debate_round_2", "round": debate["round_2"]}
    await asyncio.sleep(0.15)
    yield {"event": "debate_round_3", "round": debate["round_3"]}

    # --- STEP 5: CHIEF RISK OFFICER (SELF-LEARNING WEIGHTS + MONTE CARLO STRESS TEST) ---
    yield {"event": "status", "stage": "risk", "message": "Chief Risk Officer applying Self-Learning Agent Weights & running 5,000-path Student-t Monte Carlo stress test..."}

    weights = get_current_weights()
    agent_scores = {
        "fundamental": float(f_memo["score"]),
        "forensic": float(s_memo["score"]),
        "macro": float(m_memo["score"]),
        "bull": float(debate["bull_score"]),
        "bear": float(debate["bear_score"]),
    }

    composite_score = round(sum(weights.get(aid, 0.2) * sc for aid, sc in agent_scores.items()), 2)
    variance = sum(weights.get(aid, 0.2) * ((sc - composite_score) ** 2) for aid, sc in agent_scores.items())
    agent_dispersion = round(math.sqrt(max(0.0, variance)), 1)

    risk_result = await asyncio.to_thread(
        run_risk_and_monte_carlo,
        stock,
        macro,
        f_quant,
        s_quant,
        composite_score,
        agent_dispersion,
        horizon_months,
        capital_lakhs,
    )

    agent_calls = {
        "fundamental": {"stance": f_memo["stance"], "score": f_memo["score"], "confidence": f_memo["confidence"]},
        "forensic": {"stance": s_memo["stance"], "score": s_memo["score"], "confidence": s_memo["confidence"]},
        "macro": {"stance": m_memo["stance"], "score": m_memo["score"], "confidence": m_memo["confidence"]},
        "bull": {"stance": "BULLISH", "score": debate["bull_score"], "confidence": debate["bull_confidence"]},
        "bear": {"stance": "BEARISH", "score": debate["bear_score"], "confidence": debate["bear_confidence"]},
    }
    prediction_id = record_prediction(
        symbol=stock["symbol"],
        company_name=stock["company_name"],
        horizon_months=horizon_months,
        entry_price=stock["quote"]["price"],
        target_price=risk_result["target_price"],
        stop_loss=risk_result["stop_loss"],
        verdict=risk_result["verdict"],
        composite_score=composite_score,
        position_size_pct=risk_result["recommended_position_pct"],
        agent_calls=agent_calls,
        weights_used=weights,
    )

    mc = risk_result["monte_carlo"]
    risk_memo = {
        "agent_id": "risk",
        "agent_name": "Chief Risk Officer (IC Verdict)",
        "verdict": risk_result["verdict"],
        "composite_score": composite_score,
        "agent_dispersion": agent_dispersion,
        "weights_applied": weights,
        "agent_contributions": {
            aid: round(weights.get(aid, 0.2) * sc, 2) for aid, sc in agent_scores.items()
        },
        "summary": (
            f"Investment Committee Verdict: {risk_result['verdict']} (Self-Learning Weighted Score: {composite_score:+.1f}/100, "
            f"Floor Dispersion: {agent_dispersion}). Across {mc['n_paths']:,} fat-tailed Monte Carlo paths over {horizon_months}M, "
            f"median target is ₹{mc['percentiles_price']['p50']:,.2f} with {mc['prob_profit_pct']}% probability of profit, "
            f"95% VaR of -{mc['var_95_pct']}%, and CVaR of -{mc['cvar_95_pct']}%. "
            f"Recommended book allocation: {risk_result['recommended_position_pct']}% (₹{risk_result['allocated_capital_lakhs']} Lakhs of ₹{capital_lakhs}L book)."
        ),
        "prediction_id": prediction_id,
    }

    # Combine all citations (including any extracted verbatim report footnote clauses)
    all_citations = f_memo["citations"] + s_memo["citations"] + m_memo["citations"]

    yield {
        "event": "agent_risk",
        "memo": risk_memo,
        "risk": risk_result,
        "citations": all_citations,
    }

    yield {
        "event": "complete",
        "prediction_id": prediction_id,
        "symbol": stock["symbol"],
        "verdict": risk_result["verdict"],
        "runtime": {"mode": runtime["mode"], "provider": runtime["provider"], "model": runtime["model"]},
    }
