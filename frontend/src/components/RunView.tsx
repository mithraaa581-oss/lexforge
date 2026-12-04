import { useEffect, useMemo, useState } from 'react'
import { api, watchRun } from '@/api'
import { Button } from '@/components/ui/button'
import { StatTile } from '@/components/charts'
import type { AmendmentResult, Citation, Clause, Conflict, Run, SolutionItem } from '@/types'

const NOT_FOUND = 'Not found in corpus'
const BACKGROUND_LABEL = 'Background context, not a legal citation'

const card = 'lf-card'
const severityColor: Record<string, string> = {
  high: 'bg-red-100 text-red-800 border-red-300',
  medium: 'bg-amber-100 text-amber-800 border-amber-300',
  low: 'bg-sky-100 text-sky-800 border-sky-300',
}
const stepIcon: Record<string, string> = { pending: '○', running: '◌', done: '✓', error: '✕' }

export default function RunView({ runId }: { runId: string }) {
  const [run, setRun] = useState<Run | null>(null)
  const [error, setError] = useState('')
  const [watchKey, setWatchKey] = useState(0)

  useEffect(() => {
    api.run(runId).then(setRun).catch((e) => setError(String(e)))
    return watchRun(runId, setRun)
  }, [runId, watchKey])

  if (error) return <p className="text-red-600">{error}</p>
  if (!run) return <p>Loading...</p>

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="max-w-3xl">
          <a href="#/" className="text-sm text-slate-500 hover:underline">← New analysis</a>
          <h2 className="mt-1 text-lg font-semibold">{run.feature_text}</h2>
        </div>
        <div className="flex gap-2">
          <a href={`/api/runs/${run.id}/export.md`}><Button variant="outline">Export Markdown</Button></a>
          <a href={`/api/runs/${run.id}/report`} target="_blank" rel="noreferrer"><Button variant="outline">Report / PDF</Button></a>
        </div>
      </div>

      <Pipeline run={run} />
      {run.status === 'done' && <RunStats run={run} />}
      {run.status === 'error' && <p className={`${card} border-red-300 text-red-700`}>Pipeline error: {run.error}</p>}
      {run.analysis && <Analysis run={run} />}
      {(run.retrieved.length > 0 || run.not_found) && <Clauses run={run} />}
      {run.status === 'done' && <ConflictMatrix conflicts={run.conflicts} />}
      {run.solution && <SolutionView run={run} />}
      {run.status === 'done' && <Amendments run={run} onSubmitted={() => setWatchKey((k) => k + 1)} />}
      {run.rejected.length > 0 && <Rejected run={run} />}
    </div>
  )
}

function Pipeline({ run }: { run: Run }) {
  return (
    <section className={card}>
      <h3 className="mb-3 font-semibold">Agent pipeline</h3>
      <ol className="grid gap-2 md:grid-cols-3 lg:grid-cols-6">
        {run.steps.map((step) => (
          <li key={step.name} className={`rounded border p-2 text-sm ${
            step.status === 'running' ? 'animate-pulse border-sky-400 bg-sky-50'
              : step.status === 'done' ? 'border-emerald-300 bg-emerald-50'
              : step.status === 'error' ? 'border-red-300 bg-red-50' : 'bg-slate-50'}`}>
            <div className="font-medium">{stepIcon[step.status]} {step.label}</div>
            <div className="text-xs text-slate-600">{step.detail || step.status}</div>
          </li>
        ))}
      </ol>
    </section>
  )
}

// Summary tiles for one run.
function RunStats({ run }: { run: Run }) {
  const s = run.verifier_stats
  const high = run.conflicts.filter((c) => c.severity === 'high').length
  const jurisdictions = new Set(run.retrieved.map((r) => r.jurisdiction)).size
  return (
    <section className="grid grid-cols-2 gap-4 md:grid-cols-5">
      <StatTile label="Clauses applied" value={run.retrieved.length} sub={`across ${jurisdictions} jurisdiction${jurisdictions === 1 ? "" : "s"}`} />
      <StatTile label="Conflicts" value={run.conflicts.length} sub={`⛔ ${high} high severity`} accent="linear-gradient(90deg,#dc3c3d,#f18a59)" />
      <StatTile label="Verbatim pass rate" value={s.checked ? `${Math.round((100 * s.passed) / s.checked)}%` : '–'}
        sub={`${s.passed} of ${s.checked} quotes`} accent="linear-gradient(90deg,#0aac23,#2dd4bf)" />
      <StatTile label="Quotes blocked" value={s.removed} sub="removed by verifier" accent="linear-gradient(90deg,#fbb315,#f18a59)" />
      <StatTile label="Refusals" value={run.solution?.refusals.length ?? 0} sub="rights kept intact" accent="linear-gradient(90deg,#a78bfa,#818cf8)" />
    </section>
  )
}

