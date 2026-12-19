export interface UniverseItem {
  symbol: string
  short: string
  name: string
  sector: string
}

export interface MacroQuote {
  symbol: string
  label: string
  price: number
  change_1d_pct: number
  change_1m_pct: number
  live: boolean
}

export interface MacroSnapshot {
  as_of: string
  regime: string
  rbi_repo_rate_pct: number
  india_cpi_pct: number
  india_gdp_growth_pct: number
  india_10y_gsec_pct: number
  quotes: Record<string, MacroQuote>
  macro_news: NewsItem[]
  fii_news: NewsItem[]
  pressure_flags: {
    crude_pressure: string
    fx_pressure: string
    vix_regime: string
  }
}

export interface NewsItem {
  title: string
  url: string
  published: string
  source: string
}

export interface Citation {
  id: string
  label: string
  source: string
  url?: string
}

export interface StockMarketData {
  symbol: string
  short_symbol: string
  company_name: string
  exchange: string
  sector: string
  industry: string
  quote: {
    price: number
    prev_close: number
    change_1d_pct: number
    return_1m_pct: number | null
    return_3m_pct: number | null
    return_6m_pct: number | null
    return_1y_pct: number | null
    high_52w: number
    low_52w: number
    sma_50: number
    sma_200: number
    avg_vol_20d: number
    market_cap_cr: number | null
    enterprise_value_cr: number | null
    shares_outstanding_cr: number | null
  }
  risk_stats: {
    beta_nifty: number
    annual_volatility: number
    annual_drift: number
    max_drawdown_1y_pct: number
  }
  technicals?: {
    rsi_14: number | null
    dma_regime: string
    drawdown_from_52w_high_pct: number
    nifty_alpha_6m_pct: number | null
  }
  governance: {
    promoter_holding_pct: number | null
    institutional_holding_pct: number | null
    promoter_pledge_pct: number | null
    auditor_note: string
  }
  price_history: { date: string; close: number }[]
  news: {
    company: NewsItem[]
    forensic: NewsItem[]
    alt_data: NewsItem[]
  }
  fetched_at: string
}

export interface AgentMemo {
  agent_id: string
  agent_name: string
  stance: 'BULLISH' | 'BEARISH' | 'NEUTRAL' | string
  score: number
  confidence: number
  headline: string
  summary: string
  key_points: string[]
  citations: Citation[]
  powered_by?: string
}

export interface FundamentalQuant {
  score: number
  valuation_method: string
  is_financial_sector: boolean
  ratios: Record<string, number | null>
  wacc_breakdown: {
    risk_free_rate_pct: number
    equity_risk_premium_pct: number
    beta_nifty: number
    cost_of_equity_pct: number
    after_tax_cost_of_debt_pct: number
    wacc_pct: number
    base_fcf_cr: number
  }
  dcf: {
    bear: { intrinsic_price: number; upside_pct: number; growth_pct: number; wacc_pct: number; terminal_g_pct: number }
    base: {
      intrinsic_price: number
      upside_pct: number
      growth_pct: number
      wacc_pct: number
      terminal_g_pct: number
      equity_value_cr: number
      pv_fcf_cr: number
      pv_terminal_cr: number
      projections: { year: string; fcf_cr: number; pv_cr: number; growth_pct: number }[]
    }
    bull: { intrinsic_price: number; upside_pct: number; growth_pct: number; wacc_pct: number; terminal_g_pct: number }
    margin_of_safety_pct: number
    sensitivity_tg_headers: number[]
    sensitivity_grid: {
      wacc_pct: number
      cells: { wacc_pct: number; terminal_g_pct: number; fair_price: number; upside_pct: number }[]
    }[]
  }
  multi_year_financials: { period: string; revenue_cr: number | null; pat_cr: number | null; cfo_cr: number | null }[]
  footnote_signals: string[]
  citations: Citation[]
}

