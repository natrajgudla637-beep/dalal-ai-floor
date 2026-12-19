import React, { useState } from 'react'
import { Brain, Trophy, RefreshCw, CheckCircle2, XCircle, RotateCcw, Sparkles } from 'lucide-react'
import { ScorecardState } from '../types'
import { WeightEvolutionChart } from './Charts'

export function ScorecardPanel({
  scorecard,
  onResolve,
  onReset,
  busyId,
}: {
  scorecard: ScorecardState | null
  onResolve: (predictionId: number, customPrice?: number) => Promise<void>
  onReset: () => Promise<void>
  busyId: number | null
}) {
  const [simPrices, setSimPrices] = useState<Record<number, string>>({})

  if (!scorecard) {
    return (
      <div className="bg-[#0B101B] border border-slate-800 rounded-xl p-10 text-center text-sm text-slate-400">
        Loading Self-Learning Scorecard...
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Top Explanation Banner */}
      <div className="bg-gradient-to-r from-violet-950/40 via-[#0B101B] to-emerald-950/25 border border-violet-500/30 rounded-xl p-5 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-start gap-3 max-w-2xl">
          <div className="w-9 h-9 rounded-lg bg-violet-500/20 border border-violet-500/40 flex items-center justify-center shrink-0">
            <Brain className="w-5 h-5 text-violet-300" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-slate-100">Self-Learning Multi-Agent Weight Loop (Multiplicative Weights + Brier Calibration)</h3>
            <p className="text-xs text-slate-400 mt-1 leading-relaxed">
              Every trading floor run logs each agent&apos;s directional stance and confidence. When a trade is resolved (against live NSE CMP or simulated outcome price), accurate high-conviction agents gain voting weight while wrong agents are penalized — automatically improving future Investment Committee verdicts.
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={onReset}
          className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-mono text-slate-300 flex items-center gap-1.5 transition"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          Reset Baseline
        </button>
      </div>

      {/* Leaderboard + Weight Evolution Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-5 bg-[#0B101B] border border-slate-800 rounded-xl p-5">
          <div className="flex items-center gap-2 mb-4">
            <Trophy className="w-4 h-4 text-amber-400" />
            <h4 className="text-xs font-mono uppercase tracking-wider text-slate-200 font-semibold">
              Live Agent Voting Weights
            </h4>
          </div>
          <div className="space-y-3">
            {scorecard.agents.map((ag, idx) => (
              <div key={ag.agent_id} className="p-3 rounded-lg bg-[#101726] border border-slate-800">
                <div className="flex items-center justify-between mb-1.5">
                  <div>
                    <div className="text-xs font-bold text-slate-100 flex items-center gap-1.5">
                      <span className="text-[10px] font-mono text-slate-500">#{idx + 1}</span>
                      <span>{ag.name}</span>
                    </div>
                    <div className="text-[10px] text-slate-500">{ag.role}</div>
                  </div>
                  <div className="text-right font-mono">
                    <div className="text-sm font-bold text-violet-300 tabular-nums">{ag.weight_pct}%</div>
                    <div className="text-[10px] text-slate-400">
                      Acc {ag.accuracy_pct}% ({ag.correct_calls}/{ag.total_calls})
                    </div>
                  </div>
                </div>
                <div className="h-1.5 rounded-full bg-slate-900 overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-violet-500 to-sky-400 rounded-full transition-all duration-500"
                    style={{ width: `${Math.min(100, ag.weight_pct * 2.4)}%` }}
                  />
                </div>
                <div className="flex justify-between text-[10px] font-mono text-slate-500 mt-1.5">
                  <span>Calibration: {ag.calibration_score}/100</span>
                  <span className={ag.streak > 0 ? 'text-emerald-400' : ag.streak < 0 ? 'text-red-400' : 'text-slate-400'}>
                    Streak: {ag.streak > 0 ? `+${ag.streak}W` : ag.streak < 0 ? `${Math.abs(ag.streak)}L` : '0'}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-7 bg-[#0B101B] border border-slate-800 rounded-xl p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-sky-400" />
                <h4 className="text-xs font-mono uppercase tracking-wider text-slate-200 font-semibold">
                  Agent Weight Evolution Over Resolved Trades
                </h4>
              </div>
              <span className="text-[11px] font-mono text-slate-400">
                {scorecard.summary.resolved_predictions} Resolved • {scorecard.summary.open_predictions} Open
              </span>
            </div>
            <WeightEvolutionChart history={scorecard.weight_history} />
          </div>
          <div className="mt-4 pt-3 border-t border-slate-800/80 text-[11px] text-slate-400 flex flex-wrap justify-between gap-2">
            <span>Weight floor: 8% • Weight ceiling: 40% (prevents single-agent capture)</span>
            <span className="font-mono text-emerald-400">
              Top Floor Voice: {scorecard.summary.top_agent} ({scorecard.summary.top_weight_pct}%)
            </span>
          </div>
        </div>
      </div>

      {/* Prediction Ledger */}
      <div className="bg-[#0B101B] border border-slate-800 rounded-xl p-5">
        <h4 className="text-xs font-mono uppercase tracking-wider text-slate-200 font-semibold mb-4">
          Investment Committee Prediction Ledger & Self-Learning Resolution
        </h4>
        <div className="overflow-x-auto">
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr className="bg-[#101726] text-slate-400 font-mono text-left">
                <th className="p-2.5 border border-slate-800">Ticker & Date</th>
                <th className="p-2.5 border border-slate-800">IC Verdict</th>
                <th className="p-2.5 border border-slate-800 text-right">Entry → Target</th>
                <th className="p-2.5 border border-slate-800">Agent Scorecard</th>
                <th className="p-2.5 border border-slate-800 text-right">Outcome / Learn Action</th>
              </tr>
            </thead>
            <tbody>
              {scorecard.predictions.map((p) => (
                <tr key={p.id} className="border-t border-slate-800/70 align-top">
                  <td className="p-2.5 border border-slate-800">
                    <div className="font-mono font-bold text-slate-100 flex items-center gap-1.5">
                      <span>{p.symbol}</span>
                      {p.is_seeded && (
                        <span className="px-1.5 py-0.5 text-[9px] rounded bg-slate-800 text-slate-400 font-normal">
                          BACKTEST
                        </span>
                      )}
                    </div>
                    <div className="text-[11px] text-slate-400 truncate max-w-[160px]">{p.company_name}</div>
                    <div className="text-[10px] font-mono text-slate-500 mt-0.5">{p.created_at}</div>
                  </td>
                  <td className="p-2.5 border border-slate-800">
                    <span
                      className={`inline-block px-2 py-0.5 rounded font-mono text-[11px] font-bold ${
                        p.verdict.includes('BUY')
                          ? 'bg-emerald-500/20 text-emerald-300'
                          : p.verdict.includes('SHORT') || p.verdict.includes('AVOID') || p.verdict.includes('REDUCE')
                            ? 'bg-red-500/20 text-red-300'
                            : 'bg-amber-500/20 text-amber-300'
                      }`}
                    >
                      {p.verdict}
                    </span>
                    <div className="text-[10px] font-mono text-slate-400 mt-1">
                      Score {p.composite_score > 0 ? `+${p.composite_score}` : p.composite_score} • Size {p.position_size_pct}%
                    </div>
                  </td>
                  <td className="p-2.5 border border-slate-800 text-right font-mono tabular-nums">
                    <div className="text-slate-200">₹{p.entry_price.toLocaleString('en-IN')}</div>
                    <div className="text-[10px] text-emerald-400">Tgt ₹{p.target_price.toLocaleString('en-IN')}</div>
                    <div className="text-[10px] text-red-400">SL ₹{p.stop_loss.toLocaleString('en-IN')}</div>
                  </td>
                  <td className="p-2.5 border border-slate-800">
                    <div className="flex flex-wrap gap-1.5">
                      {Object.entries(p.agent_calls).map(([aid, call]) => {
                        const out = p.agent_outcomes?.[aid]
                        return (
                          <div
                            key={aid}
                            className={`px-1.5 py-1 rounded border text-[10px] font-mono flex items-center gap-1 ${
                              out
                                ? out.correct
                                  ? 'bg-emerald-500/15 border-emerald-500/35 text-emerald-300'
                                  : 'bg-red-500/15 border-red-500/35 text-red-300'
                                : 'bg-slate-900 border-slate-800 text-slate-300'
                            }`}
                          >
                            {out ? (
                              out.correct ? (
                                <CheckCircle2 className="w-3 h-3 shrink-0" />
                              ) : (
                                <XCircle className="w-3 h-3 shrink-0" />
                              )
                            ) : null}
                            <span className="uppercase">{aid.slice(0, 4)}</span>
                            <span className="opacity-75">
                              {call.stance === 'BULLISH' ? '▲' : call.stance === 'BEARISH' ? '▼' : '•'}
                            </span>
                            {out && (
                              <span className="text-[9px] opacity-90">
                                ({out.weight_delta_pct >= 0 ? '+' : ''}
                                {out.weight_delta_pct}%)
                              </span>
                            )}
                          </div>
                        )
                      })}
                    </div>
                  </td>
                  <td className="p-2.5 border border-slate-800 text-right">
                    {p.status === 'RESOLVED' ? (
                      <div className="font-mono">
                        <div className="text-slate-200">Exit ₹{p.outcome_price?.toLocaleString('en-IN')}</div>
                        <div
                          className={`text-sm font-bold ${
                            (p.realized_return_pct ?? 0) >= 0 ? 'text-emerald-400' : 'text-red-400'
                          }`}
                        >
                          {(p.realized_return_pct ?? 0) >= 0 ? '+' : ''}
                          {p.realized_return_pct}%
                        </div>
                        <div className="text-[10px] text-slate-500">Weights Updated</div>
                      </div>
                    ) : (
                      <div className="flex flex-col items-end gap-1.5">
                        <button
                          type="button"
                          disabled={busyId === p.id}
                          onClick={() => onResolve(p.id)}
                          className="px-2.5 py-1 rounded bg-sky-600/80 hover:bg-sky-500 text-white text-[11px] font-mono flex items-center gap-1 transition disabled:opacity-50"
                        >
                          <RefreshCw className={`w-3 h-3 ${busyId === p.id ? 'animate-spin' : ''}`} />
                          Mark Live NSE
                        </button>
                        <div className="flex items-center gap-1">
                          <input
                            type="number"
                            step="any"
                            placeholder={`Sim ₹ (e.g. ${Math.round(p.entry_price * 1.12)})`}
                            value={simPrices[p.id] ?? ''}
                            onChange={(e) => setSimPrices((prev) => ({ ...prev, [p.id]: e.target.value }))}
                            className="w-28 px-2 py-1 rounded bg-[#101726] border border-slate-700 text-[11px] font-mono text-slate-200 focus:outline-none focus:border-violet-400"
                          />
                          <button
                            type="button"
                            disabled={busyId === p.id || !simPrices[p.id]}
                            onClick={() => {
                              const val = parseFloat(simPrices[p.id])
                              if (!isNaN(val) && val > 0) onResolve(p.id, val)
                            }}
                            className="px-2 py-1 rounded bg-violet-600 hover:bg-violet-500 text-white text-[11px] font-mono disabled:opacity-40 transition"
                          >
                            Learn
                          </button>
                        </div>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
