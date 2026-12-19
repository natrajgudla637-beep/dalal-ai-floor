"""
Forensic Accounting & Dalal Street Short-Seller Quant Engine.
Detects earnings manipulation (Beneish M-Score), distress (Altman Z-Score),
paper profits (CFO/PAT divergence), receivables/inventory bloat, leverage jumps,
promoter pledging, auditor exits, SEBI/MCA notices, and RPT red flags.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional


def _v(series: List[Dict[str, Any]], idx: int = 0) -> Optional[float]:
    if series and len(series) > idx:
        return series[idx].get("value")
    return None


def _safe_ratio(num: Optional[float], den: Optional[float], default: float = 1.0) -> float:
    if num is None or den is None or den == 0:
        return default
    r = num / den
    return max(-5.0, min(5.0, r))


def run_forensic_analysis(stock: Dict[str, Any], uploaded_notes: str = "") -> Dict[str, Any]:
    fs = stock["financial_series"]
    quote = stock["quote"]
    gov = stock["governance"]
    forensic_news = stock["news"].get("forensic", [])
    company_news = stock["news"].get("company", [])
    sector_lower = (stock.get("sector") or "").lower()
    is_financial = any(k in sector_lower for k in ["financial", "bank", "nbfc", "insurance"])

    # 1. Multi-year CFO / PAT Cash Conversion Quality
    cfo_pat_ratios = []
    cfo_map = {x["period"]: x["value"] for x in fs["cfo"]}
    pat_map = {x["period"]: x["value"] for x in fs["net_income"]}
    cfo_sum, pat_sum = 0.0, 0.0
    for per in [x["period"] for x in fs["net_income"]][:4]:
        pat = pat_map.get(per)
        cfo = cfo_map.get(per)
        if pat is not None and cfo is not None:
            cfo_sum += cfo
            pat_sum += pat
            ratio = round(cfo / pat, 2) if pat > 0 else None
            cfo_pat_ratios.append({
                "period": per,
                "cfo_cr": round(cfo / 1e7, 2),
                "pat_cr": round(pat / 1e7, 2),
                "cfo_to_pat": ratio,
            })

    cumulative_cfo_pat = round(cfo_sum / pat_sum, 2) if pat_sum > 0 else None

    # 2. Beneish M-Score (8-variable earnings manipulation model; non-financials)
    # M = -4.84 + 0.92*DSRI + 0.528*GMI + 0.404*AQI + 0.892*SGI + 0.115*DEPI - 0.172*SGAI + 4.679*TATA - 0.327*LVGI
    rev_0, rev_1 = _v(fs["revenue"], 0), _v(fs["revenue"], 1)
    gp_0, gp_1 = _v(fs["gross_profit"], 0), _v(fs["gross_profit"], 1)
    rec_0, rec_1 = _v(fs["receivables"], 0), _v(fs["receivables"], 1)
    ca_0, ca_1 = _v(fs["current_assets"], 0), _v(fs["current_assets"], 1)
    cl_0, cl_1 = _v(fs["current_liabilities"], 0), _v(fs["current_liabilities"], 1)
    ta_0, ta_1 = _v(fs["total_assets"], 0), _v(fs["total_assets"], 1)
    ppe_0, ppe_1 = _v(fs["ppe"], 0), _v(fs["ppe"], 1)
    dep_0, dep_1 = abs(_v(fs["depreciation"], 0) or 0), abs(_v(fs["depreciation"], 1) or 0)
    sga_0, sga_1 = _v(fs["sga"], 0), _v(fs["sga"], 1)
    debt_0, debt_1 = _v(fs["total_debt"], 0) or 0.0, _v(fs["total_debt"], 1) or 0.0
    ni_0 = _v(fs["net_income"], 0)
    cfo_0 = _v(fs["cfo"], 0)

    dsri = _safe_ratio(_safe_ratio(rec_0, rev_0, 0.1), _safe_ratio(rec_1, rev_1, 0.1), 1.0)
    gmi = _safe_ratio(_safe_ratio(gp_1, rev_1, 0.3), _safe_ratio(gp_0, rev_0, 0.3), 1.0)
    aqi_0 = 1.0 - ((ca_0 or 0) + (ppe_0 or 0)) / ta_0 if (ta_0 and ta_0 > 0) else 0.25
    aqi_1 = 1.0 - ((ca_1 or 0) + (ppe_1 or 0)) / ta_1 if (ta_1 and ta_1 > 0) else 0.25
    aqi = _safe_ratio(max(0.05, aqi_0), max(0.05, aqi_1), 1.0)
    sgi = _safe_ratio(rev_0, rev_1, 1.0)
    dep_rate_0 = dep_0 / (dep_0 + (ppe_0 or 1.0)) if dep_0 > 0 else 0.1
    dep_rate_1 = dep_1 / (dep_1 + (ppe_1 or 1.0)) if dep_1 > 0 else 0.1
    depi = _safe_ratio(dep_rate_1, dep_rate_0, 1.0)
    sgai = _safe_ratio(_safe_ratio(sga_0, rev_0, 0.1), _safe_ratio(sga_1, rev_1, 0.1), 1.0)
    lvg_0 = (debt_0 + (cl_0 or 0)) / ta_0 if (ta_0 and ta_0 > 0) else 0.4
    lvg_1 = (debt_1 + (cl_1 or 0)) / ta_1 if (ta_1 and ta_1 > 0) else 0.4
    lvgi = _safe_ratio(lvg_0, lvg_1, 1.0)
    tata = ((ni_0 - cfo_0) / ta_0) if (ni_0 is not None and cfo_0 is not None and ta_0 and ta_0 > 0) else 0.0
    tata = max(-0.5, min(0.5, tata))

    beneish_m = round(
        -4.84
        + 0.92 * dsri
        + 0.528 * gmi
        + 0.404 * aqi
        + 0.892 * sgi
        + 0.115 * depi
        - 0.172 * sgai
        + 4.679 * tata
        - 0.327 * lvgi,
        2,
    )
    beneish_status = "N/A (Financial Sector)" if is_financial else (
        "ELEVATED MANIPULATION RISK" if beneish_m > -1.78 else ("WATCHLIST" if beneish_m > -2.22 else "CLEAN")
    )

    # 3. Altman Z-Score (for non-financials)
    altman_z = None
    altman_status = "N/A (Financial Sector)"
    if not is_financial and ta_0 and ta_0 > 0:
        wc = (ca_0 or 0.0) - (cl_0 or 0.0)
        re_0 = _v(fs["retained_earnings"], 0) or (ni_0 or 0.0) * 3.0
        ebit_0 = _v(fs["ebit"], 0) or (ni_0 or 0.0) * 1.35
        mcap_inr = (quote.get("market_cap_cr") or 0.0) * 1e7
        total_liab = max(1.0, ta_0 - (_v(fs["equity"], 0) or ta_0 * 0.4))
        z = (
            1.2 * (wc / ta_0)
            + 1.4 * (re_0 / ta_0)
            + 3.3 * (ebit_0 / ta_0)
            + 0.6 * (mcap_inr / total_liab)
            + 1.0 * ((rev_0 or 0.0) / ta_0)
        )
        altman_z = round(z, 2)
        altman_status = "SAFE ZONE" if altman_z > 2.99 else ("GREY ZONE" if altman_z >= 1.81 else "DISTRESS ZONE")

    # 4. Build Forensic Red-Flag Ledger
    red_flags: List[Dict[str, Any]] = []
    risk_points = 12  # baseline Dalal Street skepticism floor

    if not is_financial and beneish_m > -1.78:
        risk_points += 24
        red_flags.append({
            "id": "S1",
            "category": "Earnings Manipulation",
            "severity": "HIGH",
            "title": f"Beneish M-Score breach ({beneish_m} > -1.78 threshold)",
            "detail": f"Elevated accruals/receivables profile (DSRI={dsri:.2f}, TATA={tata:.3f}, SGI={sgi:.2f}). Demands deep revenue-recognition & footnote audit.",
        })
    elif not is_financial and beneish_m > -2.22:
        risk_points += 10
        red_flags.append({
            "id": "S1",
            "category": "Earnings Quality",
            "severity": "MEDIUM",
            "title": f"Beneish M-Score in watchlist band ({beneish_m})",
            "detail": f"Below -1.78 trigger but worth monitoring receivables (DSRI={dsri:.2f}) and accruals (TATA={tata:.3f}).",
        })

    if not is_financial and cumulative_cfo_pat is not None:
        if cumulative_cfo_pat < 0.65:
            risk_points += 22
            red_flags.append({
                "id": "S2",
                "category": "Cash Conversion (Paper Profits)",
                "severity": "HIGH",
                "title": f"Weak Cumulative CFO/PAT ({cumulative_cfo_pat:.2f}x < 0.70x)",
                "detail": "Operating cash flows significantly trail reported Net Profit — classic Dalal Street signal of working-capital bloat or aggressive revenue booking.",
            })
        elif cumulative_cfo_pat < 0.85:
            risk_points += 8
            red_flags.append({
                "id": "S2",
                "category": "Cash Conversion",
                "severity": "MEDIUM",
                "title": f"Moderate CFO/PAT conversion ({cumulative_cfo_pat:.2f}x)",
                "detail": "Cash conversion is slightly below the 1.0x gold standard; inspect trade receivables and unbilled revenue.",
            })

    if not is_financial and dsri > 1.25:
        risk_points += 14
        red_flags.append({
            "id": "S3",
            "category": "Receivables Divergence",
            "severity": "HIGH",
            "title": f"Receivables growing faster than sales (DSRI = {dsri:.2f}x)",
            "detail": "Days Sales Receivable Index above 1.25x warns of channel stuffing or stretched credit terms to sustain headline topline.",
        })

    if altman_z is not None and altman_z < 1.81:
        risk_points += 20
        red_flags.append({
            "id": "S4",
            "category": "Balance Sheet Distress",
            "severity": "CRITICAL",
            "title": f"Altman Z-Score in Distress Zone ({altman_z} < 1.81)",
            "detail": "Leverage and liquidity ratios signal heightened solvency or refinancing vulnerability during tight credit cycles.",
        })

    # Promoter pledging check
    pledge_pct = gov.get("promoter_pledge_pct")
    if pledge_pct is not None and pledge_pct > 15.0:
        risk_points += 26
        red_flags.append({
            "id": "S5",
            "category": "Promoter Pledging",
            "severity": "CRITICAL",
            "title": f"Heavy Promoter Pledging ({pledge_pct:.1f}%)",
            "detail": "High promoter share pledge creates margin-call cascade risk during market drawdowns.",
        })
    elif pledge_pct is not None and pledge_pct > 0.5:
        risk_points += 8
        red_flags.append({
            "id": "S5",
            "category": "Promoter Pledging",
            "severity": "MEDIUM",
            "title": f"Non-zero Promoter Pledging ({pledge_pct:.1f}%)",
            "detail": "Monitor quarterly BSE/NSE encumbrance filings for any incremental pledge creation.",
        })

    # Debt surge check
    if not is_financial and debt_1 and debt_1 > 0 and debt_0 > debt_1 * 1.35:
        pct_jump = round(((debt_0 - debt_1) / debt_1) * 100, 1)
        risk_points += 12
        red_flags.append({
            "id": "S6",
            "category": "Leverage Spike",
            "severity": "MEDIUM",
            "title": f"Total Debt surged +{pct_jump}% YoY",
            "detail": f"Debt expanded from ₹{debt_1/1e7:,.0f} Cr to ₹{debt_0/1e7:,.0f} Cr; verify whether funded capex generates ROCE > WACC.",
        })

    # 5. Live News & Uploaded Footnotes Forensic Keyword Scanner
    forensic_patterns = [
        (r"\b(auditor\s+resign|resignation\s+of\s+auditor|qualified\s+opinion|emphasis\s+of\s+matter|caro)\b", "Auditor / CARO Flag", "CRITICAL", 22),
        (r"\b(sebi\s+notice|sebi\s+order|show\s+cause|ed\s+raid|sfio|penalty|fraud|whistleblower)\b", "Regulatory / SEBI / Enforcement", "HIGH", 16),
        (r"\b(related\s+party|rpt\s+|promoter\s+entity|inter-corporate\s+deposit|icd\s+|loan\s+to\s+promoter)\b", "Related-Party Transaction (RPT)", "HIGH", 14),
        (r"\b(pledge|encumbrance|margin\s+call|promoter\s+sell|promoter\s+stake\s+sale|bulk\s+deal)\b", "Promoter Pledge / Selling", "MEDIUM", 10),
        (r"\b(contingent\s+liabilit|tax\s+demand|gst\s+notice|litigation|cfo\s+resign)\b", "Contingent Liability / KMP Exit", "MEDIUM", 10),
    ]

    news_blob = "\n".join([f"{n['title']} ({n['source']})" for n in (forensic_news + company_news)])
    combined_scan_text = f"{news_blob}\n{gov.get('auditor_note', '')}\n{uploaded_notes}"
    matched_categories = set()

    for pattern, cat, sev, pts in forensic_patterns:
        m = re.search(pattern, combined_scan_text, flags=re.IGNORECASE)
        if m and cat not in matched_categories:
            matched_categories.add(cat)
            # Extract short matching snippet
            start = max(0, m.start() - 45)
            end = min(len(combined_scan_text), m.end() + 75)
            snippet = combined_scan_text[start:end].replace("\n", " ").strip()
            # Keep governance note hits lighter than actual SEBI/auditor hits
            actual_pts = pts if (m.start() < len(news_blob) or m.start() >= len(news_blob) + len(gov.get("auditor_note", ""))) else max(5, pts // 2)
            risk_points += actual_pts
            red_flags.append({
                "id": f"S{len(red_flags)+1}",
                "category": cat,
                "severity": sev,
                "title": f"{cat} signal detected in filings/news scan",
                "detail": f'Matched context: "...{snippet}..."',
            })

    if not red_flags:
        red_flags.append({
            "id": "S1",
            "category": "Forensic Screen",
            "severity": "CLEAN",
            "title": "No critical accounting manipulation or governance triggers found",
            "detail": "Beneish M-Score, cash conversion, and live SEBI/auditor news screens returned no severe short-seller flags.",
        })

    forensic_risk_score = min(100, max(5, int(risk_points)))
    # Convert forensic risk (0..100 where high = dangerous) into directional agent score (-100 bearish to +40 clean)
    # Note: Forensic agent is structurally skeptical — even clean companies get modest positive, dirty ones get deep negative.
    directional_score = round(35.0 - forensic_risk_score * 1.25, 1)
    directional_score = max(-95.0, min(40.0, directional_score))

    veto_triggered = any(f["severity"] == "CRITICAL" for f in red_flags) or forensic_risk_score >= 70

    citations = [
        {
            "id": "S1",
            "label": f"Beneish M-Score: {beneish_m} ({beneish_status}) | Altman Z: {altman_z if altman_z is not None else 'N/A'} ({altman_status})",
            "source": "Python Forensic Accounting Engine",
        },
        {
            "id": "S2",
            "label": f"Cumulative CFO/PAT: {cumulative_cfo_pat if cumulative_cfo_pat is not None else 'N/A'}x | DSRI: {dsri:.2f} | TATA: {tata:.3f}",
            "source": "Multi-Year Cash Flow vs Accruals Audit",
        },
        {
            "id": "S3",
            "label": f"Promoter Holding: {gov.get('promoter_holding_pct', 'N/A')}% | Pledge: {gov.get('promoter_pledge_pct', 'N/A')}% | Note: {gov.get('auditor_note')}",
            "source": "India Governance & Shareholding Screen",
        },
    ]
    for idx, fn in enumerate(forensic_news[:2], start=4):
        citations.append({
            "id": f"S{idx}",
            "label": fn["title"],
            "source": f"{fn['source']} ({fn['published']})",
            "url": fn.get("url", ""),
        })

    return {
        "score": directional_score,
        "forensic_risk_score": forensic_risk_score,
        "risk_tier": "CRITICAL" if forensic_risk_score >= 70 else ("ELEVATED" if forensic_risk_score >= 45 else ("MODERATE" if forensic_risk_score >= 25 else "LOW / CLEAN")),
        "veto_triggered": veto_triggered,
        "beneish": {
            "m_score": beneish_m,
            "threshold": -1.78,
            "status": beneish_status,
            "components": {
                "DSRI": round(dsri, 3),
                "GMI": round(gmi, 3),
                "AQI": round(aqi, 3),
                "SGI": round(sgi, 3),
                "DEPI": round(depi, 3),
                "SGAI": round(sgai, 3),
                "LVGI": round(lvgi, 3),
                "TATA": round(tata, 4),
            },
        },
        "altman": {
            "z_score": altman_z,
            "status": altman_status,
        },
        "cash_conversion": {
            "cumulative_cfo_to_pat": cumulative_cfo_pat,
            "periods": list(reversed(cfo_pat_ratios)),
        },
        "governance": gov,
        "red_flags": red_flags,
        "forensic_news": forensic_news,
        "citations": citations,
    }
