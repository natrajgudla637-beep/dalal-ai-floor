import React from 'react'

export function PriceSparkChart({
  data,
  sma50,
}: {
  data: { date: string; close: number }[]
  sma50?: number
}) {
  if (!data || data.length < 2) {
    return <div className="h-32 flex items-center justify-center text-xs text-slate-500">No price history</div>
  }
  const width = 520
  const height = 140
  const pad = { top: 14, right: 16, bottom: 22, left: 48 }
  const prices = data.map((d) => d.close)
  const minP = Math.min(...prices, sma50 ?? Infinity) * 0.985
  const maxP = Math.max(...prices, sma50 ?? -Infinity) * 1.015
  const range = Math.max(1e-6, maxP - minP)

  const xScale = (i: number) => pad.left + (i / (data.length - 1)) * (width - pad.left - pad.right)
  const yScale = (v: number) => pad.top + (1 - (v - minP) / range) * (height - pad.top - pad.bottom)

  const linePoints = data.map((d, i) => `${xScale(i).toFixed(1)},${yScale(d.close).toFixed(1)}`).join(' ')
  const areaPoints = `${xScale(0)},${height - pad.bottom} ${linePoints} ${xScale(data.length - 1)},${height - pad.bottom}`
  const isUp = data[data.length - 1].close >= data[0].close
  const stroke = isUp ? '#10b981' : '#ef4444'

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-36">
      <defs>
        <linearGradient id="priceAreaGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={stroke} stopOpacity="0.28" />
          <stop offset="100%" stopColor={stroke} stopOpacity="0.01" />
        </linearGradient>
      </defs>
      {[0, 0.5, 1].map((t, idx) => {
        const val = minP + (1 - t) * range
        const y = pad.top + t * (height - pad.top - pad.bottom)
        return (
          <g key={idx}>
            <line x1={pad.left} y1={y} x2={width - pad.right} y2={y} stroke="#1e293b" strokeDasharray="3,3" />
            <text x={pad.left - 6} y={y + 3} textAnchor="end" className="fill-slate-500 text-[9px] font-mono">
              ₹{Math.round(val).toLocaleString('en-IN')}
            </text>
          </g>
        )
      })}
      {sma50 && sma50 >= minP && sma50 <= maxP && (
        <g>
          <line
            x1={pad.left}
            y1={yScale(sma50)}
            x2={width - pad.right}
            y2={yScale(sma50)}
            stroke="#f59e0b"
            strokeWidth="1"
            strokeDasharray="4,4"
          />
          <text x={pad.left + 4} y={yScale(sma50) - 4} textAnchor="start" className="fill-amber-400 text-[9px] font-mono">
            SMA50 ₹{sma50.toLocaleString('en-IN')}
          </text>
        </g>
      )}
      <polygon points={areaPoints} fill="url(#priceAreaGrad)" />
      <polyline points={linePoints} fill="none" stroke={stroke} strokeWidth="2" strokeLinejoin="round" />
      <text x={pad.left} y={height - 5} className="fill-slate-500 text-[9px] font-mono">
        {data[0].date}
      </text>
      <text x={width - pad.right} y={height - 5} textAnchor="end" className="fill-slate-400 text-[9px] font-mono">
        {data[data.length - 1].date}
      </text>
    </svg>
  )
}

