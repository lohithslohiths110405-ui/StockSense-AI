import { CheckCircle2, Clock3, History } from 'lucide-react'

function RecentActivity({ items = [], loading = false, error = '' }) {
  return (
    <section className="ui-card rounded-2xl border p-5 sm:p-6">
      <div className="flex items-center justify-between gap-3"><div className="flex items-center gap-2 text-sm font-semibold text-slate-200"><History size={17} className="text-slate-500" /> Recent predictions</div><span className="text-[11px] text-slate-600">Latest saved forecasts</span></div>
      {loading ? <div className="mt-5 rounded-xl border border-slate-800 p-4" role="status"><div className="flex items-center text-sm text-slate-400"><span className="mr-3 h-4 w-4 animate-spin rounded-full border-2 border-slate-700 border-t-cyan-300" />Loading history...</div><div className="mt-4 grid gap-2"><span className="ui-skeleton ui-skeleton-line w-2/3" /><span className="ui-skeleton ui-skeleton-line w-1/3" /></div></div> : error ? <div role="alert" className="mt-5 rounded-xl border border-red-400/20 bg-red-400/5 p-4 text-sm text-red-300">{error}</div> : items.length === 0 ? <div className="ui-inset mt-5 flex min-h-32 flex-col items-center justify-center rounded-xl border border-dashed px-5 text-center"><p className="text-sm font-medium text-slate-200">No saved predictions yet</p><p className="mt-2 text-xs text-slate-400">Your authenticated forecast activity will appear here.</p></div> : <div className="mt-5 divide-y divide-slate-800/80">{items.map((item) => { const completed = item.status === 'Completed' || item.actual_closing_price != null; return <div key={item.id} className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0"><div><p className="text-sm font-semibold text-slate-100">{item.ticker} <span className="ml-1 text-xs font-normal text-slate-400">{item.market}</span></p><p className="mt-1 text-xs text-slate-500">{item.prediction_date || 'Date unavailable'} · Forecast {Number(item.predicted_closing_price).toFixed(2)}</p></div><span className={`flex items-center gap-1 text-xs ${completed ? 'text-green-400' : 'text-slate-400'}`}>{completed ? <CheckCircle2 size={14} /> : <Clock3 size={14} />}{completed ? 'Completed' : 'Pending'}</span></div> })}</div>}
    </section>
  )
}

export default RecentActivity
