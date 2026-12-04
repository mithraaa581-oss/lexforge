// Small hand-made chart pieces (plain HTML/SVG, no chart library).
// Colours come from CSS variables in index.css (--viz-*), so dark/light both work.
import { useState, type ReactNode } from 'react'
import type { Datum } from '@/types'

// ---------- Tooltip that follows the mouse inside a `relative` container ----------
type Tip = { x: number; y: number; content: ReactNode } | null

export function useTip() {
  const [tip, setTip] = useState<Tip>(null)
  const show = (event: React.MouseEvent, content: ReactNode) => {
    const box = (event.currentTarget as HTMLElement | SVGElement).closest('[data-tip-root]')!.getBoundingClientRect()
    setTip({ x: event.clientX - box.left + 12, y: event.clientY - box.top + 12, content })
  }
  const node = tip ? <div className="viz-tip" style={{ left: tip.x, top: tip.y }}>{tip.content}</div> : null
  return { show, hide: () => setTip(null), node }
}

// ---------- Stat tile: one big number with a label ----------
export function StatTile({ label, value, sub, accent }: { label: string; value: ReactNode; sub?: ReactNode; accent?: string }) {
  return (
    <div className="lf-card relative overflow-hidden !p-4">
      <div className="absolute inset-x-0 top-0 h-0.5" style={{ background: accent ?? 'linear-gradient(90deg,#818cf8,#2dd4bf)' }} />
      <div className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</div>
      <div className="lf-glow mt-1 text-3xl font-bold tabular-nums">{value}</div>
      {sub && <div className="mt-1 text-xs text-slate-500">{sub}</div>}
    </div>
  )
}

// ---------- Horizontal bar list (single series: the panel title names it, no legend) ----------
export function BarList({ data, color = 'var(--viz-series-1)', empty = 'No data yet.', icon }: {
  data: Datum[]; color?: string | ((d: Datum) => string); empty?: string; icon?: (d: Datum) => string
}) {
  const tip = useTip()
  const max = Math.max(1, ...data.map((d) => d.value))
  if (!data.length) return <p className="text-sm text-slate-500">{empty}</p>
  return (
    <div className="relative space-y-2.5" data-tip-root>
      {data.map((d) => (
        <div key={d.label} className="grid grid-cols-[minmax(0,10rem)_1fr_2.5rem] items-center gap-3 text-sm"
          onMouseMove={(e) => tip.show(e, <><b>{d.label}</b>: {d.value}</>)} onMouseLeave={tip.hide}>
          <span className="truncate" title={d.label}>{icon && <span className="mr-1">{icon(d)}</span>}{d.label}</span>
          <div className="h-2.5 rounded-full" style={{ background: 'var(--viz-grid)', opacity: 0.9 }}>
            <div className="h-2.5 rounded-full transition-all duration-700"
              style={{ width: `${(100 * d.value) / max}%`, background: typeof color === 'function' ? color(d) : color }} />
          </div>
          <span className="text-right tabular-nums text-slate-600">{d.value}</span>
        </div>
      ))}
      {tip.node}
    </div>
  )
}

// ---------- Heatmap: rows x columns, one-hue sequential scale ----------
export function Heatmap({ rows, cols, value }: { rows: string[]; cols: string[]; value: (r: string, c: string) => number }) {
  const tip = useTip()
  const max = Math.max(1, ...rows.flatMap((r) => cols.map((c) => value(r, c))))
  const step = (v: number) => (v === 0 ? 0 : Math.min(4, 1 + Math.floor((3 * v) / max)))
  return (
    <div className="relative overflow-x-auto" data-tip-root>
      <table className="w-full border-separate border-spacing-[3px] text-xs">
        <thead>
          <tr><th />{cols.map((c) => <th key={c} className="px-1 pb-1 text-center font-medium capitalize text-slate-500">{c}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r}>
              <th className="pr-2 text-right font-medium">{r}</th>
              {cols.map((c) => {
                const v = value(r, c)
                const s = step(v)
                return (
                  <td key={c} className="h-9 min-w-12 rounded-md text-center font-semibold tabular-nums"
                    style={{ background: `var(--viz-seq-${s})`, color: `var(--viz-seq-ink-${s})` }}
                    onMouseMove={(e) => tip.show(e, <><b>{r}</b> · {c}: {v} clause{v === 1 ? '' : 's'}</>)}
                    onMouseLeave={tip.hide}>
                    {v || ''}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <div className="mt-2 flex items-center gap-1 text-[11px] text-slate-500">
        fewer
        {[0, 1, 2, 3, 4].map((s) => <span key={s} className="h-3 w-5 rounded-sm" style={{ background: `var(--viz-seq-${s})` }} />)}
        more clauses
      </div>
      {tip.node}
    </div>
  )
}

// ---------- Ladder: markers on one axis (log or linear), directly labelled ----------
export type LadderItem = { key: string; x: number; label: string; valueText: string; color: string; tooltip: ReactNode }

export function Ladder({ items, min, max, log, ticks }: {
  items: LadderItem[]; min: number; max: number; log?: boolean; ticks: { at: number; text: string }[]
}) {
  const tip = useTip()
  const W = 560, H = 132, left = 28, right = 28, axisY = 86
  const scale = (v: number) => {
    const t = log ? (Math.log(v) - Math.log(min)) / (Math.log(max) - Math.log(min)) : (v - min) / (max - min)
    return left + t * (W - left - right)
  }
  return (
    <div className="relative" data-tip-root>
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img"
        aria-label={items.map((i) => `${i.label}: ${i.valueText}`).join('; ')}>
        {/* axis + ticks (recessive) */}
        <line x1={left} x2={W - right} y1={axisY} y2={axisY} stroke="var(--viz-grid)" strokeWidth={2} strokeLinecap="round" />
        {ticks.map((t) => (
          <g key={t.text}>
            <line x1={scale(t.at)} x2={scale(t.at)} y1={axisY - 4} y2={axisY + 4} stroke="var(--viz-grid)" strokeWidth={1.5} />
            <text x={scale(t.at)} y={axisY + 24} textAnchor="middle" fontSize={13} fill="var(--viz-text-2)">{t.text}</text>
          </g>
        ))}
        {/* markers with direct labels */}
        {items.map((i) => (
          <g key={i.key} onMouseMove={(e) => tip.show(e, i.tooltip)} onMouseLeave={tip.hide} style={{ cursor: 'default' }}>
            <line x1={scale(i.x)} x2={scale(i.x)} y1={axisY - 32} y2={axisY} stroke={i.color} strokeWidth={2} />
            <circle cx={scale(i.x)} cy={axisY} r={14} fill="transparent" />
            <circle cx={scale(i.x)} cy={axisY} r={7} fill={i.color} stroke="var(--viz-surface)" strokeWidth={2} />
            <text x={scale(i.x)} y={axisY - 56} textAnchor="middle" fontSize={15} fontWeight={700} fill="var(--viz-text)">{i.label}</text>
            <text x={scale(i.x)} y={axisY - 39} textAnchor="middle" fontSize={13} fill="var(--viz-text-2)">{i.valueText}</text>
          </g>
        ))}
      </svg>
      {tip.node}
    </div>
  )
}

// ---------- Legend chips (always present when a chart has 2+ series) ----------
export function Legend({ items }: { items: { label: string; color: string }[] }) {
  return (
    <div className="mb-2 flex flex-wrap gap-3 text-xs text-slate-600">
      {items.map((i) => (
        <span key={i.label} className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full" style={{ background: i.color }} />{i.label}
        </span>
      ))}
    </div>
  )
}