export interface ForensicQuant {
  score: number
  forensic_risk_score: number
  risk_tier: string
  veto_triggered: boolean
  beneish: {
    m_score: number
    threshold: number
    status: string
    components: Record<string, number>
  }
  altman: {
    z_score: number | null
    status: string
  }
  cash_conversion: {
    cumulative_cfo_to_pat: number | null
    periods: { period: string; cfo_cr: number; pat_cr: number; cfo_to_pat: number | null }[]
  }
  governance: StockMarketData['governance']
  red_flags: { id: string; category: string; severity: string; title: string; detail: string }[]
  forensic_news: NewsItem[]
  citations: Citation[]
}

export interface MacroQuant {
  score: number
  regime: string
  alt_data_sentiment: string
  signals: string[]
  alt_news: NewsItem[]
  citations: Citation[]
}

export interface DebateRound1 {
  round: number
  title: string
  bull: { agent_id: string; agent_name: string; score: number; confidence: number; argument: string; key_citations: string[] }
  bear: { agent_id: string; agent_name: string; score: number; confidence: number; argument: string; key_citations: string[] }
}

export interface DebateRound2 {
  round: number
  title: string
  bull_rebuttal: { agent_id: string; agent_name: string; argument: string; key_citations: string[] }
  bear_rebuttal: { agent_id: string; agent_name: string; argument: string; key_citations: string[] }
}

export interface DebateRound3 {
  round: number
  title: string
  bull_closing: { agent_id: string; agent_name: string; argument: string; key_citations: string[] }
  bear_closing: { agent_id: string; agent_name: string; argument: string; key_citations: string[] }
}

export interface RiskMemo {
  agent_id: string
  agent_name: string
  verdict: string
  composite_score: number
  agent_dispersion: number
  weights_applied: Record<string, number>
  agent_contributions: Record<string, number>
  summary: string
  prediction_id: number
}

export interface RiskResult {
  verdict: string
  recommended_position_pct: number
  allocated_capital_lakhs: number
  capital_lakhs: number
  horizon_months: number
  entry_zone: { low: number; high: number }
  target_price: number
  stop_loss: number
  implied_upside_pct: number
  risk_reward_ratio: number
  monte_carlo: {
    n_paths: number
    model: string
    expected_ann_drift_pct: number
    annual_volatility_pct: number
    percentiles_price: { p5: number; p25: number; p50: number; p75: number; p95: number }
    percentiles_return_pct: { p5: number; p25: number; p50: number; p75: number; p95: number }
    var_95_pct: number
    var_99_pct: number
    cvar_95_pct: number
    median_max_drawdown_pct: number
    prob_profit_pct: number
    prob_gt_15_pct: number
    prob_drawdown_20_pct: number
    histogram: { bin_start: number; bin_end: number; mid_pct: number; count: number; prob_pct: number }[]
    fan_chart: { step: number; label: string; p10: number; p50: number; p90: number }[]
  }
  sizing_factors: {
    raw_quarter_kelly_pct: number
    forensic_multiplier: number
    dispersion_multiplier: number
    vix_multiplier: number
    forensic_veto_active: boolean
  }
  stress_tests: { scenario: string; shock_impact_pct: number; transmission: string }[]
}

export interface ScorecardAgent {
  agent_id: string
  name: string
  role: string
  weight: number
  weight_pct: number
  total_calls: number
  correct_calls: number
  accuracy_pct: number
  calibration_score: number
  streak: number
  updated_at: string
}

export interface ScorecardPrediction {
  id: number
  symbol: string
  company_name: string
  created_at: string
  horizon_months: number
  entry_price: number
  target_price: number
  stop_loss: number
  verdict: string
  composite_score: number
  position_size_pct: number
  status: 'OPEN' | 'RESOLVED'
  is_seeded: boolean
  outcome_price: number | null
  realized_return_pct: number | null
  evaluated_at: string | null
  agent_calls: Record<string, { stance: string; score: number; confidence: number }>
  weights_used: Record<string, number>
  agent_outcomes: Record<string, {
    stance: string
    correct: boolean
    old_weight: number
    new_weight: number
    weight_delta_pct: number
  }> | null
}

export interface ScorecardState {
  agents: ScorecardAgent[]
  weight_history: { id: number; label: string; weights: Record<string, number>; created_at: string }[]
  predictions: ScorecardPrediction[]
  summary: {
    total_predictions: number
    resolved_predictions: number
    open_predictions: number
    top_agent: string | null
    top_weight_pct: number
  }
}
