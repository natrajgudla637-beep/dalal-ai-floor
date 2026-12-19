"""
India Market & Macro/Alt-Data Fetcher (NSE/BSE via yfinance + Google News RSS).
Handles Indian conventions: INR (₹), Crores (₹ Cr = 1e7), Nifty 50 (^NSEI),
India VIX (^INDIAVIX), USD/INR (INR=X), Brent Crude (BZ=F), RBI policy & forensic news.
"""
from __future__ import annotations

import math
import time
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx
import numpy as np
import pandas as pd
import yfinance as yf

from config import (
    INDIA_CPI_DEFAULT,
    INDIA_GDP_GROWTH_DEFAULT,
    INDIA_GOVERNANCE_HINTS,
    INDIA_RISK_FREE_RATE,
    INDIA_UNIVERSE,
    RBI_REPO_RATE_DEFAULT,
)

_CACHE: Dict[str, tuple[float, Any]] = {}
CACHE_TTL_SEC = 900  # 15 min


def _cache_get(key: str) -> Any:
    entry = _CACHE.get(key)
    if not entry:
        return None
    ts, val = entry
    if time.time() - ts > CACHE_TTL_SEC:
        _CACHE.pop(key, None)
        return None
    return val


def _cache_set(key: str, val: Any) -> Any:
    _CACHE[key] = (time.time(), val)
    return val


def normalize_indian_ticker(raw: str) -> str:
    t = raw.strip().upper().replace(" ", "")
    if not t:
        return "RELIANCE.NS"
    if t.endswith(".NS") or t.endswith(".BO") or t.startswith("^"):
        return t
    # Common alias fixes
    aliases = {
        "ZOMATO": "ETERNAL.NS",
        "ZOMATO.NS": "ETERNAL.NS",
        "NIFTY": "^NSEI",
        "NIFTY50": "^NSEI",
    }
    if t in aliases:
        return aliases[t]
    return f"{t}.NS"


def _safe_float(val: Any, default: Optional[float] = None) -> Optional[float]:
    if val is None:
        return default
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return default
        return f
    except Exception:
        return default


def _to_crores(val: Optional[float]) -> Optional[float]:
    if val is None:
        return None
    return round(val / 1e7, 2)


def _extract_row_series(df: Optional[pd.DataFrame], candidates: List[str], fx_mult: float = 1.0) -> List[Dict[str, Any]]:
    """Extract up to 4 most recent fiscal periods for the first matching row label."""
    if df is None or df.empty:
        return []
    idx_map = {str(i).strip().lower(): i for i in df.index}
    matched_idx = None
    for cand in candidates:
        c = cand.lower()
        if c in idx_map:
            matched_idx = idx_map[c]
            break
    if matched_idx is None:
        # Substring fallback
        for cand in candidates:
            c = cand.lower()
            for k, orig in idx_map.items():
                if c in k:
                    matched_idx = orig
                    break
            if matched_idx is not None:
                break
    if matched_idx is None:
        return []

    row = df.loc[matched_idx]
    out: List[Dict[str, Any]] = []
    # Columns are typically timestamps sorted newest -> oldest
    cols = list(df.columns)[:4]
    for col in cols:
        v = _safe_float(row[col])
        if v is None:
            continue
        v_inr = v * fx_mult
        if isinstance(col, (pd.Timestamp, datetime)):
            label = f"FY{str(col.year)[2:]}"
        else:
            label = str(col)[:10]
        out.append({"period": label, "value": v_inr, "crores": _to_crores(v_inr)})
    return out


