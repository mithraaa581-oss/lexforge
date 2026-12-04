import type { Clause, Dashboard, Run, RunSummary } from '@/types'

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, options)
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    const detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail ?? body)
    throw new Error(`${response.status}: ${detail}`)
  }
  return response.json()
}

const post = (body: unknown): RequestInit => ({
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
})

export const api = {
  examples: () => request<{ examples: string[] }>('/api/examples').then((r) => r.examples),
  corpus: () => request<{ clauses: Clause[] }>('/api/corpus').then((r) => r.clauses),
  runs: () => request<RunSummary[]>('/api/runs'),
  dashboard: () => request<Dashboard>('/api/dashboard'),
  run: (id: string) => request<Run>(`/api/runs/${id}`),
  startRun: (feature_text: string) => request<Run>('/api/runs', post({ feature_text })),
  amend: (id: string, section_id: string, new_text: string, note: string) =>
    request(`/api/runs/${id}/amendments`, post({ section_id, new_text, note })),
}

/** Live updates: Server-Sent Events, falling back to polling if the host blocks SSE. */
export function watchRun(id: string, onUpdate: (run: Run) => void): () => void {
  let stopped = false
  let timer: number | undefined
  const busy = (run: Run) =>
    run.status === 'running' || run.amendment_results.some((a) => a.status === 'pending' || a.status === 'processing')

  const poll = async () => {
    if (stopped) return
    try {
      const run = await api.run(id)
      onUpdate(run)
      if (!busy(run)) return
    } catch { /* try again */ }
    timer = window.setTimeout(poll, 1500)
  }

  const source = new EventSource(`/api/runs/${id}/events`)
  source.onmessage = (event) => onUpdate(JSON.parse(event.data))
  source.addEventListener('end', () => source.close())
  // SSE blocked or dropped: fall back to polling (stops by itself when the run is finished).
  source.onerror = () => { source.close(); poll() }
  return () => { stopped = true; source.close(); window.clearTimeout(timer) }
}
