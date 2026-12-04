import { useEffect, useState } from 'react'
import { api } from '@/api'
import { BarList, Heatmap, Ladder, Legend, StatTile, type LadderItem } from '@/components/charts'
import type { Dashboard as DashboardData, Landmark } from '@/types'

const NOT_FOUND = 'Not found in corpus'

// One fixed colour per jurisdiction (validated palette, same order everywhere).
const JURISDICTION_COLOR: Record<string, string> = {
  EU: 'var(--viz-series-1)', India: 'var(--viz-series-2)', US: 'var(--viz-series-3)',
}
const SEVERITY = {
  high: { color: 'var(--viz-critical)', icon: '⛔' },
  medium: { color: 'var(--viz-serious)', icon: '⚠️' },
  low: { color: 'var(--viz-warning)', icon: 'ℹ️' },
} as Record<string, { color: string; icon: string }>

function formatHours(h: number) {
  return h < 48 ? `${h} hours` : `${Math.round(h / 24)} days`
}

function LandmarkQuotes({ rows }: { rows: Landmark[] }) {
  return (
    <ul className="mt-3 space-y-1.5 text-xs">
      {rows.map((r) => (
        <li key={r.section_id} className="flex gap-2">
          <span className="mt-1 h-2 w-2 shrink-0 rounded-full" style={{ background: JURISDICTION_COLOR[r.jurisdiction] }} />
          <span>
            <span className="font-mono font-semibold">{r.section_id}</span>{' '}
            {r.verified
              ? <span className="italic text-slate-600">“{r.quote}” <span className="not-italic text-emerald-700">✓ verbatim</span></span>
              : <span className="font-semibold text-red-600">{NOT_FOUND}</span>}
          </span>
        </li>
      ))}
    </ul>
  )
}