export function MonteCarloHistogram({
  histogram,
  var95Pct,
  medianReturnPct,
}: {
  histogram: { bin_start: number; bin_end: number; mid_pct: number; count: number; prob_pct: number }[]
  var95Pct: number
  medianReturnPct: number
}) {
  if (!histogram || histogram.length === 0) return null
  const width = 520
  const height = 220
  const pad = { top: 32, right: 16, bottom: 28, left: 36 }
  const maxProb = Math.max(...histogram.map((b) => b.prob_pct), 1)
  const plotW = width - pad.left - pad.right
  const plotH = height - pad.top - pad.bottom
  const barW = plotW / histogram.length - 2

  const minX = histogram[0].bin_start
  const maxX = histogram[histogram.length - 1].bin_end
  const xForPct = (pct: number) => pad.left + ((pct - minX) / Math.max(1, maxX - minX)) * plotW

  const zeroX = xForPct(0)
  const varX = xForPct(-var95Pct)
  const medX = xForPct(medianReturnPct)

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-52">
      {histogram.map((b, idx) => {
        const h = (b.prob_pct / maxProb) * plotH
        const x = pad.left + idx * (plotW / histogram.length) + 1
        const y = pad.top + plotH - h
        const isTail = b.mid_pct <= -var95Pct
        const fill = isTail ? '#ef4444' : b.mid_pct < 0 ? '#f59e0b' : '#10b981'
        return (
          <g key={idx}>
            <rect x={x} y={y} width={Math.max(4, barW)} height={h} rx="2" fill={fill} fillOpacity={isTail ? 0.85 : 0.72} />
            <title>{`${b.bin_start}% to ${b.bin_end}%: ${b.prob_pct}% of paths (${b.count})`}</title>
          </g>
        )
      })}
      {/* 0% line */}
      <line x1={zeroX} y1={pad.top} x2={zeroX} y2={pad.top + plotH} stroke="#94a3b8" strokeDasharray="3,3" strokeWidth="1" />
      <text x={zeroX} y={pad.top + plotH + 14} textAnchor="middle" className="fill-slate-400 text-[9px] font-mono">
        0%
      </text>
      {/* VaR 95 line */}
      <line x1={varX} y1={pad.top} x2={varX} y2={pad.top + plotH} stroke="#ef4444" strokeWidth="1.5" />
      <text x={Math.max(pad.left + 32, varX)} y={pad.top - 16} textAnchor="middle" className="fill-red-400 text-[9px] font-mono font-semibold">
        95% VaR (-{var95Pct}%)
      </text>
      {/* Median line */}
      <line x1={medX} y1={pad.top} x2={medX} y2={pad.top + plotH} stroke="#a78bfa" strokeWidth="1.5" strokeDasharray="4,2" />
      <text x={Math.min(width - 42, Math.max(pad.left + 40, medX))} y={pad.top - 4} textAnchor="middle" className="fill-violet-300 text-[9px] font-mono font-semibold">
        Med {medianReturnPct >= 0 ? '+' : ''}{medianReturnPct}%
      </text>
      <text x={pad.left} y={pad.top + plotH + 14} className="fill-slate-500 text-[9px] font-mono">
        {minX}%
      </text>
      <text x={width - pad.right} y={pad.top + plotH + 14} textAnchor="end" className="fill-slate-500 text-[9px] font-mono">
        +{maxX}%
      </text>
    </svg>
  )
}

