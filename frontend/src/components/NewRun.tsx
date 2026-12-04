import { useEffect, useState } from 'react'
import { api } from '@/api'
import { Button } from '@/components/ui/button'
import type { RunSummary } from '@/types'

export default function NewRun() {
  const [text, setText] = useState('')
  const [examples, setExamples] = useState<string[]>([])
  const [runs, setRuns] = useState<RunSummary[]>([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api.examples().then(setExamples).catch(() => {})
    api.runs().then(setRuns).catch(() => {})
  }, [])

  async function start() {
    setBusy(true)
    setError('')
    try {
      const run = await api.startRun(text)
      window.location.hash = `#/run/${run.id}`
    } catch (e) {
      setError(String(e))
      setBusy(false)
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <section className="lf-card lg:col-span-2">
        <h2 className="mb-1 text-lg font-semibold">Describe a proposed product feature</h2>
        <p className="mb-3 text-sm text-slate-500">
          Mention the data, the users (especially ages) and the countries involved. Six agents will analyse it, find the
          relevant law clauses, detect conflicts, verify every quote verbatim and propose a compliant design.
        </p>
        <textarea
          className="h-36 w-full rounded border p-3 text-sm focus:outline-none focus:ring-2 focus:ring-slate-400"
          placeholder="e.g. Fitness app storing health data of users aged 13+ on US servers"
          value={text}
          maxLength={3000}
          onChange={(e) => setText(e.target.value)}
        />
        <div className="mt-3 flex items-center gap-3">
          <Button onClick={start} disabled={busy || text.trim().length < 5}>
            {busy ? 'Starting...' : 'Analyse feature'}
          </Button>
          {error && <span className="text-sm text-red-600">{error}</span>}
        </div>
        <h3 className="mt-6 mb-2 text-sm font-semibold text-slate-600">Try an example</h3>
        <div className="grid gap-2">
          {examples.map((example) => (
            <button key={example} onClick={() => setText(example)}
              className="rounded border border-dashed p-2 text-left text-sm hover:bg-slate-50">
              {example}
            </button>
          ))}
        </div>
      </section>

      <section className="lf-card">
        <h2 className="mb-3 text-lg font-semibold">Run history</h2>
        {runs.length === 0 && <p className="text-sm text-slate-500">No runs yet.</p>}
        <ul className="space-y-2">
          {runs.map((run) => (
            <li key={run.id}>
              <a href={`#/run/${run.id}`} className="block rounded border p-2 text-sm hover:bg-slate-50">
                <div className="line-clamp-2">{run.feature_text}</div>
                <div className="mt-1 text-xs text-slate-500">
                  {new Date(run.created_at).toLocaleString()} · {run.status} · {run.conflicts} conflicts
                </div>
              </a>
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}
