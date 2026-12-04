import { useEffect, useState, type ReactNode } from 'react'

// Shown on every screen (HARD RULE). Keep this text identical to the backend's DISCLAIMER.
export const DISCLAIMER = 'This is a compliance-engineering draft, not formal legal counsel.'

// Dark / light switch. The choice is saved in the browser.
function useTheme() {
  const [dark, setDark] = useState(() => document.documentElement.classList.contains('dark'))
  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
    localStorage.setItem('lexforge-theme', dark ? 'dark' : 'light')
  }, [dark])
  return { dark, toggle: () => setDark((d) => !d) }
}

// The root layout: every page is wrapped in this, so the disclaimer is always visible.
export default function Layout({ children, page }: { children: ReactNode; page: string }) {
  const { dark, toggle } = useTheme()
  const tab = (href: string, label: string, active: boolean) => (
    <a href={href} className={`rounded-full px-4 py-1.5 text-sm font-medium transition ${
      active ? 'bg-white/15 text-white ring-1 ring-white/30' : 'text-slate-300 hover:bg-white/10 hover:text-white'}`}>
      {label}
    </a>
  )

  return (
    <div className="relative min-h-screen text-slate-900">
      {/* Decorative animated background (see index.css) */}
      <div className="lf-backdrop" aria-hidden="true">
        <div className="blob blob-1" />
        <div className="blob blob-2" />
        <div className="blob blob-3" />
        <div className="grid" />
        <div className="section-mark">§</div>
      </div>

      <div role="note" className="sticky top-0 z-20 border-b border-amber-300/60 bg-amber-100/90 px-4 py-2 text-center text-sm font-semibold text-amber-900 backdrop-blur">
        ⚖️ {DISCLAIMER}
      </div>

      <header className="lf-header px-6 py-4 shadow-lg">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-white/10 text-2xl ring-1 ring-white/20">⚖️</div>
          <div>
            <a href="#/" className="lf-logo text-2xl font-extrabold tracking-tight">LexForge</a>
            <p className="text-sm text-slate-300">Cross-jurisdictional regulatory conflict resolver</p>
          </div>
          <nav className="ml-auto flex items-center gap-1">
            {tab('#/', 'Analyse', page === 'home' || page === 'run')}
            {tab('#/dashboard', 'Dashboard', page === 'dashboard')}
            <button onClick={toggle} aria-label={dark ? 'Switch to light mode' : 'Switch to dark mode'}
              title={dark ? 'Switch to light mode' : 'Switch to dark mode'}
              className="ml-2 flex h-9 w-9 items-center justify-center rounded-full bg-white/10 text-lg ring-1 ring-white/20 transition hover:bg-white/20">
              {dark ? '☀️' : '🌙'}
            </button>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-6xl p-6">{children}</main>

      <footer className="border-t border-white/60 bg-white/50 px-6 py-3 text-center text-xs text-slate-600 backdrop-blur">
        {DISCLAIMER}
      </footer>
    </div>
  )
}
