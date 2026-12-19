import React from 'react'
import { Flame, ShieldAlert, TrendingUp, TrendingDown, Scale, BookOpen } from 'lucide-react'
import { Citation, DebateRound1, DebateRound2, DebateRound3 } from '../types'

function renderWithCitations(text: string, citations: Citation[], onSelectCitation: (c: Citation) => void) {
  const parts = text.split(/(\[(?:F|S|M)\d+\])/g)
  const map = new Map(citations.map((c) => [c.id, c]))
  return parts.map((part, idx) => {
    const match = part.match(/^\[((?:F|S|M)\d+)\]$/)
    if (match) {
      const id = match[1]
      const cite = map.get(id)
      const color = id.startsWith('F')
        ? 'bg-sky-500/20 text-sky-300 border-sky-500/40 hover:bg-sky-500/30'
        : id.startsWith('S')
          ? 'bg-red-500/20 text-red-300 border-red-500/40 hover:bg-red-500/30'
          : 'bg-amber-500/20 text-amber-300 border-amber-500/40 hover:bg-amber-500/30'
      return (
        <button
          key={idx}
          type="button"
          onClick={() => cite && onSelectCitation(cite)}
          title={cite ? `${cite.label} (${cite.source})` : id}
          className={`inline-flex items-center px-1.5 py-0.5 mx-0.5 text-[11px] font-mono font-semibold rounded border transition ${color}`}
        >
          {id}
        </button>
      )
    }
    return <span key={idx}>{part}</span>
  })
}

