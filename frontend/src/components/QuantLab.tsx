import React from 'react'
import { Calculator, ShieldAlert, Activity, AlertTriangle, CheckCircle2 } from 'lucide-react'
import { ForensicQuant, FundamentalQuant, RiskResult } from '../types'
import { CfoPatChart, MonteCarloFanChart, MonteCarloHistogram } from './Charts'

export function QuantLab({
  cmp,
  fundamental,
  forensic,
  risk,
}: {
  cmp: number
  fundamental: FundamentalQuant | null
  forensic: ForensicQuant | null
  risk: RiskResult | null
}) {
  if (!fundamental && !forensic && !risk) {
    return (
      <div className="bg-[#0B101B] border border-slate-800 rounded-xl p-10 text-center text-sm text-slate-400">
        Run an analysis to populate the Python DCF, Forensic M-Score, and 5,000-path Monte Carlo Lab.
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* SECTION 1: DCF VALUATION & 5x5 SENSITIVITY HEATMAP */}
      {fundamental && (
        <div className="bg-[#0B101B] border border-slate-800 rounded-xl p-5">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <div className="flex items-center gap-2">
              <Calculator className="w-4 h-4 text-sky-400" />
              <h3 className="text-sm font-bold text-slate-100">
                Python {fundamental.valuation_method} — INR Sensitivity Lab
              </h3>
            </div>
            <div className="flex items-center gap-3 text-xs font-mono">
              <span className="text-slate-400">
                WACC <strong className="text-sky-300">{fundamental.wacc_breakdown.wacc_pct}%</strong>
              </span>
              <span className="text-slate-400">
                Rf <strong className="text-slate-200">{fundamental.wacc_breakdown.risk_free_rate_pct}%</strong>
              </span>
              <span className="text-slate-400">
                Beta <strong className="text-slate-200">{fundamental.wacc_breakdown.beta_nifty}x</strong>
              </span>
            </div>
          </div>

          {/* Bear / Base / Bull Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-5">
            {[
              { label: 'BEAR DCF', data: fundamental.dcf.bear, tone: 'border-red-500/30 bg-red-950/15 text-red-300' },
              { label: 'BASE DCF', data: fundamental.dcf.base, tone: 'border-sky-500/40 bg-sky-950/20 text-sky-300' },
              { label: 'BULL DCF', data: fundamental.dcf.bull, tone: 'border-emerald-500/30 bg-emerald-950/15 text-emerald-300' },
            ].map((s) => (
              <div key={s.label} className={`rounded-lg border p-3.5 ${s.tone}`}>
                <div className="text-[10px] font-mono uppercase tracking-wider opacity-80">{s.label}</div>
                <div className="text-xl font-mono font-bold tabular-nums mt-1">
                  ₹{s.data.intrinsic_price.toLocaleString('en-IN')}
                </div>
                <div className="text-xs font-mono mt-0.5">
                  {s.data.upside_pct >= 0 ? '+' : ''}
                  {s.data.upside_pct}% vs CMP ₹{cmp.toLocaleString('en-IN')}
                </div>
                <div className="text-[10px] font-mono text-slate-400 mt-1">
                  5Y g={s.data.growth_pct}% • WACC={s.data.wacc_pct}% • Term g={s.data.terminal_g_pct}%
                </div>
              </div>
            ))}
          </div>

          {/* 5x5 Sensitivity Heatmap */}
          <div className="overflow-x-auto">
            <div className="text-[11px] font-mono uppercase tracking-wider text-slate-400 mb-2">
              5×5 Intrinsic Value Sensitivity Matrix (Rows: WACC % | Columns: Terminal Growth %)
            </div>
            <table className="w-full text-xs font-mono border-collapse">
              <thead>
                <tr>
                  <th className="p-2 text-left text-slate-400 border border-slate-800 bg-[#101726]">WACC \ Term g</th>
                  {fundamental.dcf.sensitivity_tg_headers.map((tg) => (
                    <th key={tg} className="p-2 text-center text-slate-300 border border-slate-800 bg-[#101726]">
                      {tg}%
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {fundamental.dcf.sensitivity_grid.map((row, rIdx) => (
                  <tr key={row.wacc_pct}>
                    <td className="p-2 font-semibold text-slate-300 border border-slate-800 bg-[#101726]">
                      {row.wacc_pct}%
                    </td>
                    {row.cells.map((cell, cIdx) => {
                      const isCenter = rIdx === 2 && cIdx === 2
                      const bg =
                        cell.upside_pct >= 20
                          ? 'bg-emerald-500/25 text-emerald-200'
                          : cell.upside_pct >= 5
                            ? 'bg-emerald-500/12 text-emerald-300'
                            : cell.upside_pct <= -20
                              ? 'bg-red-500/25 text-red-200'
                              : cell.upside_pct <= -5
                                ? 'bg-red-500/12 text-red-300'
                                : 'bg-slate-800/40 text-slate-200'
                      return (
                        <td
                          key={cIdx}
                          className={`p-2 text-center border border-slate-800 tabular-nums ${bg} ${
                            isCenter ? 'ring-2 ring-sky-400 font-bold' : ''
                          }`}
                        >
                          <div>₹{Math.round(cell.fair_price).toLocaleString('en-IN')}</div>
                          <div className="text-[10px] opacity-80">
                            {cell.upside_pct >= 0 ? '+' : ''}
                            {cell.upside_pct}%
                          </div>
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* SECTION 2: FORENSIC ACCOUNTING & RED-FLAG AUDIT */}
      {forensic && (
        <div className="bg-[#0B101B] border border-slate-800 rounded-xl p-5">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <div className="flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-red-400" />
              <h3 className="text-sm font-bold text-slate-100">Forensic Accounting & Dalal Street Governance Audit</h3>
            </div>
            <span
              className={`px-2.5 py-1 rounded font-mono text-xs font-bold border ${
                forensic.forensic_risk_score >= 65
                  ? 'bg-red-500/20 text-red-300 border-red-500/40'
                  : forensic.forensic_risk_score >= 40
                    ? 'bg-amber-500/20 text-amber-300 border-amber-500/40'
                    : 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
              }`}
            >
              RISK SCORE: {forensic.forensic_risk_score}/100 ({forensic.risk_tier})
            </span>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {/* Left: Beneish M-Score & Altman Z & CFO/PAT Chart */}
            <div className="space-y-4">
              <div className="grid grid-cols-3 gap-2.5">
                <div className="p-3 rounded-lg bg-[#101726] border border-slate-800">
                  <div className="text-[10px] font-mono text-slate-400">BENEISH M-SCORE</div>
                  <div className="text-lg font-mono font-bold text-slate-100 mt-0.5">{forensic.beneish.m_score}</div>
                  <div className="text-[10px] font-mono text-slate-400 mt-0.5">Trigger &gt; -1.78</div>
                </div>
                <div className="p-3 rounded-lg bg-[#101726] border border-slate-800">
                  <div className="text-[10px] font-mono text-slate-400">ALTMAN Z-SCORE</div>
                  <div className="text-lg font-mono font-bold text-slate-100 mt-0.5">
                    {forensic.altman.z_score ?? 'N/A'}
                  </div>
                  <div className="text-[10px] font-mono text-slate-400 mt-0.5">{forensic.altman.status}</div>
                </div>
                <div className="p-3 rounded-lg bg-[#101726] border border-slate-800">
                  <div className="text-[10px] font-mono text-slate-400">CUM. CFO / PAT</div>
                  <div className="text-lg font-mono font-bold text-slate-100 mt-0.5">
                    {forensic.cash_conversion.cumulative_cfo_to_pat !== null
                      ? `${forensic.cash_conversion.cumulative_cfo_to_pat}x`
                      : 'N/A'}
                  </div>
                  <div className="text-[10px] font-mono text-slate-400 mt-0.5">Gold Std ≥ 1.0x</div>
                </div>
              </div>

              <div className="p-3.5 rounded-lg bg-[#101726] border border-slate-800">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-[11px] font-mono uppercase text-slate-400">Multi-Year PAT vs Operating Cash Flow (₹ Cr)</span>
                  <div className="flex items-center gap-3 text-[10px] font-mono">
                    <span className="text-sky-400">■ PAT</span>
                    <span className="text-emerald-400">■ CFO</span>
                  </div>
                </div>
                <CfoPatChart periods={forensic.cash_conversion.periods} />
              </div>

              {/* 8 Beneish Factors */}
              <div className="grid grid-cols-4 gap-2">
                {Object.entries(forensic.beneish.components).map(([k, v]) => (
                  <div key={k} className="p-2 rounded bg-[#101726] border border-slate-800/80 text-center">
                    <div className="text-[10px] font-mono text-slate-500">{k}</div>
                    <div className="text-xs font-mono font-semibold text-slate-200">{v}</div>
                  </div>
                ))}
              </div>
            </div>

            {/* Right: Red-Flag Ledger & India Governance */}
            <div className="space-y-3">
              <div className="p-3.5 rounded-lg bg-[#101726] border border-slate-800 flex flex-wrap justify-between gap-2 text-xs font-mono">
                <div>
                  <span className="text-slate-400">Promoter Holding: </span>
                  <strong className="text-slate-100">{forensic.governance.promoter_holding_pct ?? 'N/A'}%</strong>
                </div>
                <div>
                  <span className="text-slate-400">Promoter Pledge: </span>
                  <strong className={forensic.governance.promoter_pledge_pct && forensic.governance.promoter_pledge_pct > 5 ? 'text-red-400' : 'text-emerald-400'}>
                    {forensic.governance.promoter_pledge_pct ?? 'N/A'}%
                  </strong>
                </div>
                <div className="w-full text-[11px] text-slate-400 mt-1">
                  Auditor / Governance Watch: <span className="text-slate-200">{forensic.governance.auditor_note}</span>
                </div>
              </div>

              <div className="space-y-2.5 max-h-72 overflow-y-auto pr-1">
                {forensic.red_flags.map((flag, i) => {
                  const isClean = flag.severity === 'CLEAN'
                  const badge =
                    flag.severity === 'CRITICAL'
                      ? 'bg-red-500/25 text-red-200 border-red-500/50'
                      : flag.severity === 'HIGH'
                        ? 'bg-rose-500/20 text-rose-300 border-rose-500/40'
                        : flag.severity === 'MEDIUM'
                          ? 'bg-amber-500/20 text-amber-300 border-amber-500/40'
                          : 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
                  return (
                    <div key={i} className="p-3 rounded-lg bg-[#101726] border border-slate-800">
                      <div className="flex items-center justify-between gap-2 mb-1">
                        <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-100">
                          {isClean ? (
                            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                          ) : (
                            <AlertTriangle className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                          )}
                          <span>{flag.title}</span>
                        </div>
                        <span className={`px-1.5 py-0.5 rounded text-[10px] font-mono border shrink-0 ${badge}`}>
                          {flag.severity}
                        </span>
                      </div>
                      <p className="text-xs text-slate-400 leading-relaxed">{flag.detail}</p>
                    </div>
                  )
                })}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* SECTION 3: MONTE CARLO STRESS TEST & KELLY SIZING */}
      {risk && (
        <div className="bg-[#0B101B] border border-slate-800 rounded-xl p-5">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <div className="flex items-center gap-2">
              <Activity className="w-4 h-4 text-violet-400" />
              <h3 className="text-sm font-bold text-slate-100">
                Chief Risk Officer — {risk.monte_carlo.n_paths.toLocaleString()} Path Monte Carlo & Macro Stress Lab
              </h3>
            </div>
            <span className="text-[11px] font-mono text-violet-300">{risk.monte_carlo.model}</span>
          </div>

          {/* Risk Metrics Strip */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 mb-5">
            {[
              { label: 'PROB. OF PROFIT', val: `${risk.monte_carlo.prob_profit_pct}%`, tone: 'text-emerald-400' },
              { label: 'MEDIAN TARGET', val: `₹${risk.monte_carlo.percentiles_price.p50.toLocaleString('en-IN')}`, tone: 'text-violet-300' },
              { label: '95% VaR', val: `-${risk.monte_carlo.var_95_pct}%`, tone: 'text-amber-400' },
              { label: '95% CVaR (TAIL)', val: `-${risk.monte_carlo.cvar_95_pct}%`, tone: 'text-red-400' },
              { label: 'MEDIAN MAX DD', val: `${risk.monte_carlo.median_max_drawdown_pct}%`, tone: 'text-rose-300' },
              { label: 'PROB >20% DD', val: `${risk.monte_carlo.prob_drawdown_20_pct}%`, tone: 'text-slate-200' },
            ].map((m) => (
              <div key={m.label} className="p-3 rounded-lg bg-[#101726] border border-slate-800">
                <div className="text-[10px] font-mono text-slate-500">{m.label}</div>
                <div className={`text-base font-mono font-bold tabular-nums mt-0.5 ${m.tone}`}>{m.val}</div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mb-5">
            <div className="p-4 rounded-lg bg-[#101726] border border-slate-800">
              <div className="text-[11px] font-mono uppercase text-slate-400 mb-2">
                {risk.horizon_months}M Terminal Return Distribution (5,000 Paths)
              </div>
              <MonteCarloHistogram
                histogram={risk.monte_carlo.histogram}
                var95Pct={risk.monte_carlo.var_95_pct}
                medianReturnPct={risk.monte_carlo.percentiles_return_pct.p50}
              />
            </div>
            <div className="p-4 rounded-lg bg-[#101726] border border-slate-800">
              <div className="text-[11px] font-mono uppercase text-slate-400 mb-2">
                Price Trajectory Fan (P10 / P50 / P90 Cone)
              </div>
              <MonteCarloFanChart
                fan={risk.monte_carlo.fan_chart}
                targetPrice={risk.target_price}
                stopLoss={risk.stop_loss}
              />
            </div>
          </div>

          {/* India Macro Stress Scenarios Table */}
          <div className="overflow-x-auto">
            <div className="text-[11px] font-mono uppercase text-slate-400 mb-2">
              India Macro Tail-Shock Stress Scenarios (Dalal Street Risk Desk)
            </div>
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="bg-[#101726] text-slate-400 font-mono text-left">
                  <th className="p-2.5 border border-slate-800">Stress Scenario</th>
                  <th className="p-2.5 border border-slate-800 text-right">Est. Shock Impact</th>
                  <th className="p-2.5 border border-slate-800">Transmission Mechanism</th>
                </tr>
              </thead>
              <tbody>
                {risk.stress_tests.map((st, idx) => (
                  <tr key={idx} className="border-t border-slate-800/70">
                    <td className="p-2.5 border border-slate-800 font-medium text-slate-200">{st.scenario}</td>
                    <td
                      className={`p-2.5 border border-slate-800 text-right font-mono font-bold ${
                        st.shock_impact_pct >= 0 ? 'text-emerald-400' : 'text-red-400'
                      }`}
                    >
                      {st.shock_impact_pct >= 0 ? '+' : ''}
                      {st.shock_impact_pct}%
                    </td>
                    <td className="p-2.5 border border-slate-800 text-slate-400">{st.transmission}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
