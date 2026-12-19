import React, { useEffect, useRef, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  Brain,
  Calculator,
  CheckCircle2,
  Cpu,
  ExternalLink,
  FileText,
  Flame,
  Globe2,
  KeyRound,
  Layers,
  Loader2,
  Play,
  Scale,
  Search,
  ShieldAlert,
  TrendingUp,
  Upload,
  X,
} from 'lucide-react'
import {
  AgentMemo,
  Citation,
  DebateRound1,
  DebateRound2,
  DebateRound3,
  ForensicQuant,
  FundamentalQuant,
  MacroQuant,
  MacroSnapshot,
  RiskMemo,
  RiskResult,
  ScorecardState,
  StockMarketData,
  UniverseItem,
} from './types'
import { PriceSparkChart } from './components/Charts'
import { DebateArena } from './components/DebateArena'
import { QuantLab } from './components/QuantLab'
import { ScorecardPanel } from './components/ScorecardPanel'

type TabId = 'floor' | 'debate' | 'quant' | 'learning'

const PIPELINE_STAGES = [
  { id: 'ingest', label: 'NSE & Filings' },
  { id: 'fundamental', label: 'Fundamental DCF' },
  { id: 'forensic', label: 'Forensic Audit' },
  { id: 'macro', label: 'Macro & Alt-Data' },
  { id: 'debate', label: 'Bull vs Bear' },
  { id: 'risk', label: 'Monte Carlo & IC' },
]

function verdictClasses(verdict: string) {
  if (verdict.includes('STRONG BUY')) return 'bg-emerald-500/20 text-emerald-300 border-emerald-500/50'
  if (verdict.includes('BUY')) return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40'
  if (verdict.includes('SHORT') || verdict.includes('AVOID') || verdict.includes('REDUCE')) {
    return 'bg-red-500/20 text-red-300 border-red-500/50'
  }
  return 'bg-amber-500/20 text-amber-300 border-amber-500/40'
}

function stanceClasses(stance: string) {
  if (stance === 'BULLISH') return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35'
  if (stance === 'BEARISH') return 'bg-red-500/15 text-red-300 border-red-500/35'
  return 'bg-amber-500/15 text-amber-300 border-amber-500/35'
}