export function DebateArena({
  round1,
  round2,
  round3,
  citations,
  onSelectCitation,
}: {
  round1: DebateRound1 | null
  round2: DebateRound2 | null
  round3: DebateRound3 | null
  citations: Citation[]
  onSelectCitation: (c: Citation) => void
}) {
  if (!round1) {
    return (
      <div className="bg-[#0B101B] border border-slate-800/80 rounded-xl p-10 text-center">
        <Scale className="w-8 h-8 text-slate-600 mx-auto mb-3" />
        <p className="text-slate-400 text-sm">Launch an adversarial run to witness the Bull vs. Bear courtroom debate.</p>
      </div>
    )
  }

  const bullPower = Math.max(10, Math.abs(round1.bull.score))
  const bearPower = Math.max(10, Math.abs(round1.bear.score))
  const bullShare = Math.round((bullPower / (bullPower + bearPower)) * 100)
  const bearShare = 100 - bullShare

  return (
    <div className="space-y-5">
      {/* Tug of War Bar */}
      <div className="bg-[#0B101B] border border-slate-800 rounded-xl p-5">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-emerald-400" />
            <span className="text-xs font-mono uppercase tracking-wider text-emerald-400 font-semibold">
              Bull PM Conviction ({round1.bull.score > 0 ? `+${round1.bull.score}` : round1.bull.score})
            </span>
          </div>
          <span className="text-[11px] font-mono text-slate-400 flex items-center gap-1.5">
            <Flame className="w-3.5 h-3.5 text-amber-400" />
            ADVERSARIAL FLOOR TUG-OF-WAR
          </span>
          <div className="flex items-center gap-2">
            <span className="text-xs font-mono uppercase tracking-wider text-red-400 font-semibold">
              Bear Short Conviction ({round1.bear.score})
            </span>
            <TrendingDown className="w-4 h-4 text-red-400" />
          </div>
        </div>
        <div className="h-3.5 rounded-full overflow-hidden bg-slate-900 border border-slate-800 flex">
          <div
            className="bg-gradient-to-r from-emerald-600 to-emerald-400 transition-all duration-700"
            style={{ width: `${bullShare}%` }}
          />
          <div
            className="bg-gradient-to-r from-red-500 to-rose-600 transition-all duration-700"
            style={{ width: `${bearShare}%` }}
          />
        </div>
        <div className="flex justify-between text-[11px] font-mono text-slate-500 mt-1.5">
          <span>{bullShare}% Bullish Weighting • Conf {Math.round(round1.bull.confidence * 100)}%</span>
          <span>Click any [F#] / [S#] / [M#] tag to inspect evidence</span>
          <span>{bearShare}% Bearish Weighting • Conf {Math.round(round1.bear.confidence * 100)}%</span>
        </div>
      </div>

      {/* Round 1: Opening Arguments */}
      <div>
        <div className="flex items-center gap-2 mb-3">
          <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono text-[11px] font-semibold">ROUND 01</span>
          <h3 className="text-sm font-semibold text-slate-200">{round1.title}</h3>
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* Bull Card */}
          <div className="bg-gradient-to-b from-emerald-950/25 to-[#0B101B] border border-emerald-500/30 rounded-xl p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <div className="w-7 h-7 rounded-lg bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center">
                  <TrendingUp className="w-4 h-4 text-emerald-400" />
                </div>
                <div>
                  <div className="text-sm font-bold text-emerald-300">{round1.bull.agent_name}</div>
                  <div className="text-[11px] font-mono text-slate-400">CONVICTION LONG DESK</div>
                </div>
              </div>
              <span className="px-2.5 py-1 rounded-md bg-emerald-500/15 border border-emerald-500/30 font-mono text-xs font-bold text-emerald-300">
                +{Math.abs(round1.bull.score)}
              </span>
            </div>
            <p className="text-sm text-slate-200 leading-relaxed">
              {renderWithCitations(round1.bull.argument, citations, onSelectCitation)}
            </p>
          </div>

          {/* Bear Card */}
          <div className="bg-gradient-to-b from-red-950/25 to-[#0B101B] border border-red-500/30 rounded-xl p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <div className="w-7 h-7 rounded-lg bg-red-500/15 border border-red-500/30 flex items-center justify-center">
                  <ShieldAlert className="w-4 h-4 text-red-400" />
                </div>
                <div>
                  <div className="text-sm font-bold text-red-300">{round1.bear.agent_name}</div>
                  <div className="text-[11px] font-mono text-slate-400">ADVERSARIAL SHORT DESK</div>
                </div>
              </div>
              <span className="px-2.5 py-1 rounded-md bg-red-500/15 border border-red-500/30 font-mono text-xs font-bold text-red-300">
                {round1.bear.score}
              </span>
            </div>
            <p className="text-sm text-slate-200 leading-relaxed">
              {renderWithCitations(round1.bear.argument, citations, onSelectCitation)}
            </p>
          </div>
        </div>
      </div>

      {/* Round 2: Cross-Examination & Rebuttals */}
      {round2 && (
        <div>
          <div className="flex items-center gap-2 mb-3">
            <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/30 font-mono text-[11px] font-semibold">
              ROUND 02
            </span>
            <h3 className="text-sm font-semibold text-slate-200">{round2.title}</h3>
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="bg-[#0B101B] border border-emerald-500/20 rounded-xl p-5">
              <div className="text-xs font-mono uppercase tracking-wider text-emerald-400 font-semibold mb-2">
                {round2.bull_rebuttal.agent_name}
              </div>
              <p className="text-sm text-slate-300 leading-relaxed">
                {renderWithCitations(round2.bull_rebuttal.argument, citations, onSelectCitation)}
              </p>
            </div>
            <div className="bg-[#0B101B] border border-red-500/20 rounded-xl p-5">
              <div className="text-xs font-mono uppercase tracking-wider text-red-400 font-semibold mb-2">
                {round2.bear_rebuttal.agent_name}
              </div>
              <p className="text-sm text-slate-300 leading-relaxed">
                {renderWithCitations(round2.bear_rebuttal.argument, citations, onSelectCitation)}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Round 3: Closing Pitch & Falsification Triggers */}
      {round3 && (
        <div>
          <div className="flex items-center gap-2 mb-3">
            <span className="px-2 py-0.5 rounded bg-violet-500/20 text-violet-300 border border-violet-500/35 font-mono text-[11px] font-semibold">
              ROUND 03
            </span>
            <h3 className="text-sm font-semibold text-slate-200">{round3.title}</h3>
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="bg-gradient-to-b from-emerald-950/15 to-[#0B101B] border border-emerald-500/25 rounded-xl p-5">
              <div className="text-xs font-mono uppercase tracking-wider text-emerald-300 font-semibold mb-2">
                {round3.bull_closing.agent_name}
              </div>
              <p className="text-sm text-slate-200 leading-relaxed">
                {renderWithCitations(round3.bull_closing.argument, citations, onSelectCitation)}
              </p>
            </div>
            <div className="bg-gradient-to-b from-red-950/15 to-[#0B101B] border border-red-500/25 rounded-xl p-5">
              <div className="text-xs font-mono uppercase tracking-wider text-red-300 font-semibold mb-2">
                {round3.bear_closing.agent_name}
              </div>
              <p className="text-sm text-slate-200 leading-relaxed">
                {renderWithCitations(round3.bear_closing.argument, citations, onSelectCitation)}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Citation Evidence Index */}
      {citations.length > 0 && (
        <div className="bg-[#0B101B] border border-slate-800 rounded-xl p-5">
          <div className="flex items-center gap-2 mb-3">
            <BookOpen className="w-4 h-4 text-slate-400" />
            <h4 className="text-xs font-mono uppercase tracking-wider text-slate-300 font-semibold">
              Cited Evidence Ledger ({citations.length} Sources)
            </h4>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
            {citations.map((c) => {
              const badgeColor = c.id.startsWith('F')
                ? 'bg-sky-500/15 text-sky-300 border-sky-500/30'
                : c.id.startsWith('S')
                  ? 'bg-red-500/15 text-red-300 border-red-500/30'
                  : 'bg-amber-500/15 text-amber-300 border-amber-500/30'
              return (
                <div
                  key={c.id}
                  onClick={() => onSelectCitation(c)}
                  className="flex items-start gap-2.5 p-2.5 rounded-lg bg-[#101726] border border-slate-800/80 hover:border-slate-700 cursor-pointer transition"
                >
                  <span className={`px-1.5 py-0.5 rounded border text-[10px] font-mono font-bold shrink-0 ${badgeColor}`}>
                    {c.id}
                  </span>
                  <div className="min-w-0">
                    <div className="text-xs text-slate-200 leading-snug">{c.label}</div>
                    <div className="text-[10px] font-mono text-slate-500 mt-0.5 truncate">{c.source}</div>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