def fetch_google_news_rss(query: str, limit: int = 6) -> List[Dict[str, str]]:
    """Fetch India-localized Google News RSS headlines safely with short timeout."""
    cache_key = f"rss:{query}:{limit}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    q = urllib.parse.quote(query)
    url = f"https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"
    items: List[Dict[str, str]] = []
    try:
        with httpx.Client(timeout=6.0, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as client:
            resp = client.get(url)
            if resp.status_code == 200 and resp.text:
                root = ET.fromstring(resp.text)
                for item in root.findall(".//item")[:limit]:
                    title = (item.findtext("title") or "").strip()
                    link = (item.findtext("link") or "").strip()
                    pub_date = (item.findtext("pubDate") or "").strip()
                    source_el = item.find("source")
                    source = source_el.text.strip() if source_el is not None and source_el.text else "News"
                    if title:
                        items.append({
                            "title": title,
                            "url": link,
                            "published": pub_date[:16],
                            "source": source,
                        })
    except Exception:
        pass
    return _cache_set(cache_key, items)


def fetch_india_macro_snapshot() -> Dict[str, Any]:
    """Fetch live Dalal Street & Global Macro tickers + RBI/India macro news."""
    cached = _cache_get("india_macro_snapshot")
    if cached is not None:
        return cached

    symbols = {
        "nifty50": ("^NSEI", "Nifty 50"),
        "banknifty": ("^NSEBANK", "Bank Nifty"),
        "india_vix": ("^INDIAVIX", "India VIX"),
        "usd_inr": ("INR=X", "USD / INR"),
        "brent_crude": ("BZ=F", "Brent Crude ($/bbl)"),
        "gold": ("GC=F", "Gold ($/oz)"),
        "us_10y": ("^TNX", "US 10Y Yield (%)"),
    }

    quotes: Dict[str, Any] = {}
    for key, (sym, label) in symbols.items():
        try:
            tk = yf.Ticker(sym)
            hist = tk.history(period="1mo", interval="1d")
            if hist is not None and len(hist) >= 2:
                last_close = float(hist["Close"].iloc[-1])
                prev_close = float(hist["Close"].iloc[-2])
                first_close = float(hist["Close"].iloc[0])
                chg_1d_pct = ((last_close - prev_close) / prev_close) * 100.0 if prev_close else 0.0
                chg_1m_pct = ((last_close - first_close) / first_close) * 100.0 if first_close else 0.0
                quotes[key] = {
                    "symbol": sym,
                    "label": label,
                    "price": round(last_close, 2),
                    "change_1d_pct": round(chg_1d_pct, 2),
                    "change_1m_pct": round(chg_1m_pct, 2),
                    "live": True,
                }
                continue
        except Exception:
            pass
        # Sensible fallback if yahoo throttles one ticker
        fallback_prices = {
            "nifty50": 24350.0,
            "banknifty": 52100.0,
            "india_vix": 14.2,
            "usd_inr": 84.6,
            "brent_crude": 74.5,
            "gold": 2650.0,
            "us_10y": 4.25,
        }
        quotes[key] = {
            "symbol": sym,
            "label": label,
            "price": fallback_prices[key],
            "change_1d_pct": 0.0,
            "change_1m_pct": 0.0,
            "live": False,
        }

    macro_news = fetch_google_news_rss("RBI monetary policy repo rate India GDP inflation rupee", limit=6)
    fii_news = fetch_google_news_rss("FII DII flows NSE Nifty Dalal Street India market", limit=4)

    # Regime classification
    vix = quotes["india_vix"]["price"]
    crude = quotes["brent_crude"]["price"]
    usdinr = quotes["usd_inr"]["price"]
    nifty_1m = quotes["nifty50"]["change_1m_pct"]

    if vix > 20 or crude > 90:
        regime = "RISK-OFF / VOLATILE"
    elif nifty_1m > 1.5 and vix < 16:
        regime = "RISK-ON / CONSTRUCTIVE"
    else:
        regime = "CAUTIOUS / RANGE-BOUND"

    snapshot = {
        "as_of": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "regime": regime,
        "rbi_repo_rate_pct": RBI_REPO_RATE_DEFAULT,
        "india_cpi_pct": INDIA_CPI_DEFAULT,
        "india_gdp_growth_pct": INDIA_GDP_GROWTH_DEFAULT,
        "india_10y_gsec_pct": round(INDIA_RISK_FREE_RATE * 100, 2),
        "quotes": quotes,
        "macro_news": macro_news,
        "fii_news": fii_news,
        "pressure_flags": {
            "crude_pressure": "HIGH" if crude > 85 else ("MODERATE" if crude > 75 else "BENIGN"),
            "fx_pressure": "WEAK INR" if quotes["usd_inr"]["change_1m_pct"] > 1.0 else "STABLE",
            "vix_regime": "ELEVATED" if vix > 18 else ("CALM" if vix < 13 else "NORMAL"),
        },
    }
    return _cache_set("india_macro_snapshot", snapshot)


def fetch_stock_bundle(raw_ticker: str) -> Dict[str, Any]:
    """Fetch comprehensive Indian equity data: quote, 2Y price history, financials, news, beta vs Nifty."""
    symbol = normalize_indian_ticker(raw_ticker)
    cache_key = f"stock:{symbol}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    tk = yf.Ticker(symbol)
    info: Dict[str, Any] = {}
    try:
        info = tk.info or {}
    except Exception:
        info = {}

    hist = pd.DataFrame()
    try:
        hist = tk.history(period="2y", interval="1d")
    except Exception:
        hist = pd.DataFrame()

    # Validate we actually got data; if .NS fails try .BO
    if (hist is None or hist.empty) and symbol.endswith(".NS"):
        alt_symbol = symbol[:-3] + ".BO"
        try:
            tk_alt = yf.Ticker(alt_symbol)
            hist_alt = tk_alt.history(period="2y", interval="1d")
            if hist_alt is not None and not hist_alt.empty:
                symbol = alt_symbol
                tk = tk_alt
                hist = hist_alt
                info = tk.info or {}
        except Exception:
            pass

    if hist is None or hist.empty:
        raise ValueError(f"Could not fetch live NSE/BSE market data for '{symbol}'. Please check the ticker (e.g., RELIANCE.NS, TCS.NS, HDFCBANK.NS).")

    closes = hist["Close"].dropna()
    volumes = hist["Volume"].dropna() if "Volume" in hist.columns else pd.Series(dtype=float)

    current_price = float(closes.iloc[-1])
    prev_close = float(closes.iloc[-2]) if len(closes) >= 2 else current_price
    chg_1d_pct = ((current_price - prev_close) / prev_close) * 100.0 if prev_close else 0.0

    def _ret(days: int) -> Optional[float]:
        if len(closes) > days:
            base = float(closes.iloc[-days - 1])
            if base > 0:
                return round(((current_price - base) / base) * 100.0, 2)
        return None

    daily_returns = closes.pct_change().dropna()
    ann_vol = float(daily_returns.std() * math.sqrt(252)) if len(daily_returns) > 20 else 0.28
    ann_drift = float(daily_returns.mean() * 252) if len(daily_returns) > 20 else 0.12

    # Max drawdown over 1Y
    closes_1y = closes.tail(252)
    running_max = closes_1y.cummax()
    dd_series = (closes_1y / running_max) - 1.0
    max_dd_1y = float(dd_series.min()) if len(dd_series) > 0 else -0.15

    # Beta & 6M Relative Alpha vs Nifty 50 (^NSEI)
    beta_nifty = _safe_float(info.get("beta"), None)
    nifty_alpha_6m_pct = None
    try:
        nifty_hist = yf.Ticker("^NSEI").history(period="2y", interval="1d")
        if nifty_hist is not None and not nifty_hist.empty:
            n_closes = nifty_hist["Close"].dropna()
            if len(n_closes) > 126 and len(closes) > 126:
                n_6m = ((float(n_closes.iloc[-1]) - float(n_closes.iloc[-127])) / float(n_closes.iloc[-127])) * 100.0
                s_6m = ((current_price - float(closes.iloc[-127])) / float(closes.iloc[-127])) * 100.0
                nifty_alpha_6m_pct = round(s_6m - n_6m, 2)
            n_ret = n_closes.pct_change().dropna()
            s_ret = daily_returns.copy()
            s_ret.index = s_ret.index.tz_localize(None)
            n_ret.index = n_ret.index.tz_localize(None)
            joined = pd.concat([s_ret.rename("s"), n_ret.rename("m")], axis=1).dropna()
            if len(joined) > 60:
                cov = float(joined["s"].cov(joined["m"]))
                var = float(joined["m"].var())
                if var > 0:
                    beta_nifty = round(cov / var, 2)
    except Exception:
        pass
    if beta_nifty is None or beta_nifty <= 0.1 or beta_nifty > 3.5:
        beta_nifty = 1.05

    # Pure-Python Technicals: RSI(14), 50/200-DMA Regime, 52W High Drawdown
    rsi_14 = None
    if len(closes) > 15:
        delta = closes.diff().dropna()
        gain = delta.clip(lower=0).tail(14).mean()
        loss = (-delta.clip(upper=0)).tail(14).mean()
        if loss and loss > 0:
            rs = float(gain / loss)
            rsi_14 = round(100.0 - (100.0 / (1.0 + rs)), 1)
        elif gain > 0:
            rsi_14 = 100.0
        else:
            rsi_14 = 50.0

    sma_50_val = float(closes.tail(50).mean())
    sma_200_val = float(closes.tail(200).mean()) if len(closes) >= 200 else float(closes.mean())
    if current_price > sma_50_val and sma_50_val > sma_200_val:
        dma_regime = "Golden Cross Uptrend (Price > 50DMA > 200DMA)"
    elif current_price < sma_50_val and sma_50_val < sma_200_val:
        dma_regime = "Death Cross Downtrend (Price < 50DMA < 200DMA)"
    elif current_price > sma_200_val:
        dma_regime = "Consolidating Above 200-DMA"
    else:
        dma_regime = "Weak / Below 200-DMA"
    high_52w_val = float(closes_1y.max())
    dd_from_high_pct = round(((current_price - high_52w_val) / high_52w_val) * 100.0, 2) if high_52w_val > 0 else 0.0

    # Financial statements
    try:
        fin = tk.financials
    except Exception:
        fin = pd.DataFrame()
    try:
        bs = tk.balance_sheet
    except Exception:
        bs = pd.DataFrame()
    try:
        cf = tk.cashflow
    except Exception:
        cf = pd.DataFrame()

    # Detect financial statement reporting currency (e.g., Infosys/Dr Reddy's report IFRS in USD on Yahoo)
    fin_currency = str(info.get("financialCurrency") or "INR").upper()
    fx_mult = 1.0
    if fin_currency == "USD":
        try:
            fx_hist = yf.Ticker("INR=X").history(period="5d")
            if fx_hist is not None and not fx_hist.empty:
                fx_mult = float(fx_hist["Close"].iloc[-1])
            else:
                fx_mult = 86.0
        except Exception:
            fx_mult = 86.0

    # Extract core time-series (always normalized to INR)
    financial_series = {
        "revenue": _extract_row_series(fin, ["Total Revenue", "Operating Revenue", "Revenue"], fx_mult),
        "gross_profit": _extract_row_series(fin, ["Gross Profit"], fx_mult),
        "ebitda": _extract_row_series(fin, ["EBITDA", "Normalized EBITDA"], fx_mult),
        "ebit": _extract_row_series(fin, ["EBIT", "Operating Income"], fx_mult),
        "interest_expense": _extract_row_series(fin, ["Interest Expense", "Interest Expense Non Operating"], fx_mult),
        "net_income": _extract_row_series(fin, ["Net Income", "Net Income Common Stockholders"], fx_mult),
        "sga": _extract_row_series(fin, ["Selling General And Administration", "Selling General And Administrative"], fx_mult),
        "depreciation": _extract_row_series(cf, ["Depreciation And Amortization", "Depreciation"], fx_mult),
        "cfo": _extract_row_series(cf, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"], fx_mult),
        "capex": _extract_row_series(cf, ["Capital Expenditure", "Purchase Of PPE"], fx_mult),
        "fcf": _extract_row_series(cf, ["Free Cash Flow"], fx_mult),
        "total_assets": _extract_row_series(bs, ["Total Assets"], fx_mult),
        "current_assets": _extract_row_series(bs, ["Current Assets"], fx_mult),
        "current_liabilities": _extract_row_series(bs, ["Current Liabilities"], fx_mult),
        "receivables": _extract_row_series(bs, ["Receivables", "Accounts Receivable"], fx_mult),
        "inventory": _extract_row_series(bs, ["Inventory"], fx_mult),
        "ppe": _extract_row_series(bs, ["Net PPE", "Gross PPE"], fx_mult),
        "total_debt": _extract_row_series(bs, ["Total Debt", "Long Term Debt"], fx_mult),
        "cash": _extract_row_series(bs, ["Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents"], fx_mult),
        "equity": _extract_row_series(bs, ["Stockholders Equity", "Total Equity Gross Minority Interest", "Common Stock Equity"], fx_mult),
        "retained_earnings": _extract_row_series(bs, ["Retained Earnings"], fx_mult),
    }

    company_name = info.get("longName") or info.get("shortName") or symbol.replace(".NS", "").replace(".BO", "")
    short_sym = symbol.replace(".NS", "").replace(".BO", "")
    sector = info.get("sector") or next((u["sector"] for u in INDIA_UNIVERSE if u["symbol"] == symbol), "Indian Equities")
    industry = info.get("industry") or sector

    market_cap = _safe_float(info.get("marketCap"))
    shares_out = _safe_float(info.get("sharesOutstanding"))
    if (shares_out is None or shares_out <= 0) and market_cap and current_price > 0:
        shares_out = market_cap / current_price
    if (market_cap is None or market_cap <= 0) and shares_out and current_price > 0:
        market_cap = shares_out * current_price

    # Live company news + forensic-focused news + alt-data/hiring/supply-chain news
    company_news = fetch_google_news_rss(f'"{short_sym}" OR "{company_name}" NSE stock India', limit=6)
    forensic_news = fetch_google_news_rss(
        f'"{company_name}" (SEBI OR auditor OR pledge OR "related party" OR notice OR penalty OR resignation OR promoter)',
        limit=5,
    )
    alt_data_news = fetch_google_news_rss(
        f'"{company_name}" (hiring OR expansion OR "order book" OR "supply chain" OR capex OR launch OR plant)',
        limit=5,
    )

    # Also merge yfinance news if RSS was sparse
    if len(company_news) < 3:
        try:
            for n in (tk.news or [])[:5]:
                content = n.get("content") or n
                title = content.get("title") or ""
                if title:
                    company_news.append({
                        "title": title,
                        "url": (content.get("canonicalUrl") or {}).get("url", ""),
                        "published": str(content.get("pubDate", ""))[:16],
                        "source": (content.get("provider") or {}).get("displayName", "Yahoo Finance"),
                    })
        except Exception:
            pass

    # Governance hints + live insider/institutional ownership
    gov_hint = INDIA_GOVERNANCE_HINTS.get(symbol, {})
    held_insiders = _safe_float(info.get("heldPercentInsiders"))
    held_institutions = _safe_float(info.get("heldPercentInstitutions"))
    promoter_pct = gov_hint.get("promoter_holding_pct")
    if promoter_pct is None and held_insiders is not None:
        promoter_pct = round(held_insiders * 100, 1)

    # Compact price chart history (last 120 trading days ~6M)
    hist_tail = closes.tail(120)
    price_history = [
        {"date": idx.strftime("%Y-%m-%d"), "close": round(float(val), 2)}
        for idx, val in hist_tail.items()
    ]

    bundle = {
        "symbol": symbol,
        "short_symbol": short_sym,
        "company_name": company_name,
        "exchange": "BSE" if symbol.endswith(".BO") else "NSE",
        "currency": "INR",
        "sector": sector,
        "industry": industry,
        "summary": (info.get("longBusinessSummary") or "")[:900],
        "quote": {
            "price": round(current_price, 2),
            "prev_close": round(prev_close, 2),
            "change_1d_pct": round(chg_1d_pct, 2),
            "return_1m_pct": _ret(21),
            "return_3m_pct": _ret(63),
            "return_6m_pct": _ret(126),
            "return_1y_pct": _ret(250),
            "high_52w": round(float(closes_1y.max()), 2),
            "low_52w": round(float(closes_1y.min()), 2),
            "sma_50": round(float(closes.tail(50).mean()), 2),
            "sma_200": round(float(closes.tail(200).mean()), 2) if len(closes) >= 200 else round(float(closes.mean()), 2),
            "avg_vol_20d": int(volumes.tail(20).mean()) if len(volumes) >= 5 else 0,
            "market_cap_cr": _to_crores(market_cap),
            "enterprise_value_cr": _to_crores(_safe_float(info.get("enterpriseValue"))),
            "shares_outstanding_cr": round(shares_out / 1e7, 2) if shares_out else None,
        },
        "risk_stats": {
            "beta_nifty": round(beta_nifty, 2),
            "annual_volatility": round(ann_vol, 4),
            "annual_drift": round(ann_drift, 4),
            "max_drawdown_1y_pct": round(max_dd_1y * 100, 2),
            "daily_returns_sample": [round(float(x), 5) for x in daily_returns.tail(252).tolist()],
        },
        "technicals": {
            "rsi_14": rsi_14,
            "dma_regime": dma_regime,
            "drawdown_from_52w_high_pct": dd_from_high_pct,
            "nifty_alpha_6m_pct": nifty_alpha_6m_pct,
        },
        "yahoo_metrics": {
            "trailing_pe": _safe_float(info.get("trailingPE")),
            "forward_pe": _safe_float(info.get("forwardPE")),
            "price_to_book": _safe_float(info.get("priceToBook")),
            "ev_to_ebitda": _safe_float(info.get("enterpriseToEbitda")),
            "dividend_yield_pct": round((_safe_float(info.get("dividendYield"), 0.0) or 0.0) * 100, 2)
                if (_safe_float(info.get("dividendYield"), 0.0) or 0.0) < 0.25 else round(_safe_float(info.get("dividendYield"), 0.0) or 0.0, 2),
            "roe_pct": round((_safe_float(info.get("returnOnEquity")) or 0) * 100, 2) if info.get("returnOnEquity") is not None else None,
            "roa_pct": round((_safe_float(info.get("returnOnAssets")) or 0) * 100, 2) if info.get("returnOnAssets") is not None else None,
            "operating_margin_pct": round((_safe_float(info.get("operatingMargins")) or 0) * 100, 2) if info.get("operatingMargins") is not None else None,
            "profit_margin_pct": round((_safe_float(info.get("profitMargins")) or 0) * 100, 2) if info.get("profitMargins") is not None else None,
            "revenue_growth_pct": round((_safe_float(info.get("revenueGrowth")) or 0) * 100, 2) if info.get("revenueGrowth") is not None else None,
            "earnings_growth_pct": round((_safe_float(info.get("earningsGrowth")) or 0) * 100, 2) if info.get("earningsGrowth") is not None else None,
            "debt_to_equity": _safe_float(info.get("debtToEquity")),
            "current_ratio": _safe_float(info.get("currentRatio")),
            "target_mean_price": _safe_float(info.get("targetMeanPrice")),
            "recommendation_key": info.get("recommendationKey"),
        },
        "governance": {
            "promoter_holding_pct": promoter_pct,
            "institutional_holding_pct": round(held_institutions * 100, 1) if held_institutions is not None else None,
            "promoter_pledge_pct": gov_hint.get("promoter_pledge_pct"),
            "auditor_note": gov_hint.get("auditor_note", "Verify latest CARO 2020 & BSE/NSE shareholding filing"),
        },
        "financial_series": financial_series,
        "news": {
            "company": company_news,
            "forensic": forensic_news,
            "alt_data": alt_data_news,
        },
        "price_history": price_history,
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }
    return _cache_set(cache_key, bundle)
