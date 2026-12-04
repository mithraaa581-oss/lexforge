import { useEffect, useState } from 'react'
import Dashboard from '@/components/Dashboard'
import Layout from '@/components/Layout'
import NewRun from '@/components/NewRun'
import RunView from '@/components/RunView'

// Tiny hash router: "#/" = home, "#/dashboard", "#/run/<id>" = one analysis.
function useHash() {
  const [hash, setHash] = useState(window.location.hash)
  useEffect(() => {
    const onChange = () => setHash(window.location.hash)
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return hash
}

export default function App() {
  const hash = useHash()
  const runId = hash.match(/^#\/run\/([\w-]+)/)?.[1]
  const page = runId ? 'run' : hash.startsWith('#/dashboard') ? 'dashboard' : 'home'
  return (
    <Layout page={page}>
      {page === 'run' && <RunView key={runId} runId={runId!} />}
      {page === 'dashboard' && <Dashboard />}
      {page === 'home' && <NewRun />}
    </Layout>
  )
}