export default function App() {
  const [universe, setUniverse] = useState<UniverseItem[]>([])
  const [macro, setMacro] = useState<MacroSnapshot | null>(null)
  const [scorecard, setScorecard] = useState<ScorecardState | null>(null)

  // Form / Run controls
  const [ticker, setTicker] = useState('RELIANCE.NS')
  const [horizonMonths, setHorizonMonths] = useState<number>(12)
  const [capitalLakhs, setCapitalLakhs] = useState<number>(50)
  const [uploadedNotes, setUploadedNotes] = useState('')
  const [uploadedFileName, setUploadedFileName] = useState('')
  const [llmProvider, setLlmProvider] = useState<'auto' | 'quant' | 'gemini' | 'openai'>('auto')
  const [apiKey, setApiKey] = useState('')
  const [showSettings, setShowSettings] = useState(false)
  const [runtimeBadge, setRuntimeBadge] = useState<{ mode: string; provider: string; model: string }>({
    mode: 'quant',
    provider: 'quant',
    model: 'Pure Python Quant Floor (Zero-AI)',
  })

  // Live run state
  const [activeTab, setActiveTab] = useState<TabId>('floor')
  const [isRunning, setIsRunning] = useState(false)
  const [currentStage, setCurrentStage] = useState<string>('')
  const [completedStages, setCompletedStages] = useState<string[]>([])
  const [statusLog, setStatusLog] = useState<string>('Ready on Dalal Street. Select an NSE ticker and launch the Adversarial AI Floor.')
  const [errorMsg, setErrorMsg] = useState<string | null>(null)

  // Analysis outputs
  const [stockData, setStockData] = useState<StockMarketData | null>(null)
  const [fundamentalMemo, setFundamentalMemo] = useState<AgentMemo | null>(null)
  const [fundamentalQuant, setFundamentalQuant] = useState<FundamentalQuant | null>(null)
  const [forensicMemo, setForensicMemo] = useState<AgentMemo | null>(null)
  const [forensicQuant, setForensicQuant] = useState<ForensicQuant | null>(null)
  const [macroMemo, setMacroMemo] = useState<AgentMemo | null>(null)
  const [macroQuant, setMacroQuant] = useState<MacroQuant | null>(null)
  const [debateR1, setDebateR1] = useState<DebateRound1 | null>(null)
  const [debateR2, setDebateR2] = useState<DebateRound2 | null>(null)
  const [debateR3, setDebateR3] = useState<DebateRound3 | null>(null)
  const [riskMemo, setRiskMemo] = useState<RiskMemo | null>(null)
  const [riskResult, setRiskResult] = useState<RiskResult | null>(null)
  const [allCitations, setAllCitations] = useState<Citation[]>([])
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(null)
  const [busyPredId, setBusyPredId] = useState<number | null>(null)

  const fileInputRef = useRef<HTMLInputElement | null>(null)

  const fetchInitialData = async () => {
    try {
      const [uRes, mRes, sRes] = await Promise.all([
        fetch('/api/universe'),
        fetch('/api/macro'),
        fetch('/api/scorecard'),
      ])
      if (uRes.ok) {
        const uJson = await uRes.json()
        setUniverse(uJson.universe || [])
        if (uJson.runtime) setRuntimeBadge(uJson.runtime)
      }
      if (mRes.ok) setMacro(await mRes.json())
      if (sRes.ok) setScorecard(await sRes.json())
    } catch {
      // Backend might still be warming up
    }
  }

  useEffect(() => {
    fetchInitialData()
  }, [])

  const refreshScorecard = async () => {
    try {
      const res = await fetch('/api/scorecard')
      if (res.ok) setScorecard(await res.json())
    } catch {
      // ignore
    }
  }

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    const fd = new FormData()
    fd.append('file', file)
    try {
      setStatusLog(`Extracting text from ${file.name}...`)
      const res = await fetch('/api/parse-report', { method: 'POST', body: fd })
      if (!res.ok) throw new Error('Could not parse file')
      const data = await res.json()
      setUploadedNotes(data.text || '')
      setUploadedFileName(`${data.filename} (${data.chars_extracted.toLocaleString()} chars)`)
      setStatusLog(`Loaded ${data.filename} into Fundamental & Forensic footnote context.`)
    } catch (err: any) {
      setErrorMsg(err?.message || 'Report upload failed')
    }
  }

  const runAdversarialFloor = async (overrideTicker?: string) => {
    const targetTicker = (overrideTicker ?? ticker).trim()
    if (!targetTicker || isRunning) return
    if (overrideTicker) setTicker(overrideTicker)

    setIsRunning(true)
    setErrorMsg(null)
    setActiveTab('floor')
    setCurrentStage('ingest')
    setCompletedStages([])
    setStockData(null)
    setFundamentalMemo(null)
    setFundamentalQuant(null)
    setForensicMemo(null)
    setForensicQuant(null)
    setMacroMemo(null)
    setMacroQuant(null)
    setDebateR1(null)
    setDebateR2(null)
    setDebateR3(null)
    setRiskMemo(null)
    setRiskResult(null)
    setAllCitations([])

    try {
      const response = await fetch('/api/analyze/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ticker: targetTicker,
          horizon_months: horizonMonths,
          capital_lakhs: capitalLakhs,
          uploaded_notes: uploadedNotes,
          llm_provider: llmProvider,
          api_key: apiKey,
        }),
      })

      if (!response.ok || !response.body) {
        throw new Error(`Server returned HTTP ${response.status}`)
      }

      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const chunks = buffer.split('\n\n')
        buffer = chunks.pop() || ''

        for (const chunk of chunks) {
          const line = chunk.trim()
          if (!line.startsWith('data:')) continue
          const jsonStr = line.slice(5).trim()
          if (!jsonStr) continue
          const evt = JSON.parse(jsonStr)

          if (evt.event === 'status') {
            setCurrentStage(evt.stage || '')
            setStatusLog(evt.message || '')
            if (evt.runtime) setRuntimeBadge(evt.runtime)
          } else if (evt.event === 'market_data') {
            setStockData(evt.stock)
            if (evt.macro) setMacro(evt.macro)
            setCompletedStages((prev) => Array.from(new Set([...prev, 'ingest'])))
          } else if (evt.event === 'agent_fundamental') {
            setFundamentalMemo(evt.memo)
            setFundamentalQuant(evt.quant)
            setCompletedStages((prev) => Array.from(new Set([...prev, 'fundamental'])))
          } else if (evt.event === 'agent_forensic') {
            setForensicMemo(evt.memo)
            setForensicQuant(evt.quant)
            setCompletedStages((prev) => Array.from(new Set([...prev, 'forensic'])))
          } else if (evt.event === 'agent_macro') {
            setMacroMemo(evt.memo)
            setMacroQuant(evt.quant)
            setCompletedStages((prev) => Array.from(new Set([...prev, 'macro'])))
          } else if (evt.event === 'debate_round_1') {
            setDebateR1(evt.round)
          } else if (evt.event === 'debate_round_2') {
            setDebateR2(evt.round)
          } else if (evt.event === 'debate_round_3') {
            setDebateR3(evt.round)
            setCompletedStages((prev) => Array.from(new Set([...prev, 'debate'])))
          } else if (evt.event === 'agent_risk') {
            setRiskMemo(evt.memo)
            setRiskResult(evt.risk)
            setAllCitations(evt.citations || [])
            setCompletedStages((prev) => Array.from(new Set([...prev, 'risk'])))
          } else if (evt.event === 'complete') {
            setCurrentStage('done')
            setStatusLog(`Investment Committee locked Verdict: ${evt.verdict} for ${evt.symbol} (Logged as Prediction #${evt.prediction_id}).`)
            if (evt.runtime) setRuntimeBadge(evt.runtime)
            refreshScorecard()
          } else if (evt.event === 'error') {
            setErrorMsg(evt.message || 'Analysis failed')
            setStatusLog('Analysis halted due to data error.')
          }
        }
      }
    } catch (err: any) {
      setErrorMsg(err?.message || 'Connection to Dalal AI Floor backend failed')
    } finally {
      setIsRunning(false)
    }
  }

  const handleResolvePrediction = async (predId: number, customPrice?: number) => {
    setBusyPredId(predId)
    try {
      const res = await fetch(`/api/scorecard/resolve/${predId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ outcome_price: customPrice ?? null }),
      })
      if (!res.ok) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.detail || 'Could not resolve prediction')
      }
      const data = await res.json()
      setScorecard(data.scorecard)
    } catch (err: any) {
      setErrorMsg(err?.message || 'Resolution failed')
    } finally {
      setBusyPredId(null)
    }
  }

  const handleResetScorecard = async () => {
    try {
      const res = await fetch('/api/scorecard/reset', { method: 'POST' })
      if (res.ok) setScorecard(await res.json())
    } catch {
      // ignore
    }
  }

  const renderDossierCard = (
    memo: AgentMemo | null,
    title: string,
    accent: 'sky' | 'red' | 'amber',
    icon: React.ReactNode,
    weightPct?: number,
  ) => {
    const borderClass =
      accent === 'sky'
        ? 'border-sky-500/30'
        : accent === 'red'
          ? 'border-red-500/30'
          : 'border-amber-500/30'
    const headerText =
      accent === 'sky' ? 'text-sky-300' : accent === 'red' ? 'text-red-300' : 'text-amber-300'

    if (!memo) {
      return (
        <div className="bg-[#0B101B] border border-slate-800/80 rounded-xl p-5 flex flex-col justify-between min-h-[240px]">
          <div className="flex items-center gap-2 text-slate-500 text-xs font-mono">
            {icon}
            <span className="uppercase">{title}</span>
          </div>
          <div className="text-xs text-slate-600 text-center my-auto">
            {isRunning ? 'Agent crunching live data...' : 'Awaiting launch'}
          </div>
        </div>
      )
    }

    return (
      <div className={`bg-[#0B101B] border ${borderClass} rounded-xl p-5 flex flex-col justify-between`}>
        <div>
          <div className="flex items-start justify-between gap-2 mb-3">
            <div className="flex items-center gap-2">
              {icon}
              <div>
                <h3 className={`text-xs font-mono uppercase tracking-wider font-bold ${headerText}`}>{title}</h3>
                {weightPct !== undefined && (
                  <div className="text-[10px] font-mono text-slate-500">Learned IC Weight: {weightPct}%</div>
                )}
              </div>
            </div>
            <div className="text-right">
              <span className={`px-2 py-0.5 rounded border text-[10px] font-mono font-bold ${stanceClasses(memo.stance)}`}>
                {memo.stance} ({memo.score > 0 ? `+${memo.score}` : memo.score})
              </span>
              <div className="text-[10px] font-mono text-slate-500 mt-1">Conf {Math.round(memo.confidence * 100)}%</div>
            </div>
          </div>

          <div className="text-xs font-semibold text-slate-100 mb-2 leading-snug">{memo.headline}</div>
          <p className="text-xs text-slate-400 leading-relaxed mb-3">{memo.summary}</p>

          <ul className="space-y-1.5">
            {memo.key_points.map((pt, i) => (
              <li key={i} className="text-[11.5px] text-slate-300 leading-snug flex items-start gap-1.5">
                <span className="text-slate-600 mt-0.5">▸</span>
                <span>{pt}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="mt-4 pt-2.5 border-t border-slate-800/80 flex flex-wrap gap-1.5">
          {memo.citations.map((c) => (
            <button
              key={c.id}
              type="button"
              onClick={() => setSelectedCitation(c)}
              className="px-1.5 py-0.5 rounded bg-[#101726] hover:bg-slate-800 border border-slate-700 text-[10px] font-mono text-slate-300 transition"
              title={c.label}
            >
              [{c.id}]
            </button>
          ))}
        </div>
      </div>
    )
  }

  const weightMap = new Map(scorecard?.agents.map((a) => [a.agent_id, a.weight_pct]) || [])

  return (
    <div className="min-h-screen bg-[#060910] text-slate-100 flex flex-col">
      {/* TOP DALAL STREET LIVE MACRO TICKER TAPE */}
      <header className="sticky top-0 z-30 bg-[#080C15]/95 backdrop-blur border-b border-slate-800/90">
        <div className="max-w-[1600px] mx-auto px-4 py-2.5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-500/25 to-violet-500/25 border border-emerald-500/40 flex items-center justify-center">
              <Layers className="w-4 h-4 text-emerald-400" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-extrabold tracking-tight text-white">DALAL AI FLOOR</span>
                <span className="px-1.5 py-0.5 rounded bg-emerald-500/15 border border-emerald-500/35 text-[10px] font-mono text-emerald-300">
                  NSE / BSE AUTONOMOUS HEDGE FUND
                </span>
              </div>
              <div className="text-[10px] font-mono text-slate-500">
                6-Agent Adversarial Investment Committee • Self-Learning Weights
              </div>
            </div>
          </div>

          {/* Live India Macro Strip */}
          {macro && (
            <div className="hidden xl:flex items-center gap-2 text-[11px] font-mono">
              {([
                ['nifty50', 'NIFTY 50'],
                ['banknifty', 'BANKNIFTY'],
                ['india_vix', 'INDIA VIX'],
                ['usd_inr', 'USD/INR'],
                ['brent_crude', 'BRENT'],
              ] as const).map(([key, shortLabel]) => {
                const q = macro.quotes[key]
                if (!q) return null
                const isUp = q.change_1d_pct >= 0
                return (
                  <div key={key} className="flex items-center gap-1.5 px-2 py-1 rounded bg-[#0E1525] border border-slate-800/90 whitespace-nowrap">
                    <span className="text-slate-400">{shortLabel}</span>
                    <span className="text-slate-100 font-semibold tabular-nums">
                      {key === 'usd_inr' ? `₹${q.price}` : key === 'brent_crude' ? `$${q.price}` : q.price.toLocaleString('en-IN')}
                    </span>
                    <span className={isUp ? 'text-emerald-400' : 'text-red-400'}>
                      {isUp ? '+' : ''}
                      {q.change_1d_pct}%
                    </span>
                  </div>
                )
              })}
              <div className="px-2 py-1 rounded bg-amber-500/10 border border-amber-500/30 text-amber-300 whitespace-nowrap">
                RBI {macro.rbi_repo_rate_pct}%
              </div>
            </div>
          )}

          {/* Engine Mode Button */}
          <button
            type="button"
            onClick={() => setShowSettings(true)}
            className={`px-3 py-1.5 rounded-lg bg-[#0E1525] hover:bg-slate-800 border text-xs font-mono flex items-center gap-2 transition shrink-0 ${
              runtimeBadge.mode === 'llm' ? 'border-sky-500/45' : 'border-emerald-500/35'
            }`}
          >
            <Cpu className={`w-3.5 h-3.5 ${runtimeBadge.mode === 'llm' ? 'text-sky-400' : 'text-emerald-400'}`} />
            <span className={`${runtimeBadge.mode === 'llm' ? 'text-sky-300' : 'text-emerald-300'} max-w-[210px] truncate`}>
              {runtimeBadge.mode === 'llm' ? `LIVE AI • ${runtimeBadge.model}` : 'ZERO-AI PYTHON QUANT'}
            </span>
            <KeyRound className="w-3 h-3 text-slate-400" />
          </button>
        </div>
      </header>

      {/* MAIN WORKSPACE */}
      <div className="max-w-[1600px] w-full mx-auto px-4 py-5 grid grid-cols-1 lg:grid-cols-12 gap-5 flex-1">
        {/* LEFT COMMAND RAIL */}
        <aside className="lg:col-span-3 space-y-4">
          <div className="bg-[#0B101B] border border-slate-800 rounded-xl p-4 space-y-4">
            <div>
              <label className="text-[11px] font-mono uppercase tracking-wider text-slate-400 block mb-1.5">
                NSE / BSE Ticker Symbol
              </label>
              <div className="relative">
                <Search className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
                <input
                  type="text"
                  value={ticker}
                  onChange={(e) => setTicker(e.target.value.toUpperCase())}
                  onKeyDown={(e) => e.key === 'Enter' && runAdversarialFloor()}
                  placeholder="e.g. RELIANCE.NS, TCS, TRENT"
                  className="w-full pl-9 pr-3 py-2 rounded-lg bg-[#101726] border border-slate-700 text-sm font-mono text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
                />
              </div>
            </div>

            {/* Horizon & Capital */}
            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="text-[10px] font-mono uppercase text-slate-400 block mb-1">Horizon</label>
                <div className="grid grid-cols-3 gap-1">
                  {[3, 6, 12].map((m) => (
                    <button
                      key={m}
                      type="button"
                      onClick={() => setHorizonMonths(m)}
                      className={`py-1.5 rounded text-xs font-mono border transition ${
                        horizonMonths === m
                          ? 'bg-emerald-500/20 border-emerald-500/50 text-emerald-300 font-bold'
                          : 'bg-[#101726] border-slate-800 text-slate-400 hover:border-slate-700'
                      }`}
                    >
                      {m}M
                    </button>
                  ))}
                </div>
              </div>
              <div>
                <label className="text-[10px] font-mono uppercase text-slate-400 block mb-1">Book (₹ Lakhs)</label>
                <input
                  type="number"
                  min={1}
                  value={capitalLakhs}
                  onChange={(e) => setCapitalLakhs(Math.max(1, Number(e.target.value) || 50))}
                  className="w-full px-2.5 py-1.5 rounded bg-[#101726] border border-slate-800 text-xs font-mono text-slate-100 focus:outline-none focus:border-emerald-500"
                />
              </div>
            </div>

            {/* Annual Report / Footnote Upload */}
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="text-[10px] font-mono uppercase text-slate-400">
                  Annual Report / Concall Footnotes
                </label>
                {uploadedNotes && (
                  <button
                    type="button"
                    onClick={() => {
                      setUploadedNotes('')
                      setUploadedFileName('')
                    }}
                    className="text-[10px] text-red-400 hover:underline"
                  >
                    Clear
                  </button>
                )}
              </div>
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.txt,.md"
                onChange={handleFileUpload}
                className="hidden"
              />
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="w-full py-2 px-3 rounded-lg bg-[#101726] hover:bg-slate-800/80 border border-dashed border-slate-700 text-xs text-slate-300 flex items-center justify-center gap-2 transition"
              >
                <Upload className="w-3.5 h-3.5 text-sky-400" />
                <span className="truncate">{uploadedFileName || 'Upload PDF / TXT Footnotes (Optional)'}</span>
              </button>
              <textarea
                rows={2}
                value={uploadedNotes}
                onChange={(e) => setUploadedNotes(e.target.value)}
                placeholder="Or paste RPT / auditor CARO / capex notes here..."
                className="mt-2 w-full px-2.5 py-1.5 rounded-lg bg-[#101726] border border-slate-800 text-[11px] text-slate-300 placeholder-slate-600 focus:outline-none focus:border-sky-500"
              />
            </div>

            {/* Launch CTA */}
            <button
              type="button"
              disabled={isRunning}
              onClick={() => runAdversarialFloor()}
              className="w-full py-3 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-500 hover:from-emerald-500 hover:to-teal-400 disabled:opacity-50 text-slate-950 font-extrabold text-sm flex items-center justify-center gap-2 shadow-lg shadow-emerald-950/50 transition"
            >
              {isRunning ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  <span>AGENTS DEBATING...</span>
                </>
              ) : (
                <>
                  <Play className="w-4 h-4 fill-current" />
                  <span>LAUNCH ADVERSARIAL FLOOR</span>
                </>
              )}
            </button>
          </div>

          {/* Dalal Street Quick-Pick Universe */}
          <div className="bg-[#0B101B] border border-slate-800 rounded-xl p-4">
            <div className="text-[11px] font-mono uppercase tracking-wider text-slate-400 mb-2.5">
              Dalal Street Watchlist (1-Click Launch)
            </div>
            <div className="grid grid-cols-2 gap-1.5 max-h-[300px] overflow-y-auto pr-1">
              {(universe.length > 0
                ? universe
                : [
                    { symbol: 'RELIANCE.NS', short: 'RELIANCE', name: 'Reliance Industries', sector: 'Conglomerate' },
                    { symbol: 'TCS.NS', short: 'TCS', name: 'TCS', sector: 'IT' },
                    { symbol: 'HDFCBANK.NS', short: 'HDFCBANK', name: 'HDFC Bank', sector: 'Banking' },
                    { symbol: 'TATAMOTORS.NS', short: 'TATAMOTORS', name: 'Tata Motors', sector: 'Auto' },
                    { symbol: 'TRENT.NS', short: 'TRENT', name: 'Trent', sector: 'Retail' },
                    { symbol: 'ADANIENT.NS', short: 'ADANIENT', name: 'Adani Ent', sector: 'Infra' },
                    { symbol: 'ETERNAL.NS', short: 'ETERNAL', name: 'Eternal (Zomato)', sector: 'Tech' },
                    { symbol: 'PAYTM.NS', short: 'PAYTM', name: 'Paytm', sector: 'Fintech' },
                  ]
              ).map((u) => {
                const active = ticker.toUpperCase() === u.symbol
                return (
                  <button
                    key={u.symbol}
                    type="button"
                    disabled={isRunning}
                    onClick={() => runAdversarialFloor(u.symbol)}
                    className={`p-2 rounded-lg border text-left transition ${
                      active
                        ? 'bg-emerald-500/15 border-emerald-500/45 text-emerald-200'
                        : 'bg-[#101726] border-slate-800/90 hover:border-slate-700 text-slate-300'
                    }`}
                  >
                    <div className="text-xs font-mono font-bold truncate">{u.short}</div>
                    <div className="text-[10px] text-slate-500 truncate">{u.sector}</div>
                  </button>
                )
              })}
            </div>
          </div>

          {/* Mini Self-Learning Weights Card */}
          {scorecard && (
            <div className="bg-[#0B101B] border border-slate-800 rounded-xl p-4">
              <div className="flex items-center justify-between mb-2.5">
                <span className="text-[11px] font-mono uppercase text-violet-300 font-semibold flex items-center gap-1.5">
                  <Brain className="w-3.5 h-3.5" />
                  Active Floor Weights
                </span>
                <button
                  type="button"
                  onClick={() => setActiveTab('learning')}
                  className="text-[10px] font-mono text-sky-400 hover:underline"
                >
                  Scorecard →
                </button>
              </div>
              <div className="space-y-2">
                {scorecard.agents.map((ag) => (
                  <div key={ag.agent_id} className="text-[11px] font-mono">
                    <div className="flex justify-between text-slate-300 mb-0.5">
                      <span className="truncate">{ag.name.split(' ')[0]}</span>
                      <span className="text-violet-300 font-bold">{ag.weight_pct}%</span>
                    </div>
                    <div className="h-1 bg-slate-900 rounded-full overflow-hidden">
                      <div className="h-full bg-violet-500" style={{ width: `${Math.min(100, ag.weight_pct * 2.5)}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </aside>

        {/* RIGHT MAIN TRADING FLOOR */}
        <main className="lg:col-span-9 space-y-4 min-w-0">
          {/* Live Pipeline Stepper & Status Feed */}
          <div className="bg-[#0B101B] border border-slate-800 rounded-xl p-4">
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-2 mb-3">
              {PIPELINE_STAGES.map((st, idx) => {
                const isDone = completedStages.includes(st.id)
                const isCurr = currentStage === st.id && isRunning
                return (
                  <div
                    key={st.id}
                    className={`px-2.5 py-2 rounded-lg border text-[11px] font-mono flex items-center gap-1.5 transition ${
                      isDone
                        ? 'bg-emerald-500/12 border-emerald-500/35 text-emerald-300'
                        : isCurr
                          ? 'bg-sky-500/15 border-sky-400/50 text-sky-200 animate-pulse'
                          : 'bg-[#101726] border-slate-800 text-slate-500'
                    }`}
                  >
                    {isDone ? (
                      <CheckCircle2 className="w-3.5 h-3.5 shrink-0 text-emerald-400" />
                    ) : isCurr ? (
                      <Loader2 className="w-3.5 h-3.5 shrink-0 animate-spin text-sky-400" />
                    ) : (
                      <span className="text-[10px] opacity-60">0{idx + 1}</span>
                    )}
                    <span className="truncate">{st.label}</span>
                  </div>
                )
              })}
            </div>
            <div className="flex items-center justify-between gap-2 text-xs font-mono text-slate-300 bg-[#101726] px-3 py-2 rounded-lg border border-slate-800/80">
              <div className="flex items-center gap-2 min-w-0">
                <span className={`w-2 h-2 rounded-full shrink-0 ${isRunning ? 'bg-emerald-400 animate-ping' : 'bg-emerald-500'}`} />
                <span className="truncate">{statusLog}</span>
              </div>
              {stockData && <span className="text-[10px] text-slate-500 shrink-0">{stockData.fetched_at}</span>}
            </div>
            {errorMsg && (
              <div className="mt-2.5 px-3 py-2 rounded-lg bg-red-950/50 border border-red-500/40 text-xs text-red-200 flex items-center justify-between">
                <span className="flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-red-400 shrink-0" />
                  {errorMsg}
                </span>
                <button type="button" onClick={() => setErrorMsg(null)}>
                  <X className="w-3.5 h-3.5" />
                </button>
              </div>
            )}
          </div>

          {/* Navigation Tabs */}
          <div className="flex flex-wrap items-center gap-2 border-b border-slate-800 pb-2">
            {[
              { id: 'floor' as TabId, label: 'Trading Floor & Verdict', icon: <TrendingUp className="w-3.5 h-3.5" /> },
              { id: 'debate' as TabId, label: 'Bull vs. Bear Arena', icon: <Scale className="w-3.5 h-3.5" /> },
              { id: 'quant' as TabId, label: 'Quant, Forensic & Monte Carlo Lab', icon: <Calculator className="w-3.5 h-3.5" /> },
              { id: 'learning' as TabId, label: 'Self-Learning Loop & Scorecard', icon: <Brain className="w-3.5 h-3.5" /> },
            ].map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => setActiveTab(t.id)}
                className={`px-3.5 py-2 rounded-lg text-xs font-semibold flex items-center gap-2 transition ${
                  activeTab === t.id
                    ? 'bg-slate-800 text-white border border-slate-700'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-[#0B101B]'
                }`}
              >
                {t.icon}
                <span>{t.label}</span>
              </button>
            ))}
          </div>

          {/* TAB 1: TRADING FLOOR & VERDICT */}
          {activeTab === 'floor' && (
            <div className="space-y-5">
              {/* Stock Header + IC Verdict Hero */}
              {stockData ? (
                <div className="bg-[#0B101B] border border-slate-800 rounded-xl p-5">
                  <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-center">
                    <div className="xl:col-span-5 space-y-2">
                      <div className="flex items-center gap-2">
                        <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono text-[11px] font-bold">
                          {stockData.symbol}
                        </span>
                        <span className="text-[11px] font-mono text-slate-400">{stockData.sector}</span>
                      </div>
                      <h1 className="text-xl font-extrabold text-white tracking-tight">{stockData.company_name}</h1>
                      <div className="flex items-baseline gap-3">
                        <span className="text-3xl font-mono font-extrabold text-white tabular-nums">
                          ₹{stockData.quote.price.toLocaleString('en-IN')}
                        </span>
                        <span
                          className={`text-sm font-mono font-bold ${
                            stockData.quote.change_1d_pct >= 0 ? 'text-emerald-400' : 'text-red-400'
                          }`}
                        >
                          {stockData.quote.change_1d_pct >= 0 ? '+' : ''}
                          {stockData.quote.change_1d_pct}% (1D)
                        </span>
                      </div>
                      <div className="flex flex-wrap gap-3 text-[11px] font-mono text-slate-400 pt-1">
                        <span>
                          MCap: <strong className="text-slate-200">₹{stockData.quote.market_cap_cr?.toLocaleString('en-IN') ?? 'N/A'} Cr</strong>
                        </span>
                        <span>
                          52W: <strong className="text-slate-200">₹{stockData.quote.low_52w} – ₹{stockData.quote.high_52w}</strong>
                        </span>
                        <span>
                          Beta: <strong className="text-slate-200">{stockData.risk_stats.beta_nifty}x</strong>
                        </span>
                        <span>
                          1Y Vol: <strong className="text-slate-200">{Math.round(stockData.risk_stats.annual_volatility * 100)}%</strong>
                        </span>
                        {stockData.technicals?.rsi_14 !== undefined && stockData.technicals?.rsi_14 !== null && (
                          <span>
                            RSI(14): <strong className="text-amber-300">{stockData.technicals.rsi_14}</strong>
                          </span>
                        )}
                        {stockData.technicals?.nifty_alpha_6m_pct !== undefined && stockData.technicals?.nifty_alpha_6m_pct !== null && (
                          <span>
                            6M Nifty Alpha:{' '}
                            <strong className={stockData.technicals.nifty_alpha_6m_pct >= 0 ? 'text-emerald-400' : 'text-red-400'}>
                              {stockData.technicals.nifty_alpha_6m_pct >= 0 ? '+' : ''}
                              {stockData.technicals.nifty_alpha_6m_pct}%
                            </strong>
                          </span>
                        )}
                      </div>
                    </div>

                    <div className="xl:col-span-7">
                      <PriceSparkChart data={stockData.price_history} sma50={stockData.quote.sma_50} />
                    </div>
                  </div>

                  {/* IC FINAL VERDICT BAR */}
                  {riskMemo && riskResult && (
                    <div className="mt-5 pt-5 border-t border-slate-800 space-y-4">
                      <div className="flex flex-wrap items-center justify-between gap-4">
                        <div className="flex items-center gap-3">
                          <div className={`px-4 py-2 rounded-xl border text-lg font-mono font-extrabold tracking-wide ${verdictClasses(riskResult.verdict)}`}>
                            {riskResult.verdict}
                          </div>
                          <div>
                            <div className="text-xs font-mono text-slate-400">
                              SELF-LEARNING COMPOSITE SCORE:{' '}
                              <strong className="text-white text-sm">
                                {riskMemo.composite_score > 0 ? `+${riskMemo.composite_score}` : riskMemo.composite_score} / 100
                              </strong>
                            </div>
                            <div className="text-[11px] font-mono text-slate-500">
                              Prediction #{riskMemo.prediction_id} logged • Floor Dispersion: {riskMemo.agent_dispersion}
                            </div>
                          </div>
                        </div>

                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono">
                          <div className="px-3 py-2 rounded-lg bg-[#101726] border border-slate-800">
                            <div className="text-[10px] text-slate-500">POSITION SIZE</div>
                            <div className="text-sm font-bold text-violet-300">
                              {riskResult.recommended_position_pct}% (₹{riskResult.allocated_capital_lakhs}L)
                            </div>
                          </div>
                          <div className="px-3 py-2 rounded-lg bg-[#101726] border border-slate-800">
                            <div className="text-[10px] text-slate-500">{riskResult.horizon_months}M TARGET</div>
                            <div className="text-sm font-bold text-emerald-400">
                              ₹{riskResult.target_price.toLocaleString('en-IN')} ({riskResult.implied_upside_pct >= 0 ? '+' : ''}
                              {riskResult.implied_upside_pct}%)
                            </div>
                          </div>
                          <div className="px-3 py-2 rounded-lg bg-[#101726] border border-slate-800">
                            <div className="text-[10px] text-slate-500">STOP LOSS</div>
                            <div className="text-sm font-bold text-red-400">₹{riskResult.stop_loss.toLocaleString('en-IN')}</div>
                          </div>
                          <div className="px-3 py-2 rounded-lg bg-[#101726] border border-slate-800">
                            <div className="text-[10px] text-slate-500">RISK : REWARD</div>
                            <div className="text-sm font-bold text-sky-300">1 : {riskResult.risk_reward_ratio}</div>
                          </div>
                        </div>
                      </div>

                      <p className="text-xs text-slate-300 leading-relaxed bg-[#101726] p-3.5 rounded-lg border border-slate-800/80">
                        <strong className="text-violet-300 font-mono">CHIEF RISK OFFICER: </strong>
                        {riskMemo.summary}
                      </p>

                      {/* Weighted Agent Vote Breakdown */}
                      <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
                        {Object.entries(riskMemo.agent_contributions).map(([aid, contrib]) => (
                          <div key={aid} className="px-2.5 py-2 rounded-lg bg-[#101726] border border-slate-800 text-[11px] font-mono">
                            <div className="text-slate-500 uppercase text-[10px]">
                              {aid} ({Math.round((riskMemo.weights_applied[aid] || 0) * 100)}%)
                            </div>
                            <div className={`font-bold ${contrib >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                              {contrib >= 0 ? '+' : ''}
                              {contrib} pts
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <div className="bg-gradient-to-br from-[#0E1525] via-[#0B101B] to-[#0B101B] border border-slate-800 rounded-xl p-10 text-center space-y-4">
                  <div className="w-12 h-12 rounded-2xl bg-emerald-500/15 border border-emerald-500/35 flex items-center justify-center mx-auto">
                    <Flame className="w-6 h-6 text-emerald-400" />
                  </div>
                  <h2 className="text-lg font-extrabold text-white">Welcome to the Dalal Street Adversarial AI Floor</h2>
                  <p className="text-sm text-slate-400 max-w-2xl mx-auto leading-relaxed">
                    Instead of a single generic chatbot, six specialized agents dissect any NSE/BSE stock in real time:
                    <strong className="text-sky-300"> Fundamental DCF</strong>,{' '}
                    <strong className="text-red-300">Forensic Short-Seller</strong>,{' '}
                    <strong className="text-amber-300">India Macro &amp; Alt-Data</strong>,{' '}
                    <strong className="text-emerald-300">Bull vs. Bear Debate</strong>, and{' '}
                    <strong className="text-violet-300">Monte Carlo Risk + Self-Learning Weights</strong>.
                  </p>
                  <div className="flex flex-wrap justify-center gap-2 pt-2">
                    {['RELIANCE.NS', 'TCS.NS', 'HDFCBANK.NS', 'TRENT.NS', 'ADANIENT.NS', 'PAYTM.NS'].map((sym) => (
                      <button
                        key={sym}
                        type="button"
                        onClick={() => runAdversarialFloor(sym)}
                        className="px-3.5 py-2 rounded-lg bg-[#101726] hover:bg-emerald-500/15 border border-slate-700 hover:border-emerald-500/40 text-xs font-mono text-slate-200 transition"
                      >
                        Run {sym.replace('.NS', '')} →
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {/* 3 SPECIALIST AGENT DOSSIERS */}
              <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
                {renderDossierCard(
                  fundamentalMemo,
                  'Fundamental Analyst',
                  'sky',
                  <Calculator className="w-4 h-4 text-sky-400" />,
                  weightMap.get('fundamental'),
                )}
                {renderDossierCard(
                  forensicMemo,
                  'Forensic / Short-Seller',
                  'red',
                  <ShieldAlert className="w-4 h-4 text-red-400" />,
                  weightMap.get('forensic'),
                )}
                {renderDossierCard(
                  macroMemo,
                  'Macro & Alt-Data',
                  'amber',
                  <Globe2 className="w-4 h-4 text-amber-400" />,
                  weightMap.get('macro'),
                )}
              </div>

              {/* Quick Preview CTA to Arena & Quant Lab */}
              {debateR1 && (
                <div className="flex flex-wrap gap-3">
                  <button
                    type="button"
                    onClick={() => setActiveTab('debate')}
                    className="px-4 py-2.5 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-500/35 text-xs font-mono text-emerald-300 flex items-center gap-2 transition"
                  >
                    <Scale className="w-4 h-4" />
                    Inspect Full Bull vs. Bear Cross-Examination →
                  </button>
                  <button
                    type="button"
                    onClick={() => setActiveTab('quant')}
                    className="px-4 py-2.5 rounded-lg bg-violet-500/15 hover:bg-violet-500/25 border border-violet-500/35 text-xs font-mono text-violet-300 flex items-center gap-2 transition"
                  >
                    <Activity className="w-4 h-4" />
                    Open 5×5 DCF Heatmap &amp; 5,000-Path Monte Carlo Lab →
                  </button>
                </div>
              )}
            </div>
          )}

          {/* TAB 2: BULL VS BEAR ARENA */}
          {activeTab === 'debate' && (
            <DebateArena
              round1={debateR1}
              round2={debateR2}
              round3={debateR3}
              citations={allCitations}
              onSelectCitation={setSelectedCitation}
            />
          )}

          {/* TAB 3: QUANT & MONTE CARLO LAB */}
          {activeTab === 'quant' && (
            <QuantLab
              cmp={stockData?.quote.price || 0}
              fundamental={fundamentalQuant}
              forensic={forensicQuant}
              risk={riskResult}
            />
          )}

          {/* TAB 4: SELF-LEARNING SCORECARD */}
          {activeTab === 'learning' && (
            <ScorecardPanel
              scorecard={scorecard}
              onResolve={handleResolvePrediction}
              onReset={handleResetScorecard}
              busyId={busyPredId}
            />
          )}
        </main>
      </div>

      {/* CITATION EVIDENCE MODAL */}
      {selectedCitation && (
        <div
          className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4"
          onClick={() => setSelectedCitation(null)}
        >
          <div
            className="bg-[#0B101B] border border-slate-700 rounded-xl max-w-lg w-full p-5 space-y-3 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between">
              <span className="px-2 py-0.5 rounded bg-sky-500/20 border border-sky-500/40 font-mono text-xs font-bold text-sky-300">
                CITATION [{selectedCitation.id}]
              </span>
              <button type="button" onClick={() => setSelectedCitation(null)} className="text-slate-400 hover:text-white">
                <X className="w-4 h-4" />
              </button>
            </div>
            <p className="text-sm text-slate-100 leading-relaxed">{selectedCitation.label}</p>
            <div className="text-xs font-mono text-slate-400 flex items-center gap-1.5">
              <FileText className="w-3.5 h-3.5" />
              <span>Source: {selectedCitation.source}</span>
            </div>
            {selectedCitation.url && (
              <a
                href={selectedCitation.url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 text-xs font-mono text-emerald-400 hover:underline pt-1"
              >
                Open Original News / Filing Source <ExternalLink className="w-3.5 h-3.5" />
              </a>
            )}
          </div>
        </div>
      )}

      {/* LLM ENGINE SETTINGS MODAL */}
      {showSettings && (
        <div
          className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4"
          onClick={() => setShowSettings(false)}
        >
          <div
            className="bg-[#0B101B] border border-slate-700 rounded-xl max-w-md w-full p-5 space-y-4 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Cpu className="w-4 h-4 text-emerald-400" />
                <h3 className="text-sm font-bold text-white">AI Agent Engine Configuration</h3>
              </div>
              <button type="button" onClick={() => setShowSettings(false)} className="text-slate-400 hover:text-white">
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-xs text-slate-400 leading-relaxed">
              <strong className="text-emerald-300">Default Mode (Zero-AI Pure Python):</strong> Every agent dossier, stock archetype classification, verbatim footnote extraction, 3-round Bull vs. Bear cross-examination, DCF sensitivity, Beneish M-Score, and 5,000-path Monte Carlo runs 100% locally in deterministic Python with zero LLM calls or API keys. Optionally switch to Gemini/OpenAI below if desired.
            </p>

            <div>
              <label className="text-[11px] font-mono uppercase text-slate-400 block mb-1.5">Engine Mode</label>
              <div className="grid grid-cols-4 gap-1.5">
                {(['quant', 'auto', 'gemini', 'openai'] as const).map((p) => (
                  <button
                    key={p}
                    type="button"
                    onClick={() => setLlmProvider(p)}
                    className={`py-1.5 rounded text-xs font-mono uppercase border transition ${
                      llmProvider === p
                        ? 'bg-emerald-500/20 border-emerald-500/50 text-emerald-300 font-bold'
                        : 'bg-[#101726] border-slate-800 text-slate-400'
                    }`}
                  >
                    {p === 'quant' ? 'No-AI' : p}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="text-[11px] font-mono uppercase text-slate-400 block mb-1.5">
                Session API Key (Gemini or OpenAI — Optional, never saved to disk)
              </label>
              <input
                type="password"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="AIza... or sk-..."
                className="w-full px-3 py-2 rounded-lg bg-[#101726] border border-slate-700 text-xs font-mono text-white focus:outline-none focus:border-emerald-500"
              />
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowSettings(false)}
                className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-slate-950 font-bold text-xs transition"
              >
                Save &amp; Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