export function MonteCarloFanChart({
  fan,
  targetPrice,
  stopLoss,
}: {
  fan: { step: number; label: string; p10: number; p50: number; p90: number }[]
  targetPrice: number
  stopLoss: number
}) {
  if (!fan || fan.length < 2) return null
  const width = 520
  const height = 210
  const pad = { top: 18, right: 56, bottom: 26, left: 52 }
  const allVals = fan.flatMap((d) => [d.p10, d.p50, d.p90]).concat([targetPrice, stopLoss])
  const minV = Math.min(...allVals) * 0.96
  const maxV = Math.max(...allVals) * 1.04
  const range = Math.max(1e-6, maxV - minV)

  const xScale = (i: number) => pad.left + (i / (fan.length - 1)) * (width - pad.left - pad.right)
  const yScale = (v: number) => pad.top + (1 - (v - minV) / range) * (height - pad.top - pad.bottom)

  const upper = fan.map((d, i) => `${xScale(i).toFixed(1)},${yScale(d.p90).toFixed(1)}`).join(' ')
  const lower = [...fan].reverse().map((d, i) => `${xScale(fan.length - 1 - i).toFixed(1)},${yScale(d.p10).toFixed(1)}`).join(' ')
  const medLine = fan.map((d, i) => `${xScale(i).toFixed(1)},${yScale(d.p50).toFixed(1)}`).join(' ')
  const last = fan[fan.length - 1]

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-52">
      {[0, 0.5, 1].map((t, idx) => {
        const v = minV + (1 - t) * range
        const y = pad.top + t * (height - pad.top - pad.bottom)
        return (
          <g key={idx}>
            <line x1={pad.left} y1={y} x2={width - pad.right} y2={y} stroke="#1e293b" strokeDasharray="3,3" />
            <text x={pad.left - 6} y={y + 3} textAnchor="end" className="fill-slate-500 text-[9px] font-mono">
              ₹{Math.round(v).toLocaleString('en-IN')}
            </text>
          </g>
        )
      })}
      {/* P10-P90 Shaded Cone */}
      <polygon points={`${upper} ${lower}`} fill="#8b5cf6" fillOpacity="0.16" />
      <polyline points={upper} fill="none" stroke="#10b981" strokeWidth="1.2" strokeDasharray="3,3" />
      <polyline points={fan.map((d, i) => `${xScale(i).toFixed(1)},${yScale(d.p10).toFixed(1)}`).join(' ')} fill="none" stroke="#ef4444" strokeWidth="1.2" strokeDasharray="3,3" />
      <polyline points={medLine} fill="none" stroke="#a78bfa" strokeWidth="2.2" />

      {/* Target & Stop lines */}
      <line x1={pad.left} y1={yScale(targetPrice)} x2={width - pad.right} y2={yScale(targetPrice)} stroke="#10b981" strokeWidth="1" strokeDasharray="2,2" />
      <line x1={pad.left} y1={yScale(stopLoss)} x2={width - pad.right} y2={yScale(stopLoss)} stroke="#ef4444" strokeWidth="1" strokeDasharray="2,2" />

      {/* End labels */}
      <text x={width - pad.right + 4} y={yScale(last.p90) + 3} className="fill-emerald-400 text-[9px] font-mono">
        P90 ₹{Math.round(last.p90)}
      </text>
      <text x={width - pad.right + 4} y={yScale(last.p50) + 3} className="fill-violet-300 text-[9px] font-mono font-bold">
        P50 ₹{Math.round(last.p50)}
      </text>
      <text x={width - pad.right + 4} y={yScale(last.p10) + 3} className="fill-red-400 text-[9px] font-mono">
        P10 ₹{Math.round(last.p10)}
      </text>

      {fan.filter((_, i) => i === 0 || i === Math.floor(fan.length / 2) || i === fan.length - 1).map((d) => (
        <text key={d.step} x={xScale(d.step)} y={height - 6} textAnchor="middle" className="fill-slate-500 text-[9px] font-mono">
          {d.label}
        </text>
      ))}
    </svg>
  )
}

export function CfoPatChart({
  periods,
}: {
  periods: { period: string; cfo_cr: number; pat_cr: number; cfo_to_pat: number | null }[]
}) {
  if (!periods || periods.length === 0) {
    return <div className="h-40 flex items-center justify-center text-xs text-slate-500">Multi-year CFO/PAT unavailable for this issuer</div>
  }
  const width = 460
  const height = 175
  const pad = { top: 20, right: 16, bottom: 30, left: 72 }
  const fmtCr = (v: number) =>
    Math.abs(v) >= 100000 ? `₹${(v / 100000).toFixed(1)}L Cr` : `₹${Math.round(v).toLocaleString('en-IN')}Cr`
  const vals = periods.flatMap((p) => [p.cfo_cr, p.pat_cr, 0])
  const minV = Math.min(...vals)
  const maxV = Math.max(...vals)
  const range = Math.max(1, maxV - minV)
  const plotH = height - pad.top - pad.bottom
  const plotW = width - pad.left - pad.right
  const yScale = (v: number) => pad.top + ((maxV - v) / range) * plotH
  const zeroY = yScale(0)
  const groupW = plotW / periods.length
  const barW = Math.min(28, groupW * 0.28)

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-44">
      <line x1={pad.left} y1={zeroY} x2={width - pad.right} y2={zeroY} stroke="#334155" strokeWidth="1" />
      {periods.map((p, idx) => {
        const cx = pad.left + idx * groupW + groupW / 2
        const patY = Math.min(yScale(p.pat_cr), zeroY)
        const patH = Math.abs(yScale(p.pat_cr) - zeroY)
        const cfoY = Math.min(yScale(p.cfo_cr), zeroY)
        const cfoH = Math.abs(yScale(p.cfo_cr) - zeroY)
        return (
          <g key={p.period}>
            <rect x={cx - barW - 2} y={patY} width={barW} height={Math.max(2, patH)} rx="2" fill="#38bdf8" fillOpacity="0.85" />
            <rect x={cx + 2} y={cfoY} width={barW} height={Math.max(2, cfoH)} rx="2" fill={p.cfo_cr >= p.pat_cr ? '#10b981' : '#f59e0b'} fillOpacity="0.9" />
            <text x={cx} y={height - 12} textAnchor="middle" className="fill-slate-300 text-[10px] font-mono">
              {p.period}
            </text>
            <text x={cx} y={height - 2} textAnchor="middle" className="fill-slate-500 text-[8px] font-mono">
              {p.cfo_to_pat !== null ? `${p.cfo_to_pat}x` : 'N/A'}
            </text>
          </g>
        )
      })}
      <text x={pad.left - 6} y={pad.top + 4} textAnchor="end" className="fill-slate-500 text-[9px] font-mono">
        {fmtCr(maxV)}
      </text>
      <text x={pad.left - 6} y={zeroY + 3} textAnchor="end" className="fill-slate-500 text-[9px] font-mono">
        ₹0
      </text>
    </svg>
  )
}

