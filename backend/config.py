import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BASE_DIR / ".env")

DB_PATH = BASE_DIR / "dalal_floor.db"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
DEFAULT_LLM_PROVIDER = os.getenv("LLM_PROVIDER", "auto").strip().lower()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3-flash-preview").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

# India Macroeconomic Baseline Constants (updated live where market feeds exist)
INDIA_RISK_FREE_RATE = 0.0685        # India 10Y G-Sec Yield (~6.85%)
INDIA_EQUITY_RISK_PREMIUM = 0.055    # India ERP (~5.50%)
INDIA_CORP_TAX_RATE = 0.2517         # Section 115BAA effective rate (25.17%)
RBI_REPO_RATE_DEFAULT = 6.25         # %
INDIA_CPI_DEFAULT = 4.65             # % YoY
INDIA_GDP_GROWTH_DEFAULT = 6.60      # % YoY

# Curated Dalal Street Watchlist (NSE tickers)
INDIA_UNIVERSE = [
    {"symbol": "RELIANCE.NS", "short": "RELIANCE", "name": "Reliance Industries Ltd", "sector": "Energy / Retail / Telecom"},
    {"symbol": "TCS.NS", "short": "TCS", "name": "Tata Consultancy Services", "sector": "IT Services"},
    {"symbol": "HDFCBANK.NS", "short": "HDFCBANK", "name": "HDFC Bank Ltd", "sector": "Private Banking"},
    {"symbol": "INFY.NS", "short": "INFY", "name": "Infosys Ltd", "sector": "IT Services"},
    {"symbol": "ICICIBANK.NS", "short": "ICICIBANK", "name": "ICICI Bank Ltd", "sector": "Private Banking"},
    {"symbol": "TATAMOTORS.NS", "short": "TATAMOTORS", "name": "Tata Motors Ltd", "sector": "Automobiles & EV"},
    {"symbol": "ITC.NS", "short": "ITC", "name": "ITC Ltd", "sector": "FMCG & Hotels"},
    {"symbol": "SBIN.NS", "short": "SBIN", "name": "State Bank of India", "sector": "PSU Banking"},
    {"symbol": "BHARTIARTL.NS", "short": "BHARTIARTL", "name": "Bharti Airtel Ltd", "sector": "Telecom"},
    {"symbol": "LT.NS", "short": "LT", "name": "Larsen & Toubro Ltd", "sector": "Infrastructure & Defence"},
    {"symbol": "BAJFINANCE.NS", "short": "BAJFINANCE", "name": "Bajaj Finance Ltd", "sector": "NBFC"},
    {"symbol": "SUNPHARMA.NS", "short": "SUNPHARMA", "name": "Sun Pharmaceutical Industries", "sector": "Pharmaceuticals"},
    {"symbol": "TRENT.NS", "short": "TRENT", "name": "Trent Ltd", "sector": "Retail"},
    {"symbol": "ETERNAL.NS", "short": "ETERNAL", "name": "Eternal Ltd (Zomato)", "sector": "Consumer Tech"},
    {"symbol": "ADANIENT.NS", "short": "ADANIENT", "name": "Adani Enterprises Ltd", "sector": "Conglomerate / Infra"},
    {"symbol": "HAL.NS", "short": "HAL", "name": "Hindustan Aeronautics Ltd", "sector": "Aerospace & Defence"},
    {"symbol": "DIXON.NS", "short": "DIXON", "name": "Dixon Technologies (India)", "sector": "EMS / Electronics"},
    {"symbol": "PAYTM.NS", "short": "PAYTM", "name": "One 97 Communications (Paytm)", "sector": "Fintech"},
    {"symbol": "SUZLON.NS", "short": "SUZLON", "name": "Suzlon Energy Ltd", "sector": "Renewable Energy"},
    {"symbol": "INDIGO.NS", "short": "INDIGO", "name": "InterGlobe Aviation (IndiGo)", "sector": "Aviation"},
]

# India-specific curated governance / promoter pledging / filing watch baseline
# Supplemented dynamically by live news & financial statement forensics
INDIA_GOVERNANCE_HINTS = {
    "RELIANCE.NS": {"promoter_holding_pct": 50.1, "promoter_pledge_pct": 0.0, "auditor_note": "Deloitte Haskins & Sells / Chaturvedi & Shah (Clean)"},
    "TCS.NS": {"promoter_holding_pct": 71.8, "promoter_pledge_pct": 0.0, "auditor_note": "BSR & Co. LLP (Clean)"},
    "HDFCBANK.NS": {"promoter_holding_pct": 0.0, "promoter_pledge_pct": 0.0, "auditor_note": "Widely held (HDFC merger integration watch)"},
    "INFY.NS": {"promoter_holding_pct": 14.6, "promoter_pledge_pct": 0.0, "auditor_note": "Deloitte Haskins & Sells LLP (Clean)"},
    "ICICIBANK.NS": {"promoter_holding_pct": 0.0, "promoter_pledge_pct": 0.0, "auditor_note": "Professionally managed, zero promoter pledge"},
    "TATAMOTORS.NS": {"promoter_holding_pct": 42.6, "promoter_pledge_pct": 0.0, "auditor_note": "BSR & Co. LLP (Demerger & JLR capex watch)"},
    "ITC.NS": {"promoter_holding_pct": 0.0, "promoter_pledge_pct": 0.0, "auditor_note": "Professionally managed (BAT stake overhang watch)"},
    "SBIN.NS": {"promoter_holding_pct": 57.5, "promoter_pledge_pct": 0.0, "auditor_note": "GoI majority owned; statutory central auditors"},
    "ADANIENT.NS": {"promoter_holding_pct": 74.0, "promoter_pledge_pct": 1.2, "auditor_note": "High RPT & group leverage scrutiny; monitor promoter pledge & SEBI disclosures"},
    "PAYTM.NS": {"promoter_holding_pct": 0.0, "promoter_pledge_pct": 0.0, "auditor_note": "Regulatory RBI oversight on Payments Bank; ESOP dilution watch"},
    "SUZLON.NS": {"promoter_holding_pct": 13.3, "promoter_pledge_pct": 0.0, "auditor_note": "Post-restructuring turnaround; historical dilution & WC intensity watch"},
    "TRENT.NS": {"promoter_holding_pct": 37.0, "promoter_pledge_pct": 0.0, "auditor_note": "Deloitte Haskins & Sells LLP; watch Ind AS 116 lease liabilities"},
    "ETERNAL.NS": {"promoter_holding_pct": 0.0, "promoter_pledge_pct": 0.0, "auditor_note": "Professionally managed; Blinkit dark-store capex & ESOP charges watch"},
    "BAJFINANCE.NS": {"promoter_holding_pct": 54.7, "promoter_pledge_pct": 0.0, "auditor_note": "RBI unsecured lending risk-weight & NIM compression watch"},
    "HAL.NS": {"promoter_holding_pct": 71.6, "promoter_pledge_pct": 0.0, "auditor_note": "GoI PSU; engine supply-chain (GE F404) execution risk"},
}
