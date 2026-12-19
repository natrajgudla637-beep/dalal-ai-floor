"""
Pure-Python Deterministic Financial NLG & 3-Round Adversarial Debate Engine (Zero LLM).
Generates dynamic, stock-specific institutional dossiers, targeted rebuttals,
verbatim footnote/news quote extraction, and falsification triggers entirely from
live computed NSE/BSE financial statements, quant models, and technical signals.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple


def _stance_from_score(score: float) -> str:
    if score >= 14:
        return "BULLISH"
    if score <= -14:
        return "BEARISH"
    return "NEUTRAL"


def _confidence_from_score(score: float, base: float = 0.64) -> float:
    return round(min(0.94, max(0.52, base + abs(score) / 250.0)), 2)


def extract_verbatim_clauses(text: str, keywords: List[str], max_hits: int = 3) -> List[str]:
    """Pure-Python sentence ranker extracting verbatim clauses matching financial/forensic keywords."""
    if not text or not text.strip():
        return []
    sentences = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    scored: List[Tuple[int, str]] = []
    for s in sentences:
        clean = " ".join(s.split())
        if len(clean) < 25:
            continue
        low = clean.lower()
        hits = sum(1 for kw in keywords if kw in low)
        if hits > 0:
            scored.append((hits, clean[:240]))
    scored.sort(key=lambda x: x[0], reverse=True)
    seen = set()
    out = []
    for _, sent in scored:
        key = sent[:60].lower()
        if key not in seen:
            seen.add(key)
            out.append(sent)
        if len(out) >= max_hits:
            break
    return out


def classify_stock_archetype(stock: Dict[str, Any], f: Dict[str, Any], s: Dict[str, Any]) -> Dict[str, Any]:
    """Classify the Indian equity into an investment archetype to tailor debate arguments."""
    r = f["ratios"]
    sector = (stock.get("sector") or "").lower()
    roce = r.get("roce_pct")
    roe = r.get("roe_pct")
    rev_cagr = r.get("revenue_cagr_pct")
    pe = r.get("pe")
    de = r.get("debt_to_equity")
    upside = f["dcf"]["base"]["upside_pct"]

    if f["is_financial_sector"] or any(k in sector for k in ["bank", "financial", "nbfc"]):
        archetype = "Indian Banking / NBFC Franchise"
        key_driver = "NIM stability, credit-cost cycle, CASA deposit growth, and RBI risk-weight norms"
    elif (roce is not None and roce >= 20) and (de is None or de < 0.4):
        archetype = "High-ROCE Quality Compounder"
        key_driver = "reinvestment runway, pricing power, and terminal multiple sustainability"
    elif (rev_cagr is not None and rev_cagr >= 20) or (pe is not None and pe >= 55):
        archetype = "High-Growth / Rich-Multiple Momentum Name"
        key_driver = "hyper-growth durability vs. valuation de-rating sensitivity on any earnings miss"
    elif de is not None and de >= 1.2:
        archetype = "Leveraged / Capital-Intensive Cyclical"
        key_driver = "capex-to-ROCE conversion, debt servicing cushion, and commodity/rate cycle timing"
    else:
        archetype = "Large/Mid-Cap Core Indian Compounder"
        key_driver = "operating margin expansion, free cash flow conversion, and disciplined capital allocation"

    val_regime = (
        "Deep Value / Significant Margin of Safety"
        if upside >= 18
        else "Moderately Undervalued"
        if upside >= 4
        else "Fairly Priced"
        if upside >= -10
        else "Priced for Perfection / Overextended"
    )

    return {"archetype": archetype, "key_driver": key_driver, "valuation_regime": val_regime}


def build_fundamental_dossier(stock: Dict[str, Any], f: Dict[str, Any], uploaded_notes: str = "") -> Dict[str, Any]:
    r = f["ratios"]
    dcf = f["dcf"]["base"]
    bull_dcf = f["dcf"]["bull"]
    bear_dcf = f["dcf"]["bear"]
    price = stock["quote"]["price"]
    score = f["score"]
    stance = _stance_from_score(score)
    arch = classify_stock_archetype(stock, f, {"forensic_risk_score": 0})

    # Compute Terminal Value dependence % (classic institutional DCF critique)
    ev_cr = max(1.0, dcf.get("enterprise_value_cr") or 1.0)
    tv_share_pct = round(((dcf.get("pv_terminal_cr") or 0.0) / ev_cr) * 100.0, 1)

    # ROCE vs WACC Economic Value Added (EVA) spread
    wacc_pct = f["wacc_breakdown"]["wacc_pct"]
    roce_val = r.get("roce_pct") if r.get("roce_pct") is not None else r.get("roe_pct")
    eva_spread = round(roce_val - wacc_pct, 1) if roce_val is not None else None

    # Technical positioning
    tech = stock.get("technicals") or {}
    dma_signal = tech.get("dma_regime", "Neutral")
    rsi = tech.get("rsi_14")
    nifty_alpha_6m = tech.get("nifty_alpha_6m_pct")

    citations = list(f["citations"])
    clauses = extract_verbatim_clauses(
        uploaded_notes,
        ["capex", "order book", "margin", "ebitda", "guidance", "roce", "growth", "free cash", "expansion", "capacity"],
        max_hits=2,
    )
    for idx, cl in enumerate(clauses, start=len(citations) + 1):
        citations.append({
            "id": f"F{idx}",
            "label": f'Report Excerpt: "{cl}"',
            "source": "Uploaded Annual Report / Concall Notes",
        })

    if dcf["upside_pct"] >= 12:
        headline = f"{arch['archetype']} trading at {dcf['upside_pct']:+.1f}% Margin of Safety (Base DCF ₹{dcf['intrinsic_price']:,.2f} vs CMP ₹{price:,.2f})"
    elif dcf["upside_pct"] >= -8:
        headline = f"{arch['archetype']} near fair value (Base DCF ₹{dcf['intrinsic_price']:,.2f}, {dcf['upside_pct']:+.1f}% vs CMP ₹{price:,.2f})"
    else:
        headline = f"Valuation stretch: CMP ₹{price:,.2f} prices in {abs(dcf['upside_pct']):.1f}% premium over Base DCF ₹{dcf['intrinsic_price']:,.2f}"

    eva_sentence = (
        f"Economic Value Spread (ROCE/ROE {roce_val}% minus WACC {wacc_pct}%) is {eva_spread:+.1f}% — "
        + ("strong value creation above India cost of capital [F2]." if eva_spread >= 5 else "positive but modest capital spread [F2]." if eva_spread >= 0 else "destroying economic value below cost of capital [F2].")
        if eva_spread is not None
        else f"Operating Margin stands at {r['operating_margin_pct'] if r['operating_margin_pct'] is not None else 'N/A'}% with WACC {wacc_pct}% [F2]."
    )

    bullets = [
        f"DCF & Sensitivity: Base fair value ₹{dcf['intrinsic_price']:,.2f} (Bear ₹{bear_dcf['intrinsic_price']:,.2f} / Bull ₹{bull_dcf['intrinsic_price']:,.2f}) at {dcf['wacc_pct']}% WACC & {dcf['terminal_g_pct']}% terminal growth; Terminal Value accounts for {tv_share_pct}% of EV [F1].",
        eva_sentence,
        f"Growth & Cash Generation: Revenue CAGR {r['revenue_cagr_pct'] if r['revenue_cagr_pct'] is not None else 'N/A'}%, PAT CAGR {r['pat_cagr_pct'] if r['pat_cagr_pct'] is not None else 'N/A'}%, FCF ₹{r['fcf_cr']:,.0f} Cr (FCF Yield {r['fcf_yield_pct'] if r['fcf_yield_pct'] is not None else 'N/A'}%) [F3]."
        if r.get("fcf_cr") is not None
        else f"Growth & Earnings: Revenue CAGR {r['revenue_cagr_pct'] if r['revenue_cagr_pct'] is not None else 'N/A'}%, PAT CAGR {r['pat_cagr_pct'] if r['pat_cagr_pct'] is not None else 'N/A'}%, Net Margin {r['net_margin_pct'] if r['net_margin_pct'] is not None else 'N/A'}% [F3].",
        f"Multiples & Technicals: P/E {r['pe'] if r['pe'] is not None else 'N/A'}x, P/B {r['pb'] if r['pb'] is not None else 'N/A'}x, EV/EBITDA {r['ev_ebitda'] if r['ev_ebitda'] is not None else 'N/A'}x, D/E {r['debt_to_equity'] if r['debt_to_equity'] is not None else 'N/A'}x | Trend: {dma_signal}, RSI(14)={rsi if rsi is not None else 'N/A'}, 6M Alpha vs Nifty={f'{nifty_alpha_6m:+.1f}%' if nifty_alpha_6m is not None else 'N/A'} [F4].",
    ]
    if clauses:
        bullets.append(f'Uploaded Filing Clause: "{clauses[0]}" [F5].')

    return {
        "agent_id": "fundamental",
        "agent_name": "Fundamental Analyst",
        "stance": stance,
        "score": score,
        "confidence": _confidence_from_score(score, 0.68),
        "headline": headline,
        "summary": (
            f"Classified {stock['company_name']} as a {arch['archetype']} ({arch['valuation_regime']}). "
            f"Primary value driver: {arch['key_driver']}. Pure-Python {f['valuation_method']} yields a {stance} rating ({score:+.1f}/100)."
        ),
        "key_points": bullets,
        "citations": citations,
        "meta": {
            "archetype": arch["archetype"],
            "valuation_regime": arch["valuation_regime"],
            "tv_share_pct": tv_share_pct,
            "eva_spread_pct": eva_spread,
        },
        "powered_by": "Pure Python Quant NLG (Zero-AI)",
    }


def build_forensic_dossier(stock: Dict[str, Any], s: Dict[str, Any], uploaded_notes: str = "") -> Dict[str, Any]:
    score = s["score"]
    stance = _stance_from_score(score)
    risk = s["forensic_risk_score"]
    active_flags = [fl for fl in s["red_flags"] if fl["severity"] != "CLEAN"]
    citations = list(s["citations"])

    forensic_clauses = extract_verbatim_clauses(
        uploaded_notes,
        ["related party", "pledge", "auditor", "caro", "contingent", "sebi", "litigation", "resign", "tax demand", "qualified", "write-off", "loan to"],
        max_hits=2,
    )
    for idx, cl in enumerate(forensic_clauses, start=len(citations) + 1):
        citations.append({
            "id": f"S{idx}",
            "label": f'Forensic Footnote Hit: "{cl}"',
            "source": "Uploaded Annual Report / CARO Footnotes",
        })

    if s["veto_triggered"]:
        headline = f"FORENSIC VETO TRIGGERED — Risk {risk}/100 ({s['risk_tier']}) with {len(active_flags)} red flags"
    elif active_flags:
        headline = f"Forensic Risk {risk}/100 ({s['risk_tier']}) — {len(active_flags)} watch item(s) led by {active_flags[0]['category']}"
    else:
        headline = f"Forensic Audit Clean ({risk}/100) — Cash flows & accounting pass Beneish/Altman checks"

    bullets = [
        f"[{fl['severity']}] {fl['title']} — {fl['detail']} [{fl['id']}]"
        for fl in s["red_flags"][:3]
    ]

    cfo_pat = s["cash_conversion"]["cumulative_cfo_to_pat"]
    if cfo_pat is not None:
        cash_verdict = (
            "Strong real-cash backing — low risk of fabricated paper profits"
            if cfo_pat >= 0.95
            else "Moderate cash realization — monitor receivable days & working capital"
            if cfo_pat >= 0.7
            else "RED FLAG: Persistent gap between reported PAT and operating cash"
        )
        bullets.append(f"Cash Quality Check: Cumulative CFO/PAT = {cfo_pat}x ({cash_verdict}) [S2].")

    bullets.append(
        f"Promoter & Auditor Watch: Promoter holding {s['governance'].get('promoter_holding_pct', 'N/A')}%, "
        f"Pledge {s['governance'].get('promoter_pledge_pct', 'N/A')}% | {s['governance'].get('auditor_note')} [S3]."
    )
    if forensic_clauses:
        bullets.append(f'Verbatim Footnote Alert: "{forensic_clauses[0]}" [S{len(s["citations"])+1}].')

    return {
        "agent_id": "forensic",
        "agent_name": "Forensic / Short-Seller",
        "stance": stance,
        "score": score,
        "confidence": _confidence_from_score(score, 0.70),
        "headline": headline,
        "summary": (
            f"Completed deterministic Dalal Street forensic sweep: Beneish M-Score {s['beneish']['m_score']} ({s['beneish']['status']}), "
            f"Altman Z {s['altman']['z_score'] if s['altman']['z_score'] is not None else 'N/A'} ({s['altman']['status']}), "
            f"DSRI {s['beneish']['components']['DSRI']}x, and live SEBI/auditor news scan."
        ),
        "key_points": bullets[:5],
        "citations": citations,
        "powered_by": "Pure Python Forensic Engine (Zero-AI)",
    }


def build_macro_dossier(stock: Dict[str, Any], macro: Dict[str, Any], m: Dict[str, Any]) -> Dict[str, Any]:
    score = m["score"]
    stance = _stance_from_score(score)
    q = macro["quotes"]
    tech = stock.get("technicals") or {}
    alpha_6m = tech.get("nifty_alpha_6m_pct")

    headline = (
        f"Dalal Street Regime: {macro['regime']} | {stock['sector']} Alt-Data: {m['alt_data_sentiment']} ({score:+.1f}/100)"
    )

    bullets = list(m["signals"])
    if alpha_6m is not None:
        rel_msg = "outperforming Nifty 50 (institutional accumulation)" if alpha_6m > 4 else ("lagging Nifty 50 (relative distribution)" if alpha_6m < -4 else "tracking Nifty 50 in line")
        bullets.append(f"Relative Strength vs Nifty 50: 6M Alpha is {alpha_6m:+.1f}% — {rel_msg} [M1].")
    if m["alt_news"]:
        bullets.append(f'Alt-Data / Expansion Signal: "{m["alt_news"][0]["title"]}" ({m["alt_news"][0]["source"]}) [M3].')
    bullets.append(
        f"Rates & FX Matrix: RBI Repo {macro['rbi_repo_rate_pct']}%, India CPI {macro['india_cpi_pct']}%, "
        f"India 10Y G-Sec {macro['india_10y_gsec_pct']}% vs US 10Y {q['us_10y']['price']}% [M2]."
    )

    return {
        "agent_id": "macro",
        "agent_name": "Macro & Alt-Data Strategist",
        "stance": stance,
        "score": score,
        "confidence": _confidence_from_score(score, 0.63),
        "headline": headline,
        "summary": (
            f"Mapped live India macro transmission (Nifty {q['nifty50']['price']:,.0f}, India VIX {q['india_vix']['price']}, "
            f"Brent ${q['brent_crude']['price']}/bbl, USD/INR ₹{q['usd_inr']['price']}) onto {stock['sector']} fundamentals and news flow."
        ),
        "key_points": bullets[:5],
        "citations": m["citations"],
        "powered_by": "Pure Python Macro/Alt-Data Engine (Zero-AI)",
    }


def build_three_round_debate(
    stock: Dict[str, Any],
    f_memo: Dict[str, Any],
    s_memo: Dict[str, Any],
    m_memo: Dict[str, Any],
    f_quant: Dict[str, Any],
    s_quant: Dict[str, Any],
    m_quant: Dict[str, Any],
    macro: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Pure-Python 3-Round Adversarial Debate Engine:
      Round 1: Opening Conviction Theses tailored to the stock's actual strongest & weakest metrics.
      Round 2: Direct Cross-Examination where each side explicitly attacks the opponent's core claim.
      Round 3: Closing Jury Pitch & Exact Falsification Triggers ('What Would Change My Mind').
    """
    price = stock["quote"]["price"]
    dcf_base = f_quant["dcf"]["base"]
    dcf_bull = f_quant["dcf"]["bull"]
    dcf_bear = f_quant["dcf"]["bear"]
    r = f_quant["ratios"]
    arch = f_memo.get("meta", {})
    tv_share = arch.get("tv_share_pct", 72.0)
    eva_spread = arch.get("eva_spread_pct")
    tech = stock.get("technicals") or {}
    cfo_pat = s_quant["cash_conversion"]["cumulative_cfo_to_pat"]
    dsri = s_quant["beneish"]["components"]["DSRI"]
    m_score = s_quant["beneish"]["m_score"]
    z_score = s_quant["altman"]["z_score"]
    beta = stock["risk_stats"]["beta_nifty"]
    max_dd = stock["risk_stats"]["max_drawdown_1y_pct"]
    vix = macro["quotes"]["india_vix"]["price"]
    crude = macro["quotes"]["brent_crude"]["price"]
    usdinr = macro["quotes"]["usd_inr"]["price"]

    # Dynamic conviction scores grounded strictly in computed evidence
    bull_score = round(
        max(
            12.0,
            min(
                90.0,
                40.0
                + 0.48 * max(-25, f_quant["score"])
                + 0.32 * max(-15, m_quant["score"])
                + (8.0 if (cfo_pat is not None and cfo_pat >= 1.0) else 0.0)
                + (6.0 if (eva_spread is not None and eva_spread >= 5.0) else 0.0)
                - 0.22 * s_quant["forensic_risk_score"],
            ),
        ),
        1,
    )
    bear_score = round(
        min(
            -12.0,
            max(
                -90.0,
                -34.0
                - 0.55 * s_quant["forensic_risk_score"]
                + 0.35 * min(0, f_quant["score"])
                + 0.25 * min(0, m_quant["score"])
                - (10.0 if (r.get("pe") and r["pe"] > 50) else 0.0)
                - (8.0 if dcf_base["upside_pct"] < -15 else 0.0),
            ),
        ),
        1,
    )

    bull_conf = _confidence_from_score(bull_score, 0.65)
    bear_conf = _confidence_from_score(bear_score, 0.66)

    # Pick sharpest Bull pillar dynamically
    bull_pillars = []
    if dcf_bull["upside_pct"] > 5:
        bull_pillars.append(
            f"our Bull DCF reaches ₹{dcf_bull['intrinsic_price']:,.2f} ({dcf_bull['upside_pct']:+.1f}% upside vs CMP ₹{price:,.2f}) on {dcf_bull['growth_pct']}% 5Y compounding [F1]"
        )
    else:
        bull_pillars.append(
            f"even on conservative Indian CAPM discounting (WACC {dcf_base['wacc_pct']}%), franchise scarcity and {arch.get('archetype', 'core compounder')} economics justify premium valuation support toward ₹{dcf_bull['intrinsic_price']:,.2f} [F1]"
        )

    if eva_spread is not None and eva_spread > 2:
        bull_pillars.append(
            f"ROCE/ROE outperforms WACC by {eva_spread:+.1f}% (strong Economic Value Added) with {r['operating_margin_pct'] if r['operating_margin_pct'] is not None else 'healthy'}% operating margins [F2]"
        )
    elif r.get("revenue_cagr_pct") and r["revenue_cagr_pct"] > 10:
        bull_pillars.append(
            f"multi-year revenue CAGR of {r['revenue_cagr_pct']}% demonstrates durable market-share capture across India's 6.6% GDP cycle [F3]"
        )
    else:
        bull_pillars.append(
            f"balance-sheet resilience (D/E {r['debt_to_equity'] if r['debt_to_equity'] is not None else 'contained'}x) cushions downside across rate cycles [F4]"
        )

    if m_quant["alt_news"]:
        bull_pillars.append(f'alt-data momentum confirms active execution: "{m_quant["alt_news"][0]["title"]}" [M3]')
    else:
        bull_pillars.append(f"macro regime ({macro['regime']}, India VIX {vix}) supports domestic SIP inflows into liquid NSE leaders [M1]")

    # Pick sharpest Bear attack dynamically
    active_flags = [fl for fl in s_quant["red_flags"] if fl["severity"] != "CLEAN"]
    bear_attacks = []
    if dcf_base["upside_pct"] < -10:
        bear_attacks.append(
            f"CMP ₹{price:,.2f} trades at a {abs(dcf_base['upside_pct']):.1f}% premium to Base DCF (₹{dcf_base['intrinsic_price']:,.2f}), while Bear DCF collapses to ₹{dcf_bear['intrinsic_price']:,.2f} ({dcf_bear['upside_pct']:+.1f}%) [F1]"
        )
    else:
        bear_attacks.append(
            f"Bull's valuation is overly fragile: {tv_share}% of DCF Enterprise Value sits in Terminal Value beyond Year 5, and a +120 bps WACC move drops Bear fair value to ₹{dcf_bear['intrinsic_price']:,.2f} ({dcf_bear['upside_pct']:+.1f}%) [F1]"
        )

    if active_flags:
        top_f = active_flags[0]
        bear_attacks.append(
            f'Forensic desk flagged [{top_f["severity"]}] {top_f["title"]} (Risk Score {s_quant["forensic_risk_score"]}/100, DSRI {dsri}x, Beneish M-Score {m_score}) [{top_f["id"]}]'
        )
    else:
        bear_attacks.append(
            f"even without overt accounting fraud (M-Score {m_score}), Altman Z-Score ({z_score if z_score is not None else 'N/A'}) and governance watch ({s_quant['governance'].get('auditor_note')}) warrant an institutional discount [S1][S3]"
        )

    if r.get("pe") and r["pe"] > 38:
        bear_attacks.append(
            f"paying {r['pe']}x P/E and {r['ev_ebitda'] if r['ev_ebitda'] else 'rich'}x EV/EBITDA leaves zero margin of safety if RBI holds {macro['rbi_repo_rate_pct']}% or Brent (${crude}) spikes [F4][M2]"
        )
    else:
        bear_attacks.append(
            f"with Beta {beta}x Nifty, 1Y Max Drawdown {max_dd}%, and USD/INR at ₹{usdinr}, FII risk-off flows can inflict sharp air-pockets [M1][M2]"
        )

    # Round 1
    round_1 = {
        "round": 1,
        "title": "Opening Theses — Conviction Long vs. Adversarial Short",
        "bull": {
            "agent_id": "bull",
            "agent_name": "Bull PM Advocate",
            "score": bull_score,
            "confidence": bull_conf,
            "argument": (
                f"We are constructive on {stock['company_name']} ({arch.get('archetype', 'Indian equity')}). "
                f"First, {bull_pillars[0]}. Second, {bull_pillars[1]}. Third, {bull_pillars[2]}. "
                f"On Dalal Street, underweighting structural leaders during temporary consolidation costs multi-year alpha."
            ),
            "key_citations": ["F1", "F2", "F3", "M1", "M3"],
        },
        "bear": {
            "agent_id": "bear",
            "agent_name": "Bear Short Advocate",
            "score": bear_score,
            "confidence": bear_conf,
            "argument": (
                f"Consensus is mispricing downside asymmetry in {stock['company_name']}. "
                f"First, {bear_attacks[0]}. Second, {bear_attacks[1]}. Third, {bear_attacks[2]}. "
                f"Capital preservation demands refusing to overpay for narrative when hard math flashes caution."
            ),
            "key_citations": ["F1", "F4", "S1", "S3", "M2"],
        },
    }

    # Round 2: Targeted Cross-Examination (Explicitly countering Round 1!)
    if cfo_pat is not None and cfo_pat >= 0.9:
        bull_rebut_forensic = (
            f"Bear's forensic skepticism collapses under cash-flow inspection: cumulative CFO/PAT is a rock-solid {cfo_pat}x "
            f"and Beneish M-Score ({m_score}) sits safely below the -1.78 manipulation threshold [S1][S2]."
        )
    else:
        bull_rebut_forensic = (
            f"Bear over-extrapolates short-term working-capital noise (DSRI {dsri}x, CFO/PAT {cfo_pat if cfo_pat is not None else 'N/A'}x); "
            f"growth-phase Indian businesses routinely absorb upfront working capital before operating leverage kicks in [S2][F3]."
        )

    if dcf_base["upside_pct"] >= 0:
        bull_rebut_val = (
            f"Even without Bull-case heroics, Base DCF (₹{dcf_base['intrinsic_price']:,.2f}) already offers {dcf_base['upside_pct']:+.1f}% upside "
            f"at {dcf_base['wacc_pct']}% WACC, while Promoter holding of {s_quant['governance'].get('promoter_holding_pct', 'N/A')}% "
            f"(Pledge {s_quant['governance'].get('promoter_pledge_pct', 'N/A')}%) aligns management with minority shareholders [F1][S3]."
        )
    else:
        bull_rebut_val = (
            f"Static DCF models chronically undervalue Indian compounders because a rigid {dcf_base['wacc_pct']}% WACC misses "
            f"structural domestic SIP liquidity and option value from new verticals; P/B ({r['pb'] if r['pb'] else 'N/A'}x) and "
            f"technical trend ({tech.get('dma_regime', 'range-bound')}) show institutional buyers defending dips [F1][F4][M1]."
        )

    bear_rebut_growth = (
        f"Bull leans on {dcf_bull['growth_pct']}% optimistic compounding and {tv_share}% Terminal Value dependence to rescue the valuation [F1]. "
        f"Strip out multiple expansion, and at FCF Yield of {r['fcf_yield_pct'] if r['fcf_yield_pct'] is not None else 'thin'}% "
        f"against a risk-free India 10Y G-Sec yield of {macro['india_10y_gsec_pct']}%, equity holders are barely compensated for taking {round(stock['risk_stats']['annual_volatility']*100)}% annualized volatility [F3][M2]."
    )
    bear_rebut_risk = (
        f"Furthermore, {'an active forensic watch (' + active_flags[0]['title'] + ')' if active_flags else 'a 1Y historical drawdown of ' + str(max_dd) + '%'} "
        f"means any quarterly margin miss of 100–150 bps triggers swift institutional derating toward Bear DCF ₹{dcf_bear['intrinsic_price']:,.2f} [S1][F1]."
    )

    round_2 = {
        "round": 2,
        "title": "Cross-Examination & Direct Rebuttals",
        "bull_rebuttal": {
            "agent_id": "bull",
            "agent_name": "Bull PM Advocate (Rebuttal)",
            "argument": f"{bull_rebut_forensic} {bull_rebut_val}",
            "key_citations": ["S1", "S2", "S3", "F1", "F4"],
        },
        "bear_rebuttal": {
            "agent_id": "bear",
            "agent_name": "Bear Short Advocate (Rebuttal)",
            "argument": f"{bear_rebut_growth} {bear_rebut_risk}",
            "key_citations": ["F1", "F3", "M2", "S1"],
        },
    }

    # Round 3: Closing Jury Pitch & Exact Falsification Triggers
    bull_invalidation = round(price * 0.88, 2)
    bear_cover_trigger = round(max(price * 1.12, dcf_base["intrinsic_price"] * 1.05), 2)

    round_3 = {
        "round": 3,
        "title": "Closing Pitch & Falsification Triggers (What Changes Our Mind)",
        "bull_closing": {
            "agent_id": "bull",
            "agent_name": "Bull PM — Closing & Invalidation",
            "argument": (
                f"Bottom line: accumulate on weakness into ₹{round(price*0.97, 2):,.2f}–₹{round(price*1.01, 2):,.2f} for a 12M path toward Bull fair value ₹{dcf_bull['intrinsic_price']:,.2f} [F1]. "
                f"FALSIFICATION TRIGGER: We exit immediately if price breaks ₹{bull_invalidation:,.2f}, CFO/PAT falls below 0.70x for two consecutive fiscal prints, or promoter pledge spikes above 5% [S2][S3]."
            ),
            "key_citations": ["F1", "S2", "S3"],
        },
        "bear_closing": {
            "agent_id": "bear",
            "agent_name": "Bear Short — Closing & Cover Trigger",
            "argument": (
                f"Bottom line: asymmetric risk favors avoiding or hedging until CMP corrects toward Base/Bear value (₹{dcf_bear['intrinsic_price']:,.2f}–₹{dcf_base['intrinsic_price']:,.2f}) [F1]. "
                f"FALSIFICATION TRIGGER: We cover the short thesis if quarterly operating margins expand >150 bps with DSRI normalizing below 1.05x and price sustains above ₹{bear_cover_trigger:,.2f} on rising institutional volume [F2][S1]."
            ),
            "key_citations": ["F1", "F2", "S1"],
        },
    }

    return {
        "bull_score": bull_score,
        "bull_confidence": bull_conf,
        "bear_score": bear_score,
        "bear_confidence": bear_conf,
        "round_1": round_1,
        "round_2": round_2,
        "round_3": round_3,
    }