const AGENT_COLORS: Record<string, string> = {
  fundamental: '#38bdf8',
  forensic: '#ef4444',
  macro: '#f59e0b',
  bull: '#10b981',
  bear: '#c084fc',
}

export function WeightEvolutionChart({
  history,
}: {
  history: { id: number; label: string; weights: Record<string, number>; created_at: string }[]
}) {
  if (!history || history.length < 2) {
    return <div className="h-44 flex items-center justify-center text-xs text-slate-500">Resolve predictions to plot weight evolution</div>
  }
  const width = 620
  const height = 210
  const pad = { top: 18, right: 20, bottom: 34, left: 42 }
  const agents = ['fundamental', 'forensic', 'macro', 'bull', 'bear']
  const minW = 0.05
  const maxW = 0.42
  const xScale = (i: number) => pad.left + (i / (history.length - 1)) * (width - pad.left - pad.right)
  const yScale = (v: number) => pad.top + (1 - (v - minW) / (maxW - minW)) * (height - pad.top - pad.bottom)

  return (
    <div>
      <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-52">
        {[0.1, 0.2, 0.3, 0.4].map((tick) => (
          <g key={tick}>
            <line x1={pad.left} y1={yScale(tick)} x2={width - pad.right} y2={yScale(tick)} stroke="#1e293b" strokeDasharray="3,3" />
            <text x={pad.left - 6} y={yScale(tick) + 3} textAnchor="end" className="fill-slate-500 text-[9px] font-mono">
              {Math.round(tick * 100)}%
            </text>
          </g>
        ))}
        {agents.map((aid) => {
          const pts = history.map((h, i) => `${xScale(i).toFixed(1)},${yScale(h.weights[aid] ?? 0.2).toFixed(1)}`).join(' ')
          return (
            <g key={aid}>
              <polyline points={pts} fill="none" stroke={AGENT_COLORS[aid]} strokeWidth="2.2" strokeLinejoin="round" />
              {history.map((h, i) => (
                <circle key={i} cx={xScale(i)} cy={yScale(h.weights[aid] ?? 0.2)} r="3" fill={AGENT_COLORS[aid]}>
                  <title>{`${aid.toUpperCase()} @ ${h.label}: ${Math.round((h.weights[aid] ?? 0) * 1000) / 10}%`}</title>
                </circle>
              ))}
            </g>
          )
        })}
        {history.map((h, i) => {
          if (history.length > 7 && i !== 0 && i !== history.length - 1 && i % 2 !== 0) return null
          return (
            <text key={h.id} x={xScale(i)} y={height - 10} textAnchor="middle" className="fill-slate-500 text-[8.5px] font-mono">
              {h.label.length > 14 ? h.label.slice(0, 14) + '…' : h.label}
            </text>
          )
        })}
      </svg>
      <div className="flex flex-wrap items-center gap-4 px-2 pt-1 text-[11px] font-mono text-slate-400">
        {agents.map((aid) => (
          <span key={aid} className="flex items-center gap-1.5">
            <span className="inline-block w-2.5 h-2.5 rounded-full" style={{ backgroundColor: AGENT_COLORS[aid] }} />
            <span className="uppercase">{aid}</span>
          </span>
        ))}
      </div>
    </div>
  )
}