export default function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null)
  const [error, setError] = useState('')
  useEffect(() => { api.dashboard().then(setData).catch((e) => setError(String(e))) }, [])

  if (error) return <p className="text-red-600">{error}</p>
  if (!data) return <p className="text-slate-500">Loading dashboard...</p>

  const k = data.kpis
  const deadlines = data.landmarks.breach_deadlines.filter((r) => r.verified)
  const ages = data.landmarks.child_ages.filter((r) => r.verified)
  const legend = ['EU', 'India', 'US'].map((j) => ({ label: j, color: JURISDICTION_COLOR[j] }))

  const deadlineItems: LadderItem[] = deadlines.map((r) => ({
    key: r.section_id, x: r.hours!, label: r.label, valueText: formatHours(r.hours!),
    color: JURISDICTION_COLOR[r.jurisdiction],
    tooltip: <><b>{r.section_id}</b><br />“{r.quote}”</>,
  }))
  const ageItems: LadderItem[] = ages.map((r) => ({
    key: r.section_id, x: r.age!, label: r.label, valueText: `age ${r.age}`,
    color: JURISDICTION_COLOR[r.jurisdiction],
    tooltip: <><b>{r.section_id}</b><br />“{r.quote}”</>,
  }))

  return (
    <div className="space-y-6">
      {/* Hero + insights */}
      <section className="grid gap-6 lg:grid-cols-5">
        <div className="lg:col-span-2">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-violet-700">Regulatory intelligence</p>
          <h1 className="mt-1 text-3xl font-extrabold leading-tight">The compliance landscape, <span className="lf-logo">at a glance</span></h1>
          <p className="mt-3 text-sm text-slate-600">
            Where the laws in the corpus pull in different directions, how often your features hit those conflicts,
            and how strictly every AI-generated quote is policed before it reaches you.
          </p>
        </div>
        <div className="lf-card lg:col-span-3">
          <h3 className="mb-2 flex items-center gap-2 font-semibold">💡 What the data says</h3>
          <ol className="space-y-2 text-sm">
            {data.insights.map((text, i) => (
              <li key={i} className="flex gap-3">
                <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-violet-100 text-[11px] font-bold text-violet-800">{i + 1}</span>
                <span className="text-slate-700">{text}</span>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* KPI tiles */}
      <section className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-6">
        <StatTile label="Features analysed" value={k.done ?? 0} sub={`${k.runs ?? 0} runs total`} />
        <StatTile label="Verified conflicts" value={k.conflicts ?? 0} sub={`⛔ ${k.high_severity ?? 0} high severity`}
          accent="linear-gradient(90deg,#dc3c3d,#f18a59)" />
        <StatTile label="Verbatim pass rate" value={k.pass_rate == null ? '–' : `${k.pass_rate}%`}
          sub={`${k.verifier_passed ?? 0} of ${k.verifier_checked ?? 0} quotes`} accent="linear-gradient(90deg,#0aac23,#2dd4bf)" />
        <StatTile label="Quotes blocked" value={k.verifier_removed ?? 0} sub="not verbatim → removed" accent="linear-gradient(90deg,#fbb315,#f18a59)" />
        <StatTile label="Rights protected" value={k.refusals ?? 0} sub="weakening requests refused" accent="linear-gradient(90deg,#a78bfa,#818cf8)" />
        <StatTile label="Corpus" value={k.clauses ?? 0} sub={`clauses · ${k.laws} laws · ${k.jurisdictions} jurisdictions`} />
      </section>

      {/* Landmark ladders */}
      <section className="grid gap-6 lg:grid-cols-2">
        <div className="lf-card">
          <h3 className="font-semibold">⏱️ Breach notification clock</h3>
          <p className="mb-3 text-xs text-slate-500">Outer deadlines quoted from the corpus (log scale). Design to the leftmost marker.</p>
          <Legend items={legend} />
          {deadlineItems.length ? (
            <Ladder items={deadlineItems} min={1} max={2160} log
              ticks={[{ at: 1, text: '1 h' }, { at: 6, text: '6 h' }, { at: 24, text: '1 day' }, { at: 72, text: '3 days' },
                { at: 168, text: '1 week' }, { at: 720, text: '30 days' }, { at: 2160, text: '90 days' }]} />
          ) : <p className="text-sm font-semibold">{NOT_FOUND}</p>}
          <LandmarkQuotes rows={data.landmarks.breach_deadlines} />
        </div>
        <div className="lf-card">
          <h3 className="font-semibold">🧒 Who counts as a child?</h3>
          <p className="mb-3 text-xs text-slate-500">Age thresholds quoted from the corpus. A global product must satisfy the highest one.</p>
          <Legend items={legend} />
          {ageItems.length ? (
            <Ladder items={ageItems} min={10} max={20}
              ticks={[10, 12, 13, 14, 16, 18, 20].map((a) => ({ at: a, text: String(a) }))} />
          ) : <p className="text-sm font-semibold">{NOT_FOUND}</p>}
          <LandmarkQuotes rows={data.landmarks.child_ages} />
        </div>
      </section>

      {/* Corpus coverage + conflicts */}
      <section className="grid gap-6 lg:grid-cols-5">
        <div className="lf-card lg:col-span-3">
          <h3 className="font-semibold">🗺️ Corpus coverage</h3>
          <p className="mb-3 text-xs text-slate-500">Clauses per jurisdiction and focus topic.</p>
          <Heatmap rows={data.corpus_matrix.jurisdictions}
            cols={data.corpus_matrix.topics.filter((t) => data.corpus_matrix.jurisdictions.some((j) => data.corpus_matrix.counts[j][t] > 0))}
            value={(r, c) => data.corpus_matrix.counts[r][c]} />
        </div>
        <div className="lf-card space-y-5 lg:col-span-2">
          <div>
            <h3 className="mb-3 font-semibold">⚔️ Conflicts by topic</h3>
            <BarList data={data.conflicts_by_topic} empty="No conflicts yet. Analyse a feature first." />
          </div>
          <div>
            <h3 className="mb-3 font-semibold">🚦 Conflicts by severity</h3>
            <BarList data={data.severity} color={(d) => SEVERITY[d.label]?.color} icon={(d) => SEVERITY[d.label]?.icon} />
          </div>
        </div>
      </section>

      {/* Activity */}
      <section className="grid gap-6 lg:grid-cols-2">
        <div className="lf-card">
          <h3 className="mb-3 font-semibold">📌 Most frequently applicable clauses</h3>
          <BarList data={data.top_cited} color="var(--viz-series-1)" empty="No analyses yet." />
        </div>
        <div className="lf-card">
          <h3 className="mb-3 font-semibold">🌍 Countries in analysed features</h3>
          <BarList data={data.countries} color="var(--viz-series-3)" empty="No analyses yet." />
        </div>
      </section>
    </div>
  )
}