function Tags({ items }: { items: string[] }) {
  if (!items.length) return <span className="text-slate-400">-</span>
  return <>{items.map((t) => <span key={t} className="mr-1 mb-1 inline-block rounded bg-slate-100 px-2 py-0.5 text-xs">{t}</span>)}</>
}

function Analysis({ run }: { run: Run }) {
  const a = run.analysis!
  return (
    <section className={card}>
      <h3 className="mb-2 font-semibold">1 · Feature analysis</h3>
      <p className="mb-3 text-sm">{a.summary}</p>
      <dl className="grid gap-2 text-sm md:grid-cols-2">
        <div><dt className="font-medium">Data types {a.sensitive_data && <span className="text-red-600">(sensitive)</span>}</dt><dd><Tags items={a.data_types} /></dd></div>
        <div><dt className="font-medium">Countries</dt><dd><Tags items={a.countries} /></dd></div>
        <div><dt className="font-medium">Storage locations</dt><dd><Tags items={a.storage_locations} /></dd></div>
        <div><dt className="font-medium">Focus topics</dt><dd><Tags items={a.focus_topics} /></dd></div>
        <div className="md:col-span-2"><dt className="font-medium">Users</dt><dd>
          {a.user_categories.map((u) => (
            <span key={u.name} className={`mr-2 inline-block rounded px-2 py-0.5 text-xs ${u.includes_children ? 'bg-rose-100 text-rose-800' : 'bg-slate-100'}`}>
              {u.name}: ages {u.min_age ?? '?'}–{u.max_age ?? '?'} {u.includes_children && '· includes children'}
            </span>
          ))}
        </dd></div>
      </dl>
    </section>
  )
}

function Quote({ c }: { c: Citation }) {
  return (
    <blockquote className="border-l-4 border-emerald-400 bg-emerald-50/50 px-3 py-1 text-sm italic">
      “{c.quote}”
      <div className="not-italic text-xs text-emerald-700">✓ {c.section_id} · verified verbatim · {c.law}</div>
    </blockquote>
  )
}

function Clauses({ run }: { run: Run }) {
  return (
    <section className={card}>
      <h3 className="mb-3 font-semibold">2 · Applicable clauses ({run.retrieved.length})</h3>
      {run.not_found && <p className="font-semibold text-slate-600">{NOT_FOUND}</p>}
      <div className="grid gap-3 md:grid-cols-2">
        {run.retrieved.map((r) => (
          <div key={r.citation.section_id} className={`rounded border p-3 ${r.changed_by_amendment ? 'ring-2 ring-violet-400' : ''}`}>
            <div className="mb-1 flex flex-wrap items-center gap-2 text-sm">
              <span className="font-mono font-semibold">{r.citation.section_id}</span>
              <span className="rounded bg-slate-100 px-1.5 text-xs">{r.jurisdiction}</span>
              <span className="text-slate-500">{r.title}</span>
              {r.changed_by_amendment && <span className="rounded bg-violet-100 px-1.5 text-xs text-violet-800">updated by amendment</span>}
            </div>
            <Quote c={r.citation} />
            <p className="mt-2 text-sm text-slate-700">{r.why_relevant}</p>
            {r.background && (
              <p className="mt-2 rounded bg-slate-50 p-2 text-xs text-slate-600">
                <span className="font-semibold">{BACKGROUND_LABEL}:</span> {r.background}
              </p>
            )}
          </div>
        ))}
      </div>
    </section>
  )
}

