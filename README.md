# Dalal AI Floor — Multi-Agent Autonomous Indian Hedge Fund

An interactive **Adversarial AI Trading Floor** built for Indian equities (**NSE / BSE**).

## Agents on the Floor
1. **Fundamental Analyst (`backend/quant/fundamental_engine.py`)**: Indian CAPM WACC, 5-year FCFF/FCFE DCF (Bear/Base/Bull), 5×5 WACC vs. Terminal Growth sensitivity heatmap, ROCE/ROE/multiples, plus Annual Report / Concall PDF & text footnote extraction.
2. **Forensic / Short-Seller (`backend/quant/forensic_engine.py`)**: Beneish M-Score (8-variable earnings manipulation detector), Altman Z-Score, multi-year CFO vs. PAT ("paper profit") audit, promoter pledging & governance watch, and live SEBI/auditor/RPT news scanner.
3. **Macro & Alt-Data Strategist (`backend/data/india_market.py`)**: Live Nifty 50, Bank Nifty, India VIX, USD/INR, Brent Crude, RBI Repo Rate, plus hiring/order-book/supply-chain news signals.
4. **Bull vs. Bear Adversarial Debate (`backend/agents/orchestrator.py`)**: Two-round courtroom debate (Opening Theses + Cross-Examination & Rebuttals) with clickable `[F#]` / `[S#]` / `[M#]` evidence citations.
5. **Chief Risk Officer (`backend/quant/risk_engine.py`)**: 5,000-path Student-t fat-tailed Monte Carlo simulation, 95%/99% VaR & CVaR, India macro stress shocks (Brent $100+, RBI +50bps, INR -6%, Nifty -15%), and Forensic-Gated Fractional Kelly position sizing.
6. **Self-Learning Weight Loop (`backend/learning/scorecard.py`)**: SQLite scorecard tracking every call's agent-by-agent accuracy & Brier calibration, dynamically updating each agent's Investment Committee voting weight over time.

## Running Locally

### Backend (FastAPI on port 8000)
```powershell
cd backend
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### Frontend (Vite React on port 5173)
```powershell
cd frontend
npm.cmd run dev
```

Open `http://localhost:5173`. Optionally add a `GEMINI_API_KEY` or `OPENAI_API_KEY` in `backend/.env` or via the in-app **AI Agent Engine** button.
