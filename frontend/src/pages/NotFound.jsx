import { Link } from 'react-router-dom'

function NotFound() {
  return <main className="flex min-h-screen flex-col items-center justify-center bg-slate-950 px-5 text-center"><section className="ui-card w-full max-w-md rounded-3xl border p-8"><p className="text-sm font-semibold tracking-[0.18em] text-cyan-300">404 · STOCKSENSE AI</p><h1 className="mt-4 text-3xl font-semibold text-white">Page not found</h1><p className="mt-2 text-sm text-slate-400">The requested workspace page does not exist.</p><Link className="mt-6 inline-flex rounded-xl bg-emerald-400 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:bg-emerald-300" to="/dashboard">Return to dashboard</Link></section></main>
}

export default NotFound