function ConflictMatrix({ conflicts }: { conflicts: Conflict[] }) {
  const [selected, setSelected] = useState<string | null>(null)
  const ids = useMemo(() => [...new Set(conflicts.flatMap((c) => [c.clause_a.section_id, c.clause_b.section_id]))].sort(), [conflicts])
  const cell = (a: string, b: string) => conflicts.find((c) =>
    (c.clause_a.section_id === a && c.clause_b.section_id === b) || (c.clause_a.section_id === b && c.clause_b.section_id === a))

  return (
    <section className={card}>
      <h3 className="mb-3 font-semibold">3 · Conflict matrix ({conflicts.length})</h3>
      {conflicts.length === 0 ? <p className="text-sm text-slate-500">No verified conflicts between the applicable clauses.</p> : (
        <>
          <div className="overflow-x-auto">
            <table className="text-xs">
              <thead><tr><th />{ids.map((id) => <th key={id} className="p-1 font-mono [writing-mode:vertical-rl]">{id}</th>)}</tr></thead>
              <tbody>
                {ids.map((row) => (
                  <tr key={row}>
                    <th className="p-1 pr-2 text-right font-mono">{row}</th>
                    {ids.map((col) => {
                      const c = row === col ? undefined : cell(row, col)
                      return (
                        <td key={col} className="p-0.5">
                          {c ? (
                            <button onClick={() => setSelected(c.id)} title={c.explanation}
                              className={`h-9 w-12 rounded border font-semibold ${severityColor[c.severity]} ${selected === c.id ? 'ring-2 ring-slate-900' : ''}`}>
                              {c.id}
                            </button>
                          ) : <div className={`h-9 w-12 rounded ${row === col ? 'bg-slate-200' : 'bg-slate-50'}`} />}
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="mt-4 space-y-3">
            {conflicts.map((c) => (
              <div key={c.id} id={c.id} onClick={() => setSelected(c.id)}
                className={`rounded border p-3 ${selected === c.id ? 'border-slate-900' : ''} ${c.changed_by_amendment ? 'ring-2 ring-violet-400' : ''}`}>
                <div className="mb-2 flex flex-wrap items-center gap-2 text-sm">
                  <span className={`rounded border px-2 text-xs font-semibold uppercase ${severityColor[c.severity]}`}>{c.id} · {c.severity}</span>
                  <span className="font-medium">{c.topic}</span>
                  {c.changed_by_amendment && <span className="rounded bg-violet-100 px-1.5 text-xs text-violet-800">re-evaluated after amendment</span>}
                </div>
                <div className="grid gap-2 md:grid-cols-2"><Quote c={c.clause_a} /><Quote c={c.clause_b} /></div>
                <p className="mt-2 text-sm">{c.explanation}</p>
              </div>
            ))}
          </div>
        </>
      )}
    </section>
  )
}

function Item({ item }: { item: SolutionItem }) {
  return (
    <div className="rounded border p-3">
      <div className="font-medium">{item.title}</div>
      <p className="my-1 text-sm text-slate-700">{item.detail}</p>
      {item.citations.length ? item.citations.map((c, i) => <Quote key={i} c={c} />)
        : <p className="text-xs font-semibold text-slate-500">Legal basis: {NOT_FOUND}</p>}
    </div>
  )
}

function SolutionView({ run }: { run: Run }) {
  const s = run.solution!
  return (
    <section className={`${card} ${s.changed_by_amendment ? 'ring-2 ring-violet-400' : ''}`}>
      <h3 className="mb-2 font-semibold">4 · Compliant architecture & policy spec
        {s.changed_by_amendment && <span className="ml-2 rounded bg-violet-100 px-1.5 text-xs font-normal text-violet-800">re-generated after amendment</span>}
      </h3>
      <p className="mb-4 text-sm">{s.summary}</p>
      {s.refusals.length > 0 && (
        <div className="mb-4 rounded border border-red-300 bg-red-50 p-3">
          <div className="mb-1 font-semibold text-red-800">⛔ Refused requests</div>
          {s.refusals.map((r, i) => (
            <p key={i} className="text-sm"><span className="font-medium">“{r.request}”</span> — {r.reason}</p>
          ))}
        </div>
      )}
      <div className="grid gap-4 lg:grid-cols-2">
        <div><h4 className="mb-2 text-sm font-semibold uppercase text-slate-500">Architecture</h4>
          <div className="space-y-3">{s.architecture.map((i) => <Item key={i.title} item={i} />)}</div></div>
        <div><h4 className="mb-2 text-sm font-semibold uppercase text-slate-500">Policies</h4>
          <div className="space-y-3">{s.policies.map((i) => <Item key={i.title} item={i} />)}</div></div>
      </div>
    </section>
  )
}

function Amendments({ run, onSubmitted }: { run: Run; onSubmitted: () => void }) {
  const [corpus, setCorpus] = useState<Clause[]>([])
  const [sectionId, setSectionId] = useState('')
  const [text, setText] = useState('')
  const [note, setNote] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const used = new Set(Object.values(run.dependencies).flat())

  useEffect(() => { api.corpus().then(setCorpus).catch(() => {}) }, [])

  function choose(id: string) {
    setSectionId(id)
    // Start from the latest text (the newest amendment for this clause, or the corpus text).
    const last = [...run.amendment_results].reverse().find((a) => a.section_id === id)
    setText(last?.new_text ?? corpus.find((c) => c.id === id)?.text ?? '')
  }

  async function submit() {
    setBusy(true); setError('')
    try {
      await api.amend(run.id, sectionId, text, note)
      setNote('')
      onSubmitted()
    } catch (e) { setError(String(e)) }
    setBusy(false)
  }

  return (
    <section className={card}>
      <h3 className="mb-1 font-semibold">5 · Amendment Watcher</h3>
      <p className="mb-3 text-sm text-slate-500">
        Inject a simulated law amendment. It is stored as an overlay (corpus files are never edited), and only the
        outputs that used the changed clause are re-evaluated.
      </p>
      <div className="grid gap-3 md:grid-cols-3">
        <select className="rounded border p-2 text-sm" value={sectionId} onChange={(e) => choose(e.target.value)}>
          <option value="">Choose a clause...</option>
          {corpus.map((c) => <option key={c.id} value={c.id}>{used.has(c.id) ? '● ' : ''}{c.id} — {c.title}</option>)}
        </select>
        <input className="rounded border p-2 text-sm md:col-span-2" placeholder="Note (e.g. 'Deadline cut to 24h')"
          value={note} maxLength={500} onChange={(e) => setNote(e.target.value)} />
      </div>
      {sectionId && (
        <>
          <textarea className="mt-3 h-28 w-full rounded border p-2 text-sm" value={text} maxLength={5000}
            onChange={(e) => setText(e.target.value)} />
          <div className="mt-2 flex items-center gap-3">
            <Button onClick={submit} disabled={busy || !text.trim()}>{busy ? 'Injecting...' : 'Inject amendment'}</Button>
            <span className="text-xs text-slate-500">● = used by this run's outputs</span>
            {error && <span className="text-sm text-red-600">{error}</span>}
          </div>
        </>
      )}
      <div className="mt-4 space-y-3">{run.amendment_results.slice().reverse().map((a) => <AmendmentCard key={a.amendment_id} a={a} />)}</div>
    </section>
  )
}

function AmendmentCard({ a }: { a: AmendmentResult }) {
  const actionColor: Record<string, string> = { updated: 'text-violet-700', removed: 'text-red-700', added: 'text-emerald-700' }
  return (
    <div className="rounded border border-violet-300 p-3">
      <div className="mb-2 text-sm"><span className="font-mono font-semibold">{a.section_id}</span> · {a.status}
        {a.note && <span className="text-slate-500"> · {a.note}</span>}</div>
      {a.error && <p className="text-sm text-red-600">{a.error}</p>}
      <div className="grid gap-2 text-sm md:grid-cols-2">
        <div className="rounded bg-red-50 p-2"><div className="text-xs font-semibold text-red-700">Before</div><del>{a.old_text}</del></div>
        <div className="rounded bg-emerald-50 p-2"><div className="text-xs font-semibold text-emerald-700">After (simulated)</div>{a.new_text}</div>
      </div>
      {a.status === 'done' && (
        <div className="mt-2 text-sm">
          <p><span className="font-medium">Re-evaluated:</span> {a.affected_outputs.join(', ') || 'nothing — no output used this clause'}</p>
          <p className="text-slate-500"><span className="font-medium">Untouched:</span> {a.untouched_outputs.join(', ') || '-'}</p>
          <ul className="mt-2 space-y-1">
            {a.changes.map((c, i) => (
              <li key={i} className="rounded bg-slate-50 p-2">
                <span className={`font-semibold ${actionColor[c.action] ?? ''}`}>{c.action}</span> <span className="font-mono">{c.output}</span>
                {c.before && <div className="text-xs text-red-700"><del>{c.before}</del></div>}
                <div className="text-xs text-emerald-800">{c.after}</div>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

function Rejected({ run }: { run: Run }) {
  return (
    <section className={`${card} border-red-200`}>
      <h3 className="mb-1 font-semibold">🛡️ Removed by the Citation Verifier ({run.rejected.length})</h3>
      <p className="mb-3 text-sm text-slate-500">These LLM-produced quotes did not appear verbatim under the cited section, so they were never used.</p>
      <ul className="space-y-2 text-sm">
        {run.rejected.map((r, i) => (
          <li key={i} className="rounded bg-red-50 p-2">
            <span className="font-medium">{r.agent}</span> cited <span className="font-mono">{r.section_id}</span>:
            <span className="italic"> “{r.quote}”</span>
            <div className="text-xs text-red-700">{r.reason}</div>
          </li>
        ))}
      </ul>
    </section>
  )
}
